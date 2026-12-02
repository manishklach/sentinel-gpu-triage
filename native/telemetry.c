#include <nvml.h>
#include <errno.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static nvmlReturn_t resolve(const char *selector, nvmlDevice_t *device)
{
    if (strncmp(selector, "GPU-", 4) == 0)
        return nvmlDeviceGetHandleByUUID(selector, device);
    char *end;
    errno = 0;
    unsigned long index = strtoul(selector, &end, 10);
    if (end == selector || *end || *selector == '-' || errno || index > UINT_MAX)
        return NVML_ERROR_INVALID_ARGUMENT;
    return nvmlDeviceGetHandleByIndex((unsigned)index, device);
}

const char *triage_nvml_init(void)
{
    nvmlReturn_t rc = nvmlInit_v2();
    return rc == NVML_SUCCESS ? NULL : nvmlErrorString(rc);
}

static const char *power_counter(nvmlDevice_t gpu, nvmlFieldValue_t *field)
{
    field->fieldId = NVML_FI_DEV_PERF_POLICY_POWER;
    nvmlReturn_t rc = nvmlDeviceGetFieldValues(gpu, 1, field);
    if (rc == NVML_SUCCESS) rc = field->nvmlReturn;
    if (rc != NVML_SUCCESS) return nvmlErrorString(rc);
    if (field->valueType != NVML_VALUE_TYPE_UNSIGNED_LONG_LONG)
        return "Unexpected power counter type";
    return NULL;
}

const char *triage_counter_sample(const char *selector, unsigned long long *ns, long long *timestamp_us)
{
    nvmlDevice_t gpu;
    nvmlReturn_t rc = resolve(selector, &gpu);
    if (rc != NVML_SUCCESS) return nvmlErrorString(rc);
    nvmlFieldValue_t field = {0};
    const char *error = power_counter(gpu, &field);
    if (error) return error;
    *ns = field.value.ullVal;
    *timestamp_us = field.timestamp;
    return NULL;
}

const char *triage_query(const char *selector, const char *key, char *out, unsigned size)
{
    nvmlDevice_t gpu;
    nvmlReturn_t rc = resolve(selector, &gpu);
    if (rc != NVML_SUCCESS) return nvmlErrorString(rc);
    unsigned value = 0, maximum;
    if (strcmp(key, "uuid") == 0) rc = nvmlDeviceGetUUID(gpu, out, size);
    else if (strcmp(key, "name") == 0) rc = nvmlDeviceGetName(gpu, out, size);
    else if (strcmp(key, "driver_version") == 0) rc = nvmlSystemGetDriverVersion(out, size);
    else if (strcmp(key, "clocks.current.sm") == 0) {
        rc = nvmlDeviceGetClockInfo(gpu, NVML_CLOCK_SM, &value);
        if (rc == NVML_SUCCESS) snprintf(out, size, "%u", value);
    } else if (strcmp(key, "temperature.gpu") == 0) {
        rc = nvmlDeviceGetTemperature(gpu, NVML_TEMPERATURE_GPU, &value);
        if (rc == NVML_SUCCESS) snprintf(out, size, "%u", value);
    } else if (strcmp(key, "clocks.current.memory") == 0) {
        rc = nvmlDeviceGetClockInfo(gpu, NVML_CLOCK_MEM, &value);
        if (rc == NVML_SUCCESS) snprintf(out, size, "%u", value);
    } else if (strcmp(key, "gpu_active_pct") == 0 || strcmp(key, "memory_active_pct") == 0) {
        nvmlUtilization_t rates;
        rc = nvmlDeviceGetUtilizationRates(gpu, &rates);
        if (rc == NVML_SUCCESS)
            snprintf(out, size, "%u", strcmp(key, "gpu_active_pct") == 0 ? rates.gpu : rates.memory);
    } else if (strcmp(key, "vram_used_pct") == 0) {
        nvmlMemory_t memory;
        rc = nvmlDeviceGetMemoryInfo(gpu, &memory);
        if (rc == NVML_SUCCESS) {
            if (!memory.total) return "Zero total device memory";
            snprintf(out, size, "%.4f", 100.0 * memory.used / memory.total);
        }
    } else if (strcmp(key, "pcie.tx_kbps") == 0 || strcmp(key, "pcie.rx_kbps") == 0) {
        nvmlPcieUtilCounter_t counter = strcmp(key, "pcie.tx_kbps") == 0
            ? NVML_PCIE_UTIL_TX_BYTES : NVML_PCIE_UTIL_RX_BYTES;
        rc = nvmlDeviceGetPcieThroughput(gpu, counter, &value);
        if (rc == NVML_SUCCESS) snprintf(out, size, "%u", value);
    } else if (strcmp(key, "clocks_event_reasons_counters.sw_power_capping") == 0) {
        nvmlFieldValue_t field = {0};
        const char *error = power_counter(gpu, &field);
        if (error) return error;
        snprintf(out, size, "%.3f", field.value.ullVal / 1000.0);
    } else {
        if (strcmp(key, "power.draw") == 0) rc = nvmlDeviceGetPowerUsage(gpu, &value);
        else if (strcmp(key, "enforced.power.limit") == 0)
            rc = nvmlDeviceGetEnforcedPowerLimit(gpu, &value);
        else if (strcmp(key, "power.limit") == 0)
            rc = nvmlDeviceGetPowerManagementLimit(gpu, &value);
        else if (strcmp(key, "power.min_limit") == 0)
            rc = nvmlDeviceGetPowerManagementLimitConstraints(gpu, &value, &maximum);
        else return "Unknown telemetry field";
        if (rc == NVML_SUCCESS) snprintf(out, size, "%.3f", value / 1000.0);
    }
    return rc == NVML_SUCCESS ? NULL : nvmlErrorString(rc);
}

const char *triage_set_limit(const char *selector, unsigned milliwatts)
{
    nvmlDevice_t gpu;
    nvmlReturn_t rc = resolve(selector, &gpu);
    if (rc == NVML_SUCCESS) rc = nvmlDeviceSetPowerManagementLimit(gpu, milliwatts);
    return rc == NVML_SUCCESS ? NULL : nvmlErrorString(rc);
}
