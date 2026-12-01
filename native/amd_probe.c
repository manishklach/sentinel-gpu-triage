/* Read AMD SMI metrics for two HIP-visible PCI devices. Output is JSON Lines. */
#include <amd_smi/amdsmi.h>
#include <inttypes.h>
#include <stdio.h>
#include <string.h>
#include <time.h>

static int parse_bdf(const char *s, amdsmi_bdf_t *id)
{
    unsigned domain, bus, device, function;
    char extra;
    if (sscanf(s, "%x:%x:%x.%x%c", &domain, &bus, &device, &function, &extra) != 4 ||
        bus > 255 || device > 31 || function > 7) return -1;
    id->as_uint = 0;
    id->bdf.domain_number = domain;
    id->bdf.bus_number = bus;
    id->bdf.device_number = device;
    id->bdf.function_number = function;
    return 0;
}

static void counters(const uint64_t *values)
{
    putchar('[');
    for (size_t i = 0; i < AMDSMI_MAX_NUM_XGMI_LINKS; ++i) {
        if (i) putchar(',');
        if (values[i] == UINT64_MAX) fputs("null", stdout);
        else printf("%" PRIu64, values[i]);
    }
    putchar(']');
}

int main(int argc, char **argv)
{
    amdsmi_bdf_t ids[2];
    amdsmi_processor_handle gpu[2];
    if (argc != 3 || parse_bdf(argv[1], &ids[0]) || parse_bdf(argv[2], &ids[1]) ||
        ids[0].as_uint == ids[1].as_uint) {
        fprintf(stderr, "Usage: %s GPU0_BDF GPU1_BDF (distinct PCI devices)\n", argv[0]);
        return 2;
    }
    amdsmi_status_t rc = amdsmi_init(AMDSMI_INIT_AMD_GPUS);
    if (rc != AMDSMI_STATUS_SUCCESS) {
        fprintf(stderr, "AMD SMI init status %d\n", rc);
        return 1;
    }
    int result = 0;
    amdsmi_version_t version = {0};
    rc = amdsmi_get_lib_version(&version);
    printf("{\"type\":\"library\",\"status\":%d,\"version\":[%u,%u,%u]}\n",
           rc, version.major, version.minor, version.release);
    for (int i = 0; i < 2; ++i) {
        rc = amdsmi_get_processor_handle_from_bdf(ids[i], &gpu[i]);
        if (rc != AMDSMI_STATUS_SUCCESS) {
            fprintf(stderr, "Cannot resolve %s: status %d\n", argv[i+1], rc);
            result = 1;
            goto done;
        }
        amdsmi_gpu_metrics_t metrics;
        memset(&metrics, 0xff, sizeof metrics);
        rc = amdsmi_get_gpu_metrics_info(gpu[i], &metrics);
        struct timespec now;
        clock_gettime(CLOCK_MONOTONIC, &now);
        printf("{\"type\":\"metrics\",\"gpu\":%d,\"bdf\":\"%s\",\"monotonic_s\":%lld.%09ld,\"status\":%d",
               i, argv[i+1], (long long)now.tv_sec, now.tv_nsec, rc);
        if (rc == AMDSMI_STATUS_SUCCESS) {
            printf(",\"table_revision\":[%u,%u],\"unit\":\"vendor KB\",\"read\":",
                   metrics.common_header.format_revision, metrics.common_header.content_revision);
            counters(metrics.xgmi_read_data_acc);
            fputs(",\"write\":", stdout);
            counters(metrics.xgmi_write_data_acc);
        }
        puts("}");
    }
    for (int i = 0; i < 2; ++i) {
        uint64_t hops = 0;
        amdsmi_link_type_t type = AMDSMI_LINK_TYPE_XGMI;
        rc = amdsmi_topo_get_link_type(gpu[i], gpu[1-i], &hops, &type);
        printf("{\"type\":\"topology\",\"src\":%d,\"status\":%d", i, rc);
        if (rc == AMDSMI_STATUS_SUCCESS)
            printf(",\"link_type\":%d,\"xgmi\":%s,\"hops\":%" PRIu64,
                   type, type == AMDSMI_LINK_TYPE_XGMI ? "true" : "false", hops);
        puts("}");
    }
done:
    amdsmi_shut_down();
    return result;
}
