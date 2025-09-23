#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Complete NCU CSV to Excel Converter
Convert all CSV files including raw data to Excel format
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

def extract_key_metrics(df, data_type):
    """Extract key performance metrics based on data type"""
    if data_type == 'details':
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
    
    elif data_type == 'raw':
        # For raw data, we'll extract basic info and create a summary
        metrics_dict = {
            'Total_Rows': len(df),
            'Kernel_Name': df['Kernel Name'].iloc[0] if 'Kernel Name' in df.columns else 'N/A',
            'Block_Size': df['Block Size'].iloc[0] if 'Block Size' in df.columns else 'N/A',
            'Grid_Size': df['Grid Size'].iloc[0] if 'Grid Size' in df.columns else 'N/A',
            'Device': df['Device'].iloc[0] if 'Device' in df.columns else 'N/A',
            'CC': df['CC'].iloc[0] if 'CC' in df.columns else 'N/A'
        }
        
        return metrics_dict
    
    return {}

def main():
    """Main function"""
    csv_dir = "/home/victor/SpInfer/kernel_benchmark/ncu-csv"
    output_file = "/home/victor/SpInfer/kernel_benchmark/NCU_Complete_Analysis.xlsx"
    
    if not os.path.exists(csv_dir):
        print(f"Error: CSV directory does not exist: {csv_dir}")
        return
    
    print("Processing all NCU CSV files...")
    
    # Get all CSV files
    csv_files = glob.glob(os.path.join(csv_dir, "*.csv"))
    print(f"Found {len(csv_files)} CSV files")
    
    # Process files and create summary
    details_data = []
    raw_data = []
    all_data = []
    
    for csv_file in csv_files:
        filename = os.path.basename(csv_file)
        bs_param, sp_param, data_type = parse_filename(filename)
        
        print(f"Processing: {filename}")
        
        try:
            df = pd.read_csv(csv_file)
            
            # Add metadata columns
            df['BS_Param'] = bs_param
            df['SP_Param'] = sp_param
            df['Data_Type'] = data_type
            df['File_Name'] = filename
            
            # Extract key metrics
            metrics = extract_key_metrics(df, data_type)
            
            # Create summary row
            summary_row = {
                'File_Name': filename,
                'BS_Param': bs_param,
                'SP_Param': sp_param,
                'Data_Type': data_type,
                **metrics
            }
            
            # Add to appropriate list
            if data_type == 'details':
                details_data.append(summary_row)
            elif data_type == 'raw':
                raw_data.append(summary_row)
            
            all_data.append(df)
            
        except Exception as e:
            print(f"Error processing {filename}: {e}")
            continue
    
    # Create Excel file
    if all_data:
        with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
            
            # Summary sheets
            if details_data:
                details_df = pd.DataFrame(details_data)
                details_df.to_excel(writer, sheet_name='Details_Summary', index=False)
                print("Created Details Summary sheet")
            
            if raw_data:
                raw_df = pd.DataFrame(raw_data)
                raw_df.to_excel(writer, sheet_name='Raw_Summary', index=False)
                print("Created Raw Summary sheet")
            
            # Combined summary
            combined_summary = details_data + raw_data
            if combined_summary:
                combined_df = pd.DataFrame(combined_summary)
                combined_df.to_excel(writer, sheet_name='All_Summary', index=False)
                print("Created All Summary sheet")
            
            # Separate sheets for each data type
            details_files = [df for df in all_data if df['Data_Type'].iloc[0] == 'details']
            raw_files = [df for df in all_data if df['Data_Type'].iloc[0] == 'raw']
            
            if details_files:
                details_combined = pd.concat(details_files, ignore_index=True)
                details_combined.to_excel(writer, sheet_name='All_Details', index=False)
                print("Created All Details sheet")
            
            if raw_files:
                raw_combined = pd.concat(raw_files, ignore_index=True)
                raw_combined.to_excel(writer, sheet_name='All_Raw', index=False)
                print("Created All Raw sheet")
            
            # Complete data sheet
            complete_df = pd.concat(all_data, ignore_index=True)
            complete_df.to_excel(writer, sheet_name='Complete_Data', index=False)
            print("Created Complete Data sheet")
        
        print(f"Excel file created: {output_file}")
        print(f"Total files processed: {len(all_data)}")
        print(f"Details files: {len(details_data)}")
        print(f"Raw files: {len(raw_data)}")
    else:
        print("No data to process")

if __name__ == "__main__":
    main()
