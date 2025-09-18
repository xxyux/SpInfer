#!/usr/bin/env python3
import os
import subprocess
import glob

def export_ncu_files():
    ncu_dir = "/home/victor/SpInfer/kernel_benchmark/ncu-result"
    output_dir = "/home/victor/SpInfer/kernel_benchmark/ncu-exported"
    
    os.makedirs(output_dir, exist_ok=True)
    
    ncu_files = glob.glob(os.path.join(ncu_dir, "*.ncu-rep"))
    ncu_files.sort()
    
    print(f"Found {len(ncu_files)} NCU files")
    
    for i, ncu_file in enumerate(ncu_files, 1):
        basename = os.path.basename(ncu_file).replace('.ncu-rep', '')
        print(f"[{i}/{len(ncu_files)}] Exporting {basename}...")
        
        # Export raw data
        csv_file = os.path.join(output_dir, f"{basename}_raw.csv")
        cmd = ['ncu', '--import', ncu_file, '--csv', '--page', 'raw', '-o', csv_file]
        
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            if result.returncode == 0:
                print(f"  Raw data exported: {csv_file}")
            else:
                print(f"  Raw data failed: {result.stderr[:100]}")
        except Exception as e:
            print(f"  Raw data error: {e}")
        
        # Export details
        details_file = os.path.join(output_dir, f"{basename}_details.csv")
        cmd = ['ncu', '--import', ncu_file, '--csv', '--page', 'details', '-o', details_file]
        
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            if result.returncode == 0:
                print(f"  Details exported: {details_file}")
            else:
                print(f"  Details failed: {result.stderr[:100]}")
        except Exception as e:
            print(f"  Details error: {e}")

if __name__ == "__main__":
    export_ncu_files()
