#include <cuda_runtime.h>
#include <stdint.h>

__global__ static void square_plus_three(int64_t *answers)
{
    int64_t i = blockIdx.x * blockDim.x + threadIdx.x;
    answers[i] = i * i + 3;
}

extern "C" const char *triage_canary(int device, int64_t answers[1024])
{
    int64_t *gpu = NULL;
    cudaError_t status = cudaSetDevice(device);
    if (status == cudaSuccess) status = cudaMalloc(&gpu, 1024 * sizeof(*gpu));
    if (status == cudaSuccess) {
        square_plus_three<<<4, 256>>>(gpu);
        status = cudaGetLastError();
    }
    if (status == cudaSuccess)
        status = cudaMemcpy(answers, gpu, 1024 * sizeof(*gpu), cudaMemcpyDeviceToHost);
    if (gpu) cudaFree(gpu);
    return status == cudaSuccess ? NULL : cudaGetErrorString(status);
}
