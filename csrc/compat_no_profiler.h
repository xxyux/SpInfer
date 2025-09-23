// csrc/compat_no_profiler.h
#pragma once
#include <cuda_runtime_api.h>
#if defined(CUDART_VERSION) && (CUDART_VERSION >= 12000)
// CUDA 12+：把旧 Runtime Profiling API 变成成功返回
inline cudaError_t cudaProfilerStart() { return cudaSuccess; }
inline cudaError_t cudaProfilerStop() { return cudaSuccess; }
inline cudaError_t cudaProfilerInitialize(const char*, const char*, const char*) { return cudaSuccess; }
#endif

#include <cuda.h>
#if defined(CUDA_VERSION) && (CUDA_VERSION >= 12000)
// CUDA 12+：把旧 Driver Profiling API 变成成功返回
inline CUresult cuProfilerStart() { return CUDA_SUCCESS; }
inline CUresult cuProfilerStop() { return CUDA_SUCCESS; }
inline CUresult cuProfilerInitialize(const char*, const char*, const char*) { return CUDA_SUCCESS; }
#endif
