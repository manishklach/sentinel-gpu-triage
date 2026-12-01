CC ?= cc
NVCC ?= nvcc
CUDA_HOME ?= /usr/local/cuda
CFLAGS ?= -O2 -Wall -Wextra
CUDA_FLAGS ?=
BUILD := build

.PHONY: all gpu test
all: $(BUILD)/libtriage.so
gpu: all $(BUILD)/libtriage_cuda.so $(BUILD)/libtriage_nvml.so
test: all
	python3 -m unittest -v

$(BUILD):
	mkdir -p $@

$(BUILD)/libtriage.so: native/triage.c | $(BUILD)
	$(CC) -std=c11 $(CFLAGS) -shared -fPIC $< -o $@

$(BUILD)/workload.o: native/workload.c | $(BUILD)
	$(CC) -std=c11 $(CFLAGS) -fPIC -I$(CUDA_HOME)/include -c $< -o $@

$(BUILD)/libtriage_nvml.so: native/telemetry.c | $(BUILD)
	$(CC) -std=c11 $(CFLAGS) -shared -fPIC -I$(CUDA_HOME)/include $< -L$(CUDA_HOME)/lib64/stubs -lnvidia-ml -o $@

$(BUILD)/libtriage_cuda.so: native/canary.cu $(BUILD)/workload.o
	$(NVCC) $(CUDA_FLAGS) -Xcompiler -fPIC -shared $^ -lcublas -o $@
