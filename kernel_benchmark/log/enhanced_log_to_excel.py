#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Enhanced Kernel Benchmark Log to Excel Converter
Parse kernel_benchmark_9_16.log with detailed analysis and multiple sheets
"""

import pandas as pd
import re
import os
import numpy as np
from datetime import datetime

def parse_test_case(line):
    """Parse test case parameters from log line"""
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

def create_detailed_excel(test_cases, output_file):
    """Create detailed Excel file with multiple analysis sheets"""
    if not test_cases:
        print("No test cases found to process")
        return
    
    df = pd.DataFrame(test_cases)
    
    with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
        # 1. All Test Cases - Complete data
        df.to_excel(writer, sheet_name='All_Test_Cases', index=False)
        
        # 2. Performance Summary by Method
        performance_summary = []
        methods = ['SpInfer', 'FlashLLM_v1', 'CuBlas_TC']
        
        for method in methods:
            time_col = f'{method}_Time_ms'
            perf_col = f'{method}_Performance_TFLOPs'
            
            if time_col in df.columns and perf_col in df.columns:
                valid_data = df.dropna(subset=[time_col, perf_col])
                if not valid_data.empty:
                    summary_row = {
                        'Method': method,
                        'Test_Count': len(valid_data),
                        'Avg_Time_ms': valid_data[time_col].mean(),
                        'Min_Time_ms': valid_data[time_col].min(),
                        'Max_Time_ms': valid_data[time_col].max(),
                        'Std_Time_ms': valid_data[time_col].std(),
                        'Avg_Performance_TFLOPs': valid_data[perf_col].mean(),
                        'Min_Performance_TFLOPs': valid_data[perf_col].min(),
                        'Max_Performance_TFLOPs': valid_data[perf_col].max(),
                        'Std_Performance_TFLOPs': valid_data[perf_col].std()
                    }
                    performance_summary.append(summary_row)
        
        if performance_summary:
            perf_df = pd.DataFrame(performance_summary)
            perf_df.to_excel(writer, sheet_name='Performance_Summary', index=False)
        
        # 3. Speedup Analysis
        speedup_data = []
        for _, row in df.iterrows():
            if (pd.notna(row['SpInfer_Performance_TFLOPs']) and 
                pd.notna(row['FlashLLM_v1_Performance_TFLOPs']) and
                pd.notna(row['CuBlas_TC_Performance_TFLOPs'])):
                
                speedup_row = {
                    'M': row['M'],
                    'K': row['K'],
                    'N': row['N'],
                    'S': row['S'],
                    'SK': row['SK'],
                    'SpInfer_vs_FlashLLM_Speedup': row['SpInfer_Performance_TFLOPs'] / row['FlashLLM_v1_Performance_TFLOPs'] if row['FlashLLM_v1_Performance_TFLOPs'] > 0 else 0,
                    'SpInfer_vs_CuBlas_Speedup': row['SpInfer_Performance_TFLOPs'] / row['CuBlas_TC_Performance_TFLOPs'] if row['CuBlas_TC_Performance_TFLOPs'] > 0 else 0,
                    'FlashLLM_vs_CuBlas_Speedup': row['FlashLLM_v1_Performance_TFLOPs'] / row['CuBlas_TC_Performance_TFLOPs'] if row['CuBlas_TC_Performance_TFLOPs'] > 0 else 0,
                    'SpInfer_vs_FlashLLM_Time_Speedup': row['FlashLLM_v1_Time_ms'] / row['SpInfer_Time_ms'] if row['SpInfer_Time_ms'] > 0 else 0,
                    'SpInfer_vs_CuBlas_Time_Speedup': row['CuBlas_TC_Time_ms'] / row['SpInfer_Time_ms'] if row['SpInfer_Time_ms'] > 0 else 0
                }
                speedup_data.append(speedup_row)
        
        if speedup_data:
            speedup_df = pd.DataFrame(speedup_data)
            speedup_df.to_excel(writer, sheet_name='Speedup_Analysis', index=False)
        
        # 4. Analysis by Matrix Size (M, K, N)
        size_analysis = []
        for m in sorted(df['M'].unique()):
            for k in sorted(df['K'].unique()):
                for n in sorted(df['N'].unique()):
                    subset = df[(df['M'] == m) & (df['K'] == k) & (df['N'] == n)]
                    if not subset.empty:
                        analysis_row = {
                            'M': m,
                            'K': k,
                            'N': n,
                            'Test_Count': len(subset),
                            'Avg_SpInfer_Performance': subset['SpInfer_Performance_TFLOPs'].mean(),
                            'Avg_FlashLLM_Performance': subset['FlashLLM_v1_Performance_TFLOPs'].mean(),
                            'Avg_CuBlas_Performance': subset['CuBlas_TC_Performance_TFLOPs'].mean(),
                            'Avg_SpInfer_Time': subset['SpInfer_Time_ms'].mean(),
                            'Avg_FlashLLM_Time': subset['FlashLLM_v1_Time_ms'].mean(),
                            'Avg_CuBlas_Time': subset['CuBlas_TC_Time_ms'].mean(),
                            'Best_Method_Performance': subset[['SpInfer_Performance_TFLOPs', 'FlashLLM_v1_Performance_TFLOPs', 'CuBlas_TC_Performance_TFLOPs']].max().max(),
                            'Best_Method_Time': subset[['SpInfer_Time_ms', 'FlashLLM_v1_Time_ms', 'CuBlas_TC_Time_ms']].min().min()
                        }
                        size_analysis.append(analysis_row)
        
        if size_analysis:
            size_df = pd.DataFrame(size_analysis)
            size_df.to_excel(writer, sheet_name='Matrix_Size_Analysis', index=False)
        
        # 5. Sparsity Analysis (by S parameter)
        sparsity_analysis = []
        for s in sorted(df['S'].unique()):
            subset = df[df['S'] == s]
            if not subset.empty:
                sparsity_row = {
                    'Sparsity_S': s,
                    'Test_Count': len(subset),
                    'Avg_SpInfer_Performance': subset['SpInfer_Performance_TFLOPs'].mean(),
                    'Avg_FlashLLM_Performance': subset['FlashLLM_v1_Performance_TFLOPs'].mean(),
                    'Avg_CuBlas_Performance': subset['CuBlas_TC_Performance_TFLOPs'].mean(),
                    'Avg_NNZ': subset['NNZ'].mean(),
                    'Avg_bitmap_v3_NNZ': subset['bitmap_v3_NNZ'].mean(),
                    'Avg_max_nnz_intilev3': subset['max_nnz_intilev3'].mean()
                }
                sparsity_analysis.append(sparsity_row)
        
        if sparsity_analysis:
            sparsity_df = pd.DataFrame(sparsity_analysis)
            sparsity_df.to_excel(writer, sheet_name='Sparsity_Analysis', index=False)
        
        # 6. Top Performers
        top_performers = df.nlargest(20, 'SpInfer_Performance_TFLOPs')[
            ['M', 'K', 'N', 'S', 'SK', 'SpInfer_Performance_TFLOPs', 'SpInfer_Time_ms', 
             'FlashLLM_v1_Performance_TFLOPs', 'FlashLLM_v1_Time_ms',
             'CuBlas_TC_Performance_TFLOPs', 'CuBlas_TC_Time_ms']
        ]
        top_performers.to_excel(writer, sheet_name='Top_Performers', index=False)
        
        # 7. Error Analysis
        error_analysis = []
        for _, row in df.iterrows():
            if (pd.notna(row['SpInfer_TotalError']) and 
                pd.notna(row['FlashLLM_v1_TotalError'])):
                
                error_row = {
                    'M': row['M'],
                    'K': row['K'],
                    'N': row['N'],
                    'S': row['S'],
                    'SK': row['SK'],
                    'SpInfer_Error': row['SpInfer_TotalError'],
                    'FlashLLM_Error': row['FlashLLM_v1_TotalError'],
                    'Error_Difference': abs(row['SpInfer_TotalError'] - row['FlashLLM_v1_TotalError']),
                    'Relative_Error_Diff': abs(row['SpInfer_TotalError'] - row['FlashLLM_v1_TotalError']) / max(row['SpInfer_TotalError'], row['FlashLLM_v1_TotalError']) if max(row['SpInfer_TotalError'], row['FlashLLM_v1_TotalError']) > 0 else 0
                }
                error_analysis.append(error_row)
        
        if error_analysis:
            error_df = pd.DataFrame(error_analysis)
            error_df.to_excel(writer, sheet_name='Error_Analysis', index=False)
    
    print(f"Enhanced Excel file created: {output_file}")
    print(f"Total test cases processed: {len(test_cases)}")

def main():
    """Main function"""
    log_file = "/home/victor/SpInfer/kernel_benchmark/log/kernel_benchmark_9_16.log"
    output_file = "/home/victor/SpInfer/kernel_benchmark/Kernel_Benchmark_Enhanced_Analysis.xlsx"
    
    if not os.path.exists(log_file):
        print(f"Error: Log file does not exist: {log_file}")
        return
    
    print("Parsing kernel benchmark log file with enhanced analysis...")
    
    # Parse the log file
    test_cases = parse_log_file(log_file)
    
    if not test_cases:
        print("No test cases found in the log file")
        return
    
    # Create enhanced Excel file
    create_detailed_excel(test_cases, output_file)
    
    print("Enhanced processing completed!")
    print(f"Parsed {len(test_cases)} test cases from the log file")
    print("Created multiple analysis sheets:")
    print("- All_Test_Cases: Complete raw data")
    print("- Performance_Summary: Statistical summary by method")
    print("- Speedup_Analysis: Performance comparisons")
    print("- Matrix_Size_Analysis: Analysis by matrix dimensions")
    print("- Sparsity_Analysis: Analysis by sparsity parameter")
    print("- Top_Performers: Best performing test cases")
    print("- Error_Analysis: Numerical error comparison")

if __name__ == "__main__":
    main()
