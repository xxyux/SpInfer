#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Simple NCU CSV to Excel Converter
Convert CSV files to Excel with focus on key metrics
"""

import pandas as pd
import os
import glob
from pathlib import Path
import re

def parse_filename(filename):
    """Parse filename to extract test parameters"""
    name = Path(filename).stem
    
    if 'spmm_test_8_' in name:
        parts = name.split('_')
        if len(parts) >= 4:
            bs_param = "8"
            sp_param = "N/A"
            data_type = parts[-1]
        else:
            bs_param = "N/A"
            sp_param = "N/A"
            data_type = "unknown"
    else:
        match = re.match(r'spmm_test_BS(\d+)_SP(\d+)_(.+)', name)
        if match:
            bs_param = match.group(1)
            sp_param = match.group(2)
            data_type = match.group(3)
        else:
            bs_param = "N/A"
            sp_param = "N/A"
            data_type = "unknown"
    
    return bs_param, sp_param, data_type

def extract_key_metrics(df):
    """Extract key performance metrics"""
    key_metrics = [
        'Duration', 'Memory Throughput', 'Compute (SM) Throughput',
        'L1/TEX Cache Throughput', 'L2 Cache Throughput', 'SM Frequency',
        'Elapsed Cycles', 'SM Active Cycles'
    ]
    
    metrics_dict = {}
    for metric in key_metrics:
        metric_row = df[df['Metric Name'] == metric]
        if not metric_row.empty:
            metrics_dict[metric] = metric_row.iloc[0]['Metric Value']
        else:
            metrics_dict[metric] = 'N/A'
    
    return metrics_dict

def main():
    """Main function"""
    csv_dir = "/home/victor/SpInfer/kernel_benchmark/ncu-csv"
    output_file = "/home/victor/SpInfer/kernel_benchmark/NCU_Results_Summary.xlsx"
    
    if not os.path.exists(csv_dir):
        print(f"Error: CSV directory does not exist: {csv_dir}")
        return
    
    print("Processing NCU CSV files...")
    
    # Get all CSV files
    csv_files = glob.glob(os.path.join(csv_dir, "*.csv"))
    print(f"Found {len(csv_files)} CSV files")
    
    # Process files and create summary
    summary_data = []
    
    for csv_file in csv_files:
        filename = os.path.basename(csv_file)
        bs_param, sp_param, data_type = parse_filename(filename)
        
        print(f"Processing: {filename}")
        
        try:
            df = pd.read_csv(csv_file)
            
            # Extract key metrics
            metrics = extract_key_metrics(df)
            
            # Create summary row
            summary_row = {
                'File_Name': filename,
                'BS_Param': bs_param,
                'SP_Param': sp_param,
                'Data_Type': data_type,
                **metrics
            }
            
            summary_data.append(summary_row)
            
        except Exception as e:
            print(f"Error processing {filename}: {e}")
            continue
    
    # Create Excel file
    if summary_data:
        summary_df = pd.DataFrame(summary_data)
        
        with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
            summary_df.to_excel(writer, sheet_name='Summary', index=False)
            
            # Create separate sheets for details and raw data
            details_data = summary_df[summary_df['Data_Type'] == 'details']
            raw_data = summary_df[summary_df['Data_Type'] == 'raw']
            
            if not details_data.empty:
                details_data.to_excel(writer, sheet_name='Details_Only', index=False)
            
            if not raw_data.empty:
                raw_data.to_excel(writer, sheet_name='Raw_Only', index=False)
        
        print(f"Excel file created: {output_file}")
        print(f"Total records: {len(summary_data)}")
    else:
        print("No data to process")

if __name__ == "__main__":
    main()
