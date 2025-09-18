#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
NCU CSV to Excel Converter
Convert all CSV files in kernel_benchmark/ncu-csv directory to Excel format
"""

import pandas as pd
import os
import glob
from pathlib import Path
import re

def parse_filename(filename):
    """Parse filename to extract test parameters"""
    # Remove file extension
    name = Path(filename).stem
    
    # Parse filename format: spmm_test_[BS_param]_[SP_param]_[type]
    # Example: spmm_test_BS8_SP40_details
    if 'spmm_test_8_' in name:
        # Handle spmm_test_8_details or spmm_test_8_raw format
        parts = name.split('_')
        if len(parts) >= 4:
            bs_param = "8"  # Default BS parameter
            sp_param = "N/A"  # No SP parameter
            data_type = parts[-1]  # details or raw
        else:
            bs_param = "N/A"
            sp_param = "N/A"
            data_type = "unknown"
    else:
        # Handle spmm_test_BS8_SP40_details format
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

def process_csv_files(csv_dir):
    """Process all CSV files"""
    csv_files = glob.glob(os.path.join(csv_dir, "*.csv"))
    
    # Store all data
    all_data = []
    summary_data = []
    
    print(f"Found {len(csv_files)} CSV files")
    
    for csv_file in csv_files:
        filename = os.path.basename(csv_file)
        bs_param, sp_param, data_type = parse_filename(filename)
        
        print(f"Processing file: {filename} (BS={bs_param}, SP={sp_param}, Type={data_type})")
        
        try:
            # Read CSV file
            df = pd.read_csv(csv_file)
            
            # Add test parameter columns
            df['BS_Param'] = bs_param
            df['SP_Param'] = sp_param
            df['Data_Type'] = data_type
            df['File_Name'] = filename
            
            # Add to total data
            all_data.append(df)
            
            # Extract key metrics for summary
            if 'details' in data_type:
                # Extract some key metrics
                key_metrics = df[df['Metric Name'].isin([
                    'Duration', 'Memory Throughput', 'Compute (SM) Throughput',
                    'L1/TEX Cache Throughput', 'L2 Cache Throughput'
                ])]
                
                if not key_metrics.empty:
                    summary_row = {
                        'File_Name': filename,
                        'BS_Param': bs_param,
                        'SP_Param': sp_param,
                        'Data_Type': data_type
                    }
                    
                    # Add key metrics
                    for _, row in key_metrics.iterrows():
                        metric_name = row['Metric Name']
                        metric_value = row['Metric Value']
                        summary_row[metric_name] = metric_value
                    
                    summary_data.append(summary_row)
            
        except Exception as e:
            print(f"Error processing file {filename}: {e}")
            continue
    
    return all_data, summary_data

def create_excel_file(all_data, summary_data, output_file):
    """Create Excel file"""
    with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
        
        # 1. Create summary sheet
        if summary_data:
            summary_df = pd.DataFrame(summary_data)
            summary_df.to_excel(writer, sheet_name='Summary', index=False)
            print("Created summary sheet")
        
        # 2. Create sheets grouped by data type
        data_types = set()
        for df in all_data:
            data_types.update(df['Data_Type'].unique())
        
        for data_type in data_types:
            # Filter data of this type
            type_data = []
            for df in all_data:
                type_df = df[df['Data_Type'] == data_type]
                if not type_df.empty:
                    type_data.append(type_df)
            
            if type_data:
                # Combine all data of the same type
                combined_df = pd.concat(type_data, ignore_index=True)
                
                # Sheet name length limit
                sheet_name = f"{data_type}_Data"[:31]  # Excel sheet name limit 31 characters
                combined_df.to_excel(writer, sheet_name=sheet_name, index=False)
                print(f"Created sheet: {sheet_name}")
        
        # 3. Create complete data sheet
        if all_data:
            complete_df = pd.concat(all_data, ignore_index=True)
            complete_df.to_excel(writer, sheet_name='Complete_Data', index=False)
            print("Created complete data sheet")
    
    print(f"Excel file generated: {output_file}")

def main():
    """Main function"""
    # Set paths
    csv_dir = "/home/victor/SpInfer/kernel_benchmark/ncu-csv"
    output_file = "/home/victor/SpInfer/kernel_benchmark/NCU_Results_Complete.xlsx"
    
    # Check if CSV directory exists
    if not os.path.exists(csv_dir):
        print(f"Error: CSV directory does not exist: {csv_dir}")
        return
    
    print("Starting to process NCU CSV data...")
    
    # Process CSV files
    all_data, summary_data = process_csv_files(csv_dir)
    
    if not all_data:
        print("No valid CSV data found")
        return
    
    # Create Excel file
    create_excel_file(all_data, summary_data, output_file)
    
    print("Processing completed!")
    print(f"Total processed {len(all_data)} CSV files")
    print(f"Generated {len(summary_data)} summary records")
    print(f"Output file: {output_file}")

if __name__ == "__main__":
    main()