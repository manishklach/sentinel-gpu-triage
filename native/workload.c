/* One benchmark context per experiment. The caller serializes its operations. */
#include <cuda_runtime_api.h>
#include <cublas_v2.h>
#include <stddef.h>
#include <stdio.h>

static cublasHandle_t handle;
static void *matrix, *product;
enum { dim = 4096 };

void triage_workload_close(void)
{
    if (product) cudaFree(product);
    if (matrix) cudaFree(matrix);
    if (handle) cublasDestroy(handle);
    product = matrix = NULL;
    handle = NULL;
}

static const char *blas_error(cublasStatus_t status)
{
    static char message[64];
    snprintf(message, sizeof(message), "cuBLAS status %d", (int)status);
    return message;
}

const char *triage_workload_open(void)
{
    if (handle) return "Workload already open";
    cublasStatus_t blas = cublasCreate(&handle);
    if (blas != CUBLAS_STATUS_SUCCESS) return blas_error(blas);
    size_t bytes = (size_t)dim * dim * 2;
    cudaError_t rc = cudaMalloc(&matrix, bytes);
    if (rc == cudaSuccess) rc = cudaMalloc(&product, bytes);
    /* FP16 bit pattern 0x3c3c is finite and close to one. */
    if (rc == cudaSuccess) rc = cudaMemset(matrix, 0x3c, bytes);
    if (rc != cudaSuccess) triage_workload_close();
    return rc == cudaSuccess ? NULL : cudaGetErrorString(rc);
}

const char *triage_workload_step(void)
{
    const float alpha = 1, beta = 0;
    cublasStatus_t blas = cublasGemmEx(handle, CUBLAS_OP_N, CUBLAS_OP_N,
        dim, dim, dim, &alpha, matrix, CUDA_R_16F, dim, matrix, CUDA_R_16F,
        dim, &beta, product, CUDA_R_16F, dim, CUBLAS_COMPUTE_32F,
        CUBLAS_GEMM_DEFAULT_TENSOR_OP);
    if (blas != CUBLAS_STATUS_SUCCESS) return blas_error(blas);
    cudaError_t rc = cudaDeviceSynchronize();
    return rc == cudaSuccess ? NULL : cudaGetErrorString(rc);
}
