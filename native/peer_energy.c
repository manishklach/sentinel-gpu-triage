/* Measure cumulative NVML device energy around synchronized CUDA peer copies. */
#define _POSIX_C_SOURCE 200809L
#include <cuda_runtime_api.h>
#include <nvml.h>
#include <pthread.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

#define CUDA(call) do { cudaError_t rc = (call); if (rc != cudaSuccess) { \
    fprintf(stderr, "%s: %s\n", #call, cudaGetErrorString(rc)); exit(1); } } while (0)
#define NVML(call) do { nvmlReturn_t rc = (call); if (rc != NVML_SUCCESS) { \
    fprintf(stderr, "%s: %s\n", #call, nvmlErrorString(rc)); exit(1); } } while (0)

static const size_t bytes = (size_t)64 << 20;
struct gpu {
    void *send, *receive;
    unsigned char *pattern;
    cudaStream_t stream;
    nvmlDevice_t device;
};
struct lane {
    int source;
    struct gpu *pair;
    pthread_barrier_t *gate;
    unsigned copies;
    double start, end;
};
struct energy { unsigned long long mj; double time; };

static double now(void)
{
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC, &t)) exit(1);
    return t.tv_sec + t.tv_nsec * 1e-9;
}

static struct energy read_energy(nvmlDevice_t gpu)
{
    struct energy e;
    double begin = now();
    NVML(nvmlDeviceGetTotalEnergyConsumption(gpu, &e.mj));
    e.time = (begin + now()) / 2;
    return e;
}

static void *copy_loop(void *arg)
{
    struct lane *lane = arg;
    int i = lane->source;
    CUDA(cudaSetDevice(i));
    pthread_barrier_wait(lane->gate);
    lane->start = now();
    do {
        CUDA(cudaMemcpyPeerAsync(lane->pair[1-i].receive, 1-i, lane->pair[i].send,
                                 i, bytes, lane->pair[i].stream));
        CUDA(cudaStreamSynchronize(lane->pair[i].stream));
        ++lane->copies;
        lane->end = now();
    } while (lane->end - lane->start < 12);
    return NULL;
}

static void phase(struct gpu pair[2], const char *mode, unsigned repeat)
{
    int first = !strcmp(mode, "reverse");
    int workers = !strcmp(mode, "idle") ? 0 : (!strcmp(mode, "duplex") ? 2 : 1);
    pthread_barrier_t gate;
    pthread_t threads[2];
    struct lane lanes[2] = {0};
    struct energy before[2], after[2];
    if (pthread_barrier_init(&gate, NULL, workers + 1)) exit(1);
    for (int i = first; i < first + workers; ++i) {
        CUDA(cudaSetDevice(1-i));
        CUDA(cudaMemset(pair[1-i].receive, 0, bytes));
        CUDA(cudaDeviceSynchronize());
        lanes[i] = (struct lane){.source=i, .pair=pair, .gate=&gate};
        if (pthread_create(&threads[i], NULL, copy_loop, &lanes[i])) exit(1);
    }
    for (int i=0; i<2; ++i) before[i] = read_energy(pair[i].device);
    pthread_barrier_wait(&gate);
    if (!workers) {
        struct timespec idle = {.tv_sec=12};
        while (nanosleep(&idle, &idle)) {}
    }
    for (int i=first; i<first+workers; ++i)
        if (pthread_join(threads[i], NULL)) exit(1);
    for (int i=0; i<2; ++i) {
        after[i] = read_energy(pair[i].device);
        if (after[i].mj <= before[i].mj) { fputs("Energy counter did not advance\n",stderr); exit(1); }
    }
    pthread_barrier_destroy(&gate);
    unsigned char *received = malloc(bytes);
    if (!received) exit(1);
    for (int i=first; i<first+workers; ++i) {
        CUDA(cudaSetDevice(1-i));
        CUDA(cudaMemcpy(received,pair[1-i].receive,bytes,cudaMemcpyDeviceToHost));
        if (memcmp(received,pair[i].pattern,bytes)) { fputs("Payload mismatch\n",stderr); exit(1); }
    }
    free(received);
    printf("{\"phase\":\"%s\",\"repeat\":%u,\"bytes_per_copy\":%zu,\"devices\":[",mode,repeat,bytes);
    for (int i=0; i<2; ++i)
        printf("%s{\"gpu\":%d,\"before_mJ\":%llu,\"after_mJ\":%llu,\"before_s\":%.9f,\"after_s\":%.9f}",
               i?",":"",i,before[i].mj,after[i].mj,before[i].time,after[i].time);
    printf("],\"transfers\":[");
    for (int i=first; i<first+workers; ++i)
        printf("%s{\"src\":%d,\"copies\":%u,\"start_s\":%.9f,\"end_s\":%.9f,\"verified_bytes\":%zu}",
               i==first?"":",",i,lanes[i].copies,lanes[i].start,lanes[i].end,bytes);
    puts("]}"); fflush(stdout);
}

int main(void)
{
    struct gpu pair[2] = {0};
    int count;
    CUDA(cudaGetDeviceCount(&count));
    if (count != 2) { fputs("Two visible GPUs required\n",stderr); return 1; }
    NVML(nvmlInit_v2());
    for (int i=0;i<2;++i) {
        char bdf[32];
        int access;
        CUDA(cudaDeviceGetPCIBusId(bdf,sizeof bdf,i));
        NVML(nvmlDeviceGetHandleByPciBusId_v2(bdf,&pair[i].device));
        (void)read_energy(pair[i].device);
        CUDA(cudaDeviceCanAccessPeer(&access,i,1-i));
        if (!access) return 1;
        CUDA(cudaSetDevice(i));
        CUDA(cudaDeviceEnablePeerAccess(1-i,0));
        CUDA(cudaStreamCreateWithFlags(&pair[i].stream,cudaStreamNonBlocking));
        CUDA(cudaMalloc(&pair[i].send,bytes));
        CUDA(cudaMalloc(&pair[i].receive,bytes));
        pair[i].pattern=malloc(bytes);
        if (!pair[i].pattern) return 1;
        for (size_t j=0;j<bytes;++j) pair[i].pattern[j]=(j*17+(j>>13)+71*i)&255;
        CUDA(cudaMemcpy(pair[i].send,pair[i].pattern,bytes,cudaMemcpyHostToDevice));
    }
    const char *order[][4]={{"idle","forward","reverse","duplex"},{"duplex","reverse","forward","idle"}};
    for (unsigned r=0;r<2;++r)
        for (int j=0;j<4;++j) phase(pair,order[r][j],r+1);
    for (int i=0;i<2;++i) {
        CUDA(cudaSetDevice(i));
        CUDA(cudaStreamDestroy(pair[i].stream)); CUDA(cudaFree(pair[i].send)); CUDA(cudaFree(pair[i].receive));
        free(pair[i].pattern);
    }
    NVML(nvmlShutdown());
    return 0;
}
