#!/usr/bin/env python3
import os
import subprocess
import pandas as pd
import glob
import re

def export_all_ncu_files():
    ncu_dir = "/home/victor/SpInfer/kernel_benchmark/ncu-result"
    output_dir = "/home/victor/SpInfer/kernel_benchmark/ncu-csv"
    
    os.makedirs(output_dir, exist_ok=True)
    
    ncu_files = glob.glob(os.path.join(ncu_dir, "*.ncu-rep"))
    ncu_files.sort()
    
    print(f"Found {len(ncu_files)} NCU files")
    
    exported_files = []
    
    for i, ncu_file in enumerate(ncu_files, 1):
        basename = os.path.basename(ncu_file).replace('.ncu-rep', '')
        print(f"[{i}/{len(ncu_files)}] Exporting {basename}...")
        
        # Export raw data
        raw_csv = os.path.join(output_dir, f"{basename}_raw.csv")
        cmd = ['ncu', '--import', ncu_file, '--csv', '--page', 'raw']
        
        try:
            with open(raw_csv, 'w') as f:
                result = subprocess.run(cmd, stdout=f, stderr=subprocess.PIPE, text=True, timeout=30)
            if result.returncode == 0:
                print(f"  Raw data: {raw_csv}")
                exported_files.append(raw_csv)
            else:
                print(f"  Raw data failed: {result.stderr[:100]}")
        except Exception as e:
            print(f"  Raw data error: {e}")
        
        # Export details
        details_csv = os.path.join(output_dir, f"{basename}_details.csv")
        cmd = ['ncu', '--import', ncu_file, '--csv', '--page', 'details']
        
        try:
            with open(details_csv, 'w') as f:
                result = subprocess.run(cmd, stdout=f, stderr=subprocess.PIPE, text=True, timeout=30)
            if result.returncode == 0:
                print(f"  Details: {details_csv}")
                exported_files.append(details_csv)
            else:
                print(f"  Details failed: {result.stderr[:100]}")
        except Exception as e:
            print(f"  Details error: {e}")
    
    return exported_files

def parse_filename_info(filename):
    basename = os.path.basename(filename)
    
    info = {
        'filename': basename,
        'block_size': None,
        'sparsity': None,
        'N': None,
        'test_type': 'unknown'
    }
    
    if 'BS' in basename and 'SP' in basename:
        match = re.search(r'BS(\d+)_SP(\d+)', basename)
        if match:
            info['block_size'] = int(match.group(1))
            info['sparsity'] = int(match.group(2))
            info['test_type'] = 'block_sparsity'
    elif re.match(r'spmm_test_\d+', basename):
        match = re.search(r'spmm_test_(\d+)', basename)
        if match:
            info['N'] = int(match.group(1))
            info['test_type'] = 'N_variation'
    
    return info

def analyze_csv_files(csv_files):
    print(f"\nAnalyzing {len(csv_files)} CSV files...")
    
    analysis_data = []
    
    for csv_file in csv_files:
        try:
            # Read CSV file
            df = pd.read_csv(csv_file)
            
            # Get file info
            file_info = parse_filename_info(csv_file)
            
            # Basic stats
            stats = {
                'filename': file_info['filename'],
                'block_size': file_info['block_size'],
                'sparsity': file_info['sparsity'],
                'N': file_info['N'],
                'test_type': file_info['test_type'],
                'rows': len(df),
                'columns': len(df.columns),
                'file_size_kb': os.path.getsize(csv_file) / 1024
            }
            
            # Try to extract key metrics if available
            if 'Duration' in df.columns:
                stats['avg_duration'] = df['Duration'].mean()
                stats['max_duration'] = df['Duration'].max()
            
            if 'TFLOPS' in df.columns:
                stats['avg_tflops'] = df['TFLOPS'].mean()
                stats['max_tflops'] = df['TFLOPS'].max()
            
            analysis_data.append(stats)
            print(f"  {file_info['filename']}: {len(df)} rows, {len(df.columns)} cols")
            
        except Exception as e:
            print(f"  Error analyzing {csv_file}: {e}")
    
    return pd.DataFrame(analysis_data)

def create_excel_report(analysis_df, output_file):
    print(f"\nCreating Excel report: {output_file}")
    
    with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
        # Analysis summary
        analysis_df.to_excel(writer, sheet_name='NCU_Analysis', index=False)
        
        # Group by test type
        if 'test_type' in analysis_df.columns:
            test_type_summary = analysis_df.groupby('test_type').agg({
                'filename': 'count',
                'rows': 'sum',
                'file_size_kb': 'sum',
                'avg_tflops': 'mean',
                'max_tflops': 'max'
            }).round(2)
            test_type_summary.to_excel(writer, sheet_name='Test_Type_Summary')
        
        # Block size analysis
        block_data = analysis_df[analysis_df['block_size'].notna()]
        if not block_data.empty:
            block_summary = block_data.groupby('block_size').agg({
                'filename': 'count',
                'avg_tflops': 'mean',
                'max_tflops': 'max',
                'file_size_kb': 'sum'
            }).round(2)
            block_summary.to_excel(writer, sheet_name='Block_Size_Analysis')
        
        # Sparsity analysis
        sparsity_data = analysis_df[analysis_df['sparsity'].notna()]
        if not sparsity_data.empty:
            sparsity_summary = sparsity_data.groupby('sparsity').agg({
                'filename': 'count',
                'avg_tflops': 'mean',
                'max_tflops': 'max',
                'file_size_kb': 'sum'
            }).round(2)
            sparsity_summary.to_excel(writer, sheet_name='Sparsity_Analysis')

def main():
    print("=== NCU Data Export and Analysis ===")
    
    # Export all NCU files
    csv_files = export_all_ncu_files()
    
    if not csv_files:
        print("No CSV files exported!")
        return
    
    print(f"\nSuccessfully exported {len(csv_files)} CSV files")
    
    # Analyze CSV files
    analysis_df = analyze_csv_files(csv_files)
    
    # Create Excel report
    output_file = "/home/victor/SpInfer/kernel_benchmark/NCU_Detailed_Analysis.xlsx"
    create_excel_report(analysis_df, output_file)
    
    print(f"\n? Complete! Excel report: {output_file}")
    print(f"? Analyzed {len(analysis_df)} files")
    print(f"? CSV files in: /home/victor/SpInfer/kernel_benchmark/ncu-csv/")

if __name__ == "__main__":
    main()