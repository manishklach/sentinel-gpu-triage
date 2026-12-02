/* Optional active diagnostic. CUDA Driver API and JIT PTX; no CUPTI ABI dependency. */
#include <cuda.h>
#include <stdint.h>
#include <stdlib.h>
#include "json_string.h"

enum { THREADS = 128, WORDS = 1 << 20, RUNS = 32 };
static const char kernel[] =
    ".version 3.2\n.target sm_30\n.address_size 64\n"
    ".visible .entry write_pattern(.param .u64 output, .param .u32 seed) {\n"
    ".reg .b32 i, block, lane, value; .reg .b64 address, offset;\n"
    "mov.u32 block,%ctaid.x; mov.u32 lane,%tid.x; mad.lo.u32 i,block,128,lane;\n"
    "ld.param.u64 address,[output]; mul.wide.u32 offset,i,4; add.u64 address,address,offset;\n"
    "ld.param.u32 value,[seed]; xor.b32 value,value,i; st.global.u32 [address],value; ret; }\n";

static void error_row(int index, const char *op, CUresult rc)
{
    const char *reason = NULL;
    cuGetErrorString(rc, &reason);
    printf("{\"kind\":\"cuda_error\",\"device\":%d,\"operation\":", index);
    json_string(op);
    printf(",\"code\":%d,\"reason\":", (int)rc);
    json_string(reason ? reason : "unknown");
    puts("}");
}

#define TRY(call) do { rc = (call); if (rc != CUDA_SUCCESS) { error_row(index,#call,rc); goto done; } } while (0)

static int measure(int index)
{
    CUdevice device;
    CUcontext context;
    CUmodule module = NULL;
    CUfunction function;
    CUevent start = NULL, end = NULL;
    CUdeviceptr output = 0;
    CUresult rc;
    int retained = 0, pushed = 0, failure = 1;
    char pci[32], name[256];
    const size_t bytes = WORDS * sizeof(uint32_t);
    uint32_t *host = malloc(bytes);
    if (!host) { perror("host allocation"); return 1; }
    TRY(cuDeviceGet(&device,index));
    TRY(cuDeviceGetName(name,sizeof(name),device));
    TRY(cuDeviceGetPCIBusId(pci,sizeof(pci),device));
    TRY(cuDevicePrimaryCtxRetain(&context,device));
    retained = 1;
    TRY(cuCtxPushCurrent(context));
    pushed = 1;
    TRY(cuModuleLoadData(&module,kernel));
    TRY(cuModuleGetFunction(&function,module,"write_pattern"));
    TRY(cuMemAlloc(&output,bytes));
    TRY(cuEventCreate(&start,CU_EVENT_DEFAULT));
    TRY(cuEventCreate(&end,CU_EVENT_DEFAULT));
    float elapsed[RUNS];
    uint32_t seed = 0;
    void *args[] = {&output,&seed};
    for (unsigned run = 0; run <= RUNS; ++run) {
        seed = 0x35acf012U + run;
        TRY(cuEventRecord(start,0));
        TRY(cuLaunchKernel(function,WORDS/THREADS,1,1,THREADS,1,1,0,0,args,NULL));
        TRY(cuEventRecord(end,0));
        TRY(cuEventSynchronize(end));
        if (run) TRY(cuEventElapsedTime(&elapsed[run-1],start,end));
    }
    TRY(cuMemcpyDtoH(host,output,bytes));
    size_t mismatches = 0;
    for (unsigned i = 0; i < WORDS; ++i)
        if (host[i] != (i ^ seed)) ++mismatches;
    printf("{\"kind\":\"write_pattern\",\"cuda_index\":%d,\"name\":",index);
    json_string(name);
    printf(",\"pci_bus_id\":"); json_string(pci);
    printf(",\"threads_per_block\":%d,\"blocks\":%d,\"logical_store_bytes_per_launch\":%zu,"
           "\"final_words_checked\":%d,\"final_mismatches\":%zu,\"elapsed_ms\":[",
           THREADS,WORDS/THREADS,bytes,WORDS,mismatches);
    for (unsigned i=0; i<RUNS; ++i) printf("%s%.9g",i?",":"",elapsed[i]);
    puts("]}");
    failure = mismatches != 0;
done:
    if (end) cuEventDestroy(end);
    if (start) cuEventDestroy(start);
    if (output) cuMemFree(output);
    if (module) cuModuleUnload(module);
    if (pushed) cuCtxPopCurrent(&context);
    if (retained) cuDevicePrimaryCtxRelease(device);
    free(host);
    return failure;
}

int main(void)
{
    int count = 0;
    CUresult rc = cuInit(0);
    if (rc == CUDA_SUCCESS) rc = cuDeviceGetCount(&count);
    if (rc != CUDA_SUCCESS) { error_row(-1,"CUDA discovery",rc); return 1; }
    printf("{\"kind\":\"cuda_inventory\",\"devices\":%d}\n",count);
    int failed = count == 0;
    for (int i=0; i<count; ++i) failed |= measure(i);
    return failed || fflush(stdout) == EOF;
}
