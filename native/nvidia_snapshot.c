/* Passive, per-physical-device NVML snapshot; counters keep their native scope. */
#define _GNU_SOURCE
#include <nvml.h>
#include <dlfcn.h>
#include <time.h>
#include "json_string.h"

static void error_value(nvmlReturn_t rc)
{
    printf("{\"status\":"); json_string(nvmlErrorString(rc));
    printf(",\"nvml_code\":%d}", (int)rc);
}

static void field(const char *key, nvmlReturn_t rc, unsigned long long value)
{
    printf(","); json_string(key); putchar(':');
    if (rc == NVML_SUCCESS) printf("%llu",value);
    else error_value(rc);
}

static void device_row(unsigned index, nvmlDevice_t device)
{
    char uuid[NVML_DEVICE_UUID_BUFFER_SIZE];
    nvmlPciInfo_t pci;
    printf("{\"kind\":\"nvml_snapshot\",\"unix_s\":%lld,\"nvml_index\":%u,\"uuid\":",
           (long long)time(NULL),index);
    nvmlReturn_t rc = nvmlDeviceGetUUID(device,uuid,sizeof(uuid));
    if (rc==NVML_SUCCESS) json_string(uuid); else error_value(rc);
    printf(",\"pci_bus_id\":");
    rc=nvmlDeviceGetPciInfo(device,&pci);
    if (rc==NVML_SUCCESS) json_string(pci.busId); else error_value(rc);
    for (unsigned lifetime=0; lifetime<2; ++lifetime) {
        for (unsigned severity=0; severity<2; ++severity) {
            char key[64];
            snprintf(key,sizeof(key),"ecc_%s_%s",lifetime?"aggregate":"volatile",
                     severity?"uncorrected":"corrected");
            unsigned long long count=0;
            rc=nvmlDeviceGetTotalEccErrors(device,
                    severity?NVML_MEMORY_ERROR_TYPE_UNCORRECTED:NVML_MEMORY_ERROR_TYPE_CORRECTED,
                    lifetime?NVML_AGGREGATE_ECC:NVML_VOLATILE_ECC,&count);
            field(key,rc,count);
        }
    }
    unsigned replay=0;
    rc=nvmlDeviceGetPcieReplayCounter(device,&replay);
    field("pcie_replay_count",rc,replay);
    typedef nvmlReturn_t (*remap_fn)(nvmlDevice_t,unsigned *,unsigned *,unsigned *,unsigned *);
    remap_fn remap=(remap_fn)dlsym(RTLD_DEFAULT,"nvmlDeviceGetRemappedRows");
    unsigned correctable=0,uncorrectable=0,pending=0,failed=0;
    rc=remap?remap(device,&correctable,&uncorrectable,&pending,&failed):NVML_ERROR_FUNCTION_NOT_FOUND;
    field("correctable_remapped_rows",rc,correctable);
    field("uncorrectable_remapped_rows",rc,uncorrectable);
    field("remap_pending",rc,pending);
    field("remap_failed",rc,failed);
    puts("}");
}

int main(void)
{
    unsigned count=0;
    nvmlReturn_t rc=nvmlInit_v2();
    if (rc==NVML_SUCCESS) rc=nvmlDeviceGetCount_v2(&count);
    if (rc!=NVML_SUCCESS) {
        printf("{\"kind\":\"nvml_discovery_error\",\"error\":"); error_value(rc); puts("}");
        return 1;
    }
    printf("{\"kind\":\"nvml_inventory\",\"devices\":%u}\n",count);
    int failed=count==0;
    for (unsigned i=0;i<count;++i) {
        nvmlDevice_t device;
        rc=nvmlDeviceGetHandleByIndex_v2(i,&device);
        if (rc==NVML_SUCCESS) device_row(i,device);
        else {
            printf("{\"kind\":\"nvml_device_error\",\"nvml_index\":%u,\"error\":",i);
            error_value(rc); puts("}");
            failed=1;
        }
    }
    nvmlShutdown();
    return failed || fflush(stdout)==EOF;
}
