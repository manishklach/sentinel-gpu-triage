// CUPTI activity collector for the CUDA 12.4 packet ABI (Kernel9, Memcpy5).
#include <cupti.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

static FILE *packet;
static unsigned long long dropped;

static void check(CUptiResult status)
{
    if (status != CUPTI_SUCCESS) {
        const char *reason = NULL;
        cuptiGetResultString(status, &reason);
        fprintf(stderr, "CUPTI: %s\n", reason ? reason : "unknown error");
        exit(EXIT_FAILURE);
    }
}

static void CUPTIAPI request_buffer(uint8_t **buffer, size_t *size, size_t *limit)
{
    *size = 4 * 1024 * 1024;
    *buffer = malloc(*size);
    if (!*buffer) abort();
    *limit = 0;
}

static void CUPTIAPI complete(CUcontext ctx, uint32_t stream, uint8_t *buffer,
                              size_t size, size_t valid)
{
    (void)size;
    CUpti_Activity *record;
    CUptiResult status;
    flockfile(packet);
    while ((status = cuptiActivityGetNextRecord(buffer, valid, &record)) == CUPTI_SUCCESS) {
        if (record->kind == CUPTI_ACTIVITY_KIND_CONCURRENT_KERNEL) {
            CUpti_ActivityKernel9 *k = (void *)record;
            fprintf(packet, "kernel\t%llu\t%llu\t%u\t%u\t%u\t%d,%d,%d\t%d,%d,%d\t%u\t%d\t%d\t%s\n",
                    (unsigned long long)k->start, (unsigned long long)k->end,
                    k->deviceId, k->streamId, k->correlationId,
                    k->gridX,k->gridY,k->gridZ,k->blockX,k->blockY,k->blockZ,
                    k->registersPerThread,k->staticSharedMemory,k->dynamicSharedMemory,k->name);
        } else if (record->kind == CUPTI_ACTIVITY_KIND_MEMCPY) {
            CUpti_ActivityMemcpy5 *m = (void *)record;
            fprintf(packet, "copy\t%llu\t%llu\t%u\t%u\t%u\t%llu\t%u\n",
                    (unsigned long long)m->start,(unsigned long long)m->end,m->deviceId,
                    m->streamId,m->correlationId,(unsigned long long)m->bytes,m->copyKind);
        }
    }
    if (status != CUPTI_ERROR_MAX_LIMIT_REACHED) check(status);
    size_t lost;
    check(cuptiActivityGetNumDroppedRecords(ctx,stream,&lost));
    dropped += lost;
    funlockfile(packet);
    free(buffer);
}

void trace_open(const char *path)
{
    packet = fopen(path,"wx");
    if (!packet) { perror(path); exit(EXIT_FAILURE); }
    uint32_t version;
    check(cuptiGetVersion(&version));
    if (version != 22) {
        fprintf(stderr, "This collector requires CUDA 12.4 CUPTI API version 22 (found %u).\n", version);
        exit(EXIT_FAILURE);
    }
    fprintf(packet,"version\t%u\n",version);
    check(cuptiActivityRegisterCallbacks(request_buffer,complete));
    check(cuptiActivityEnable(CUPTI_ACTIVITY_KIND_CONCURRENT_KERNEL));
    check(cuptiActivityEnable(CUPTI_ACTIVITY_KIND_MEMCPY));
}

void trace_mark(const char *label, int batch)
{
    uint64_t now;
    check(cuptiGetTimestamp(&now));
    fprintf(packet,"mark\t%llu\t%s\t%d\n",(unsigned long long)now,label,batch);
}

void trace_close(void)
{
    check(cuptiActivityDisable(CUPTI_ACTIVITY_KIND_CONCURRENT_KERNEL));
    check(cuptiActivityDisable(CUPTI_ACTIVITY_KIND_MEMCPY));
    check(cuptiActivityFlushAll(0));
    fprintf(packet,"dropped\t%llu\n",dropped);
    if (fclose(packet)) { perror("trace close"); exit(EXIT_FAILURE); }
}
