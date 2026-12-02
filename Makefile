CC ?= cc
NVCC ?= nvcc
CUDA_HOME ?= /usr/local/cuda
CFLAGS ?= -O2 -Wall -Wextra
CUDA_FLAGS ?=
BUILD := build

.PHONY: all gpu host test
all: $(BUILD)/libtriage.so
PYTHON_CONFIG ?= python3-config
ifneq ($(shell command -v $(PYTHON_CONFIG) 2>/dev/null),)
all: host
endif
host: $(BUILD)/_linux_metrics$(shell $(PYTHON_CONFIG) --extension-suffix)
gpu: all $(BUILD)/libtriage_cuda.so $(BUILD)/libtriage_nvml.so
test: all
	python3 -m unittest -v

$(BUILD):
	mkdir -p $@

$(BUILD)/libtriage.so: native/triage.c | $(BUILD)
	$(CC) -std=c11 $(CFLAGS) -shared -fPIC $< -o $@

$(BUILD)/_linux_metrics%.so: native/linux_metrics.c | $(BUILD)
	$(CC) -std=c11 $(CFLAGS) -shared -fPIC $$($(PYTHON_CONFIG) --includes) $< -o $@

$(BUILD)/workload.o: native/workload.c | $(BUILD)
	$(CC) -std=c11 $(CFLAGS) -fPIC -I$(CUDA_HOME)/include -c $< -o $@

$(BUILD)/libtriage_nvml.so: native/telemetry.c | $(BUILD)
	$(CC) -std=c11 $(CFLAGS) -shared -fPIC -I$(CUDA_HOME)/include $< -L$(CUDA_HOME)/lib64/stubs -lnvidia-ml -o $@

$(BUILD)/libtriage_cuda.so: native/canary.cu $(BUILD)/workload.o
	$(NVCC) $(CUDA_FLAGS) -Xcompiler -fPIC -shared $^ -lcublas -o $@

$(BUILD)/nvlink-delta: native/nvlink_delta.c | $(BUILD)
	$(CC) -std=c11 $(CFLAGS) $< -o $@

ROCM_HOME ?= /opt/rocm
HIP_HOME ?= $(ROCM_HOME)
HIP_LIBDIR ?= $(HIP_HOME)/lib
.PHONY: amd
amd: $(BUILD)/amd-probe $(BUILD)/hip-peer

$(BUILD)/amd-probe: native/amd_probe.c | $(BUILD)
	$(CC) -std=gnu11 $(CFLAGS) -I$(ROCM_HOME)/include $< -L$(ROCM_HOME)/lib -lamd_smi -o $@

$(BUILD)/hip-peer: native/hip_peer.c | $(BUILD)
	$(CC) -std=gnu11 $(CFLAGS) -D__HIP_PLATFORM_AMD__ -I$(HIP_HOME)/include $< -L$(HIP_LIBDIR) -lamdhip64 -pthread -o $@

$(BUILD)/peer-energy: native/peer_energy.c | $(BUILD)
	$(CC) -std=c11 $(CFLAGS) -I$(CUDA_HOME)/include $< -L$(CUDA_HOME)/lib64 -L$(CUDA_HOME)/lib64/stubs -lcudart -lnvidia-ml -pthread -o $@

CUPTI_HOME ?= $(CUDA_HOME)/extras/CUPTI
.PHONY: kernel-trace
kernel-trace: $(BUILD)/libkernel_trace.so

$(BUILD)/libkernel_trace.so: native/kernel_trace.c | $(BUILD)
	$(CC) -std=gnu11 $(CFLAGS) -shared -fPIC -I$(CUDA_HOME)/include -I$(CUPTI_HOME)/include $< -L$(CUPTI_HOME)/lib64 -Wl,-rpath,$(CUPTI_HOME)/lib64 -lcupti -o $@

.PHONY: nvidia-diagnostics
nvidia-diagnostics: $(BUILD)/nvidia-kernel-check $(BUILD)/nvidia-snapshot $(BUILD)/nvidia-kernel-log

$(BUILD)/nvidia-kernel-check: native/nvidia_kernel_check.c native/json_string.h | $(BUILD)
	$(CC) -std=c11 $(CFLAGS) -I$(CUDA_HOME)/include $< -L$(CUDA_HOME)/lib64/stubs -lcuda -o $@

$(BUILD)/nvidia-snapshot: native/nvidia_snapshot.c native/json_string.h | $(BUILD)
	$(CC) -std=c11 $(CFLAGS) -I$(CUDA_HOME)/include $< -L$(CUDA_HOME)/lib64/stubs -lnvidia-ml -ldl -o $@

$(BUILD)/nvidia-kernel-log: native/nvidia_kernel_log.c native/json_string.h | $(BUILD)
	$(CC) -std=c11 $(CFLAGS) $< -o $@
