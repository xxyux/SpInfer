#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Kernel Benchmark Log to Excel Converter
Parse kernel_benchmark_9_16.log and convert to Excel format
"""

import pandas as pd
import re
import os
from datetime import datetime

def parse_test_case(line):
    """Parse test case parameters from log line"""
    # Example: "Running spinfer and cublas test case: M=8192, K=29568, N=8, S=40, SK=7"
    pattern = r'Running spinfer and cublas test case: M=(\d+), K=(\d+), N=(\d+), S=(\d+), SK=(\d+)'
    match = re.search(pattern, line)
    
    if match:
        return {
            'M': int(match.group(1)),
            'K': int(match.group(2)),
            'N': int(match.group(3)),
            'S': int(match.group(4)),
            'SK': int(match.group(5))
        }
    return None

def parse_performance_line(line):
    """Parse performance data from log line"""
    # Example: "FlashLLM_v1 	 -> 		 Time/ms: 3.349 	 Performance/TFLOPs: 1.16 	 TotalError: 1238.25"
    pattern = r'(\w+)\s+->\s+Time/ms:\s+([\d.]+)\s+Performance/TFLOPs:\s+([\d.]+)\s+TotalError:\s+([\d.]+)'
    match = re.search(pattern, line)
    
    if match:
        return {
            'Method': match.group(1),
            'Time_ms': float(match.group(2)),
            'Performance_TFLOPs': float(match.group(3)),
            'TotalError': float(match.group(4))
        }
    return None

def parse_nnz_info(line):
    """Parse NNZ information from log line"""
    # Example: "NumOffsets: 29570, NNZ: 145383588"
    pattern = r'NumOffsets:\s+(\d+),\s+NNZ:\s+(\d+)'
    match = re.search(pattern, line)
    
    if match:
        return {
            'NumOffsets': int(match.group(1)),
            'NNZ': int(match.group(2))
        }
    return None

def parse_bitmap_info(line):
    """Parse bitmap information from log line"""
    # Example: "num_global_tiles: 59136, bitmap v3 NNZ: 145546416, bitmap v3 median layer NNZ: 0,  max_nnz_intilev3: 2624"
    pattern = r'num_global_tiles:\s+(\d+),\s+bitmap v3 NNZ:\s+(\d+),\s+bitmap v3 median layer NNZ:\s+(\d+),\s+max_nnz_intilev3:\s+(\d+)'
    match = re.search(pattern, line)
    
    if match:
        return {
            'num_global_tiles': int(match.group(1)),
            'bitmap_v3_NNZ': int(match.group(2)),
            'bitmap_v3_median_layer_NNZ': int(match.group(3)),
            'max_nnz_intilev3': int(match.group(4))
        }
    return None

def parse_log_file(log_file_path):
    """Parse the entire log file"""
    test_cases = []
    current_test = None
    
    with open(log_file_path, 'r', encoding='utf-8') as f:
        for line_num, line in enumerate(f, 1):
            line = line.strip()
            
            # Parse test case parameters
            test_params = parse_test_case(line)
            if test_params:
                if current_test:
                    test_cases.append(current_test)
                current_test = {
                    'Line_Number': line_num,
                    'Test_Case': line,
                    **test_params,
                    'NumOffsets': None,
                    'NNZ': None,
                    'num_global_tiles': None,
                    'bitmap_v3_NNZ': None,
                    'bitmap_v3_median_layer_NNZ': None,
                    'max_nnz_intilev3': None,
                    'FlashLLM_v1_Time_ms': None,
                    'FlashLLM_v1_Performance_TFLOPs': None,
                    'FlashLLM_v1_TotalError': None,
                    'SpInfer_Time_ms': None,
                    'SpInfer_Performance_TFLOPs': None,
                    'SpInfer_TotalError': None,
                    'CuBlas_TC_Time_ms': None,
                    'CuBlas_TC_Performance_TFLOPs': None,
                    'CuBlas_TC_TotalError': None
                }
                continue
            
            if not current_test:
                continue
            
            # Parse NNZ information
            nnz_info = parse_nnz_info(line)
            if nnz_info:
                current_test.update(nnz_info)
                continue
            
            # Parse bitmap information
            bitmap_info = parse_bitmap_info(line)
            if bitmap_info:
                current_test.update(bitmap_info)
                continue
            
            # Parse performance data
            perf_data = parse_performance_line(line)
            if perf_data:
                method = perf_data['Method']
                if method == 'FlashLLM_v1':
                    current_test['FlashLLM_v1_Time_ms'] = perf_data['Time_ms']
                    current_test['FlashLLM_v1_Performance_TFLOPs'] = perf_data['Performance_TFLOPs']
                    current_test['FlashLLM_v1_TotalError'] = perf_data['TotalError']
                elif method == 'SpInfer':
                    current_test['SpInfer_Time_ms'] = perf_data['Time_ms']
                    current_test['SpInfer_Performance_TFLOPs'] = perf_data['Performance_TFLOPs']
                    current_test['SpInfer_TotalError'] = perf_data['TotalError']
                elif method == 'CuBlas_TC':
                    current_test['CuBlas_TC_Time_ms'] = perf_data['Time_ms']
                    current_test['CuBlas_TC_Performance_TFLOPs'] = perf_data['Performance_TFLOPs']
                    current_test['CuBlas_TC_TotalError'] = perf_data['TotalError']
                continue
    
    # Add the last test case
    if current_test:
        test_cases.append(current_test)
    
    return test_cases

def create_excel_file(test_cases, output_file):
    """Create Excel file with parsed data"""
    if not test_cases:
        print("No test cases found to process")
        return
    
    df = pd.DataFrame(test_cases)
    
    with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
        # Main data sheet
        df.to_excel(writer, sheet_name='All_Test_Cases', index=False)
        
        # Summary statistics
        summary_data = []
        
        # Group by different parameters for analysis
        for m in df['M'].unique():
            for k in df['K'].unique():
                for n in df['N'].unique():
                    subset = df[(df['M'] == m) & (df['K'] == k) & (df['N'] == n)]
                    if not subset.empty:
                        summary_row = {
                            'M': m,
                            'K': k,
                            'N': n,
                            'Test_Count': len(subset),
                            'Avg_SpInfer_Performance': subset['SpInfer_Performance_TFLOPs'].mean(),
                            'Avg_FlashLLM_Performance': subset['FlashLLM_v1_Performance_TFLOPs'].mean(),
                            'Avg_CuBlas_Performance': subset['CuBlas_TC_Performance_TFLOPs'].mean(),
                            'Avg_SpInfer_Time': subset['SpInfer_Time_ms'].mean(),
                            'Avg_FlashLLM_Time': subset['FlashLLM_v1_Time_ms'].mean(),
                            'Avg_CuBlas_Time': subset['CuBlas_TC_Time_ms'].mean()
                        }
                        summary_data.append(summary_row)
        
        if summary_data:
            summary_df = pd.DataFrame(summary_data)
            summary_df.to_excel(writer, sheet_name='Summary_Statistics', index=False)
        
        # Performance comparison sheet
        comparison_data = []
        for _, row in df.iterrows():
            if pd.notna(row['SpInfer_Performance_TFLOPs']) and pd.notna(row['FlashLLM_v1_Performance_TFLOPs']):
                comparison_row = {
                    'M': row['M'],
                    'K': row['K'],
                    'N': row['N'],
                    'S': row['S'],
                    'SK': row['SK'],
                    'SpInfer_vs_FlashLLM_Speedup': row['SpInfer_Performance_TFLOPs'] / row['FlashLLM_v1_Performance_TFLOPs'] if row['FlashLLM_v1_Performance_TFLOPs'] > 0 else 0,
                    'SpInfer_vs_CuBlas_Speedup': row['SpInfer_Performance_TFLOPs'] / row['CuBlas_TC_Performance_TFLOPs'] if row['CuBlas_TC_Performance_TFLOPs'] > 0 else 0,
                    'FlashLLM_vs_CuBlas_Speedup': row['FlashLLM_v1_Performance_TFLOPs'] / row['CuBlas_TC_Performance_TFLOPs'] if row['CuBlas_TC_Performance_TFLOPs'] > 0 else 0
                }
                comparison_data.append(comparison_row)
        
        if comparison_data:
            comparison_df = pd.DataFrame(comparison_data)
            comparison_df.to_excel(writer, sheet_name='Performance_Comparison', index=False)
    
    print(f"Excel file created: {output_file}")
    print(f"Total test cases processed: {len(test_cases)}")

def main():
    """Main function"""
    log_file = "/home/victor/SpInfer/kernel_benchmark/log/kernel_benchmark_9_16.log"
    output_file = "/home/victor/SpInfer/kernel_benchmark/Kernel_Benchmark_Analysis.xlsx"
    
    if not os.path.exists(log_file):
        print(f"Error: Log file does not exist: {log_file}")
        return
    
    print("Parsing kernel benchmark log file...")
    
    # Parse the log file
    test_cases = parse_log_file(log_file)
    
    if not test_cases:
        print("No test cases found in the log file")
        return
    
    # Create Excel file
    create_excel_file(test_cases, output_file)
    
    print("Processing completed!")
    print(f"Parsed {len(test_cases)} test cases from the log file")

if __name__ == "__main__":
    main()
