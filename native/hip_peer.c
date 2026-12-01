/* Host-only HIP peer-copy workload; no device kernel or JIT compilation. */
#include <hip/hip_runtime_api.h>
#include <inttypes.h>
#include <pthread.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

#define BYTES ((size_t)64 << 20)
#define HIP(call) do { hipError_t rc_ = (call); if (rc_ != hipSuccess) { \
    fprintf(stderr, "%s: %s\n", #call, hipGetErrorString(rc_)); exit(1); } } while (0)

struct lane {
    int src;
    void *send, *target;
    hipStream_t stream;
    pthread_barrier_t *gate;
    uint64_t copies;
    double start, end;
};

static double seconds(void)
{
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (double)t.tv_sec + (double)t.tv_nsec / 1e9;
}

static void *transfer(void *arg)
{
    struct lane *lane = arg;
    HIP(hipSetDevice(lane->src));
    pthread_barrier_wait(lane->gate);
    lane->start = seconds();
    do {
        HIP(hipMemcpyPeerAsync(lane->target, 1-lane->src, lane->send,
                               lane->src, BYTES, lane->stream));
        HIP(hipStreamSynchronize(lane->stream));
        ++lane->copies;
        lane->end = seconds();
    } while (lane->end - lane->start < 12.0);
    return NULL;
}

int main(int argc, char **argv)
{
    if (argc != 2 || (strcmp(argv[1],"devices") && strcmp(argv[1],"forward") &&
        strcmp(argv[1],"reverse") && strcmp(argv[1],"duplex"))) {
        fprintf(stderr,"Usage: %s devices|forward|reverse|duplex\n",argv[0]);
        return 2;
    }
    int count = 0;
    HIP(hipGetDeviceCount(&count));
    if (count != 2) { fprintf(stderr,"Expected two visible GPUs, found %d\n",count); return 1; }
    if (!strcmp(argv[1],"devices")) {
        for (int i=0; i<2; ++i) {
            char bdf[64];
            HIP(hipDeviceGetPCIBusId(bdf,sizeof bdf,i));
            puts(bdf);
        }
        return 0;
    }
    struct lane lanes[2] = {0};
    void *receive[2];
    unsigned char *pattern[2], *observed = malloc(BYTES);
    bool duplex = !strcmp(argv[1],"duplex");
    int first = !strcmp(argv[1],"reverse");
    int workers = duplex ? 2 : 1;
    pthread_barrier_t gate;
    pthread_t threads[2];
    if (!observed || pthread_barrier_init(&gate,NULL,workers)) return 1;
    for (int i=0; i<2; ++i) {
        int access = 0;
        HIP(hipDeviceCanAccessPeer(&access,i,1-i));
        if (!access) { fprintf(stderr,"Peer access unavailable from GPU %d\n",i); return 1; }
        HIP(hipSetDevice(i));
        HIP(hipDeviceEnablePeerAccess(1-i,0));
        lanes[i].src=i;
        lanes[i].gate=&gate;
        HIP(hipStreamCreateWithFlags(&lanes[i].stream,hipStreamNonBlocking));
        HIP(hipMalloc(&lanes[i].send,BYTES));
        HIP(hipMalloc(&receive[i],BYTES));
        pattern[i]=malloc(BYTES);
        if (!pattern[i]) return 1;
        for (size_t j=0;j<BYTES;++j) pattern[i][j]=(j*17+(j>>13)+i*71)&255;
        HIP(hipMemcpy(lanes[i].send,pattern[i],BYTES,hipMemcpyHostToDevice));
        HIP(hipMemset(receive[i],0,BYTES));
        HIP(hipDeviceSynchronize());
    }
    for (int i=first;i<first+workers;++i) {
        lanes[i].target=receive[1-i];
        if (pthread_create(&threads[i],NULL,transfer,&lanes[i])) return 1;
    }
    for (int i=first;i<first+workers;++i)
        if (pthread_join(threads[i],NULL)) return 1;
    for (int i=first;i<first+workers;++i) {
        HIP(hipSetDevice(1-i));
        HIP(hipMemcpy(observed,receive[1-i],BYTES,hipMemcpyDeviceToHost));
        if (memcmp(pattern[i],observed,BYTES)) { fprintf(stderr,"Payload mismatch\n"); return 1; }
        printf("{\"src\":%d,\"dst\":%d,\"bytes_per_copy\":%zu,\"copies\":%" PRIu64
               ",\"start_s\":%.9f,\"end_s\":%.9f,\"seconds\":%.9f,\"verified_bytes\":%zu}\n",
               i,1-i,BYTES,lanes[i].copies,lanes[i].start,lanes[i].end,
               lanes[i].end-lanes[i].start,BYTES);
    }
    for (int i=0;i<2;++i) {
        HIP(hipSetDevice(i));
        HIP(hipStreamDestroy(lanes[i].stream));
        HIP(hipFree(lanes[i].send));
        HIP(hipFree(receive[i]));
        free(pattern[i]);
    }
    pthread_barrier_destroy(&gate);
    free(observed);
    return 0;
}
