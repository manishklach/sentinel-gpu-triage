"""Collect NVML activity across one synchronized decode window on an H200."""
import math
import time

import pynvml as nv


class ActivityWindow:
    def __init__(self):
        nv.nvmlInit()
        self.handle = nv.nvmlDeviceGetHandleByIndex(0)
        self.samples = [nv.nvmlGpmSampleAlloc() for _ in range(2)]
        self.streaming = nv.nvmlGpmQueryIfStreamingEnabled(self.handle)
        if not self.streaming:
            nv.nvmlGpmSetStreamingEnabled(self.handle, 1)

    def begin(self):
        nv.nvmlGpmSampleGet(self.handle, self.samples[0])
        self.start_us = time.time_ns() // 1000

    def finish(self):
        end_us = time.time_ns() // 1000
        nv.nvmlGpmSampleGet(self.handle, self.samples[1])
        result = dict(start_us=self.start_us, end_us=end_us, gpm={}, history={})
        req = nv.c_nvmlGpmMetricsGet_t()
        req.version = nv.NVML_GPM_METRICS_GET_VERSION
        ids = [nv.NVML_GPM_METRIC_SM_UTIL, nv.NVML_GPM_METRIC_DRAM_BW_UTIL]
        req.numMetrics = len(ids)
        req.sample1, req.sample2 = self.samples
        for i, metric in enumerate(ids):
            req.metrics[i].metricId = metric
        nv.nvmlGpmMetricsGet(req)
        for metric in req.metrics[:len(ids)]:
            result["gpm"][str(metric.metricId)] = dict(status=metric.nvmlReturn,
                value=metric.value if math.isfinite(metric.value) else None)
        for name, kind in [("gpu", nv.NVML_GPU_UTILIZATION_SAMPLES),
                           ("memory", nv.NVML_MEMORY_UTILIZATION_SAMPLES)]:
            _, samples = nv.nvmlDeviceGetSamples(self.handle, kind, self.start_us-2_000_000)
            result["history"][name] = [[s.timeStamp,s.sampleValue.uiVal] for s in samples
                                       if s.timeStamp <= end_us]
        return result

    def close(self):
        for sample in self.samples:
            nv.nvmlGpmSampleFree(sample)
        if not self.streaming:
            nv.nvmlGpmSetStreamingEnabled(self.handle, 0)
