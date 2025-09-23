#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
快速导出 NCU 文件数据
"""

import os
import subprocess
import pandas as pd
import glob
from pathlib import Path
import time

def export_ncu_file(ncu_file, output_dir):
    """导出单个 NCU 文件的数据"""
    basename = os.path.basename(ncu_file).replace('.ncu-rep', '')
    
    # 导出 CSV 格式的原始数据
    csv_file = os.path.join(output_dir, f"{basename}_raw.csv")
    cmd = ['ncu', '--import', ncu_file, '--csv', '--page', 'raw', '-o', csv_file]
    
    try:
        print(f"导出 {basename}...")
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        if result.returncode == 0:
            print(f"? {basename} 导出成功")
            return csv_file
        else:
            print(f"? {basename} 导出失败: {result.stderr}")
            return None
    except subprocess.TimeoutExpired:
        print(f"? {basename} 导出超时")
        return None
    except Exception as e:
        print(f"? {basename} 导出错误: {e}")
        return None

def export_ncu_details(ncu_file, output_dir):
    """导出 NCU 文件的详细信息"""
    basename = os.path.basename(ncu_file).replace('.ncu-rep', '')
    
    # 导出详细信息
    details_file = os.path.join(output_dir, f"{basename}_details.csv")
    cmd = ['ncu', '--import', ncu_file, '--csv', '--page', 'details', '-o', details_file]
    
    try:
        print(f"导出 {basename} 详细信息...")
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        if result.returncode == 0:
            print(f"? {basename} 详细信息导出成功")
            return details_file
        else:
            print(f"? {basename} 详细信息导出失败: {result.stderr}")
            return None
    except subprocess.TimeoutExpired:
        print(f"? {basename} 详细信息导出超时")
        return None
    except Exception as e:
        print(f"? {basename} 详细信息导出错误: {e}")
        return None

def main():
    ncu_dir = "/home/victor/SpInfer/kernel_benchmark/ncu-result"
    output_dir = "/home/victor/SpInfer/kernel_benchmark/ncu-exported"
    
    # 创建输出目录
    os.makedirs(output_dir, exist_ok=True)
    
    # 获取所有 NCU 文件
    ncu_files = glob.glob(os.path.join(ncu_dir, "*.ncu-rep"))
    ncu_files.sort()
    
    print(f"找到 {len(ncu_files)} 个 NCU 文件")
    print(f"输出目录: {output_dir}")
    
    exported_files = []
    
    # 批量导出
    for i, ncu_file in enumerate(ncu_files, 1):
        print(f"\n[{i}/{len(ncu_files)}] 处理: {os.path.basename(ncu_file)}")
        
        # 导出原始数据
        csv_file = export_ncu_file(ncu_file, output_dir)
        if csv_file:
            exported_files.append(csv_file)
        
        # 导出详细信息
        details_file = export_ncu_details(ncu_file, output_dir)
        if details_file:
            exported_files.append(details_file)
        
        # 短暂延迟避免系统过载
        time.sleep(0.5)
    
    print(f"\n? 导出完成!")
    print(f"? 输出目录: {output_dir}")
    print(f"? 成功导出 {len(exported_files)} 个文件")
    
    # 列出导出的文件
    print(f"\n? 导出的文件:")
    for file in sorted(exported_files):
        size = os.path.getsize(file) / 1024  # KB
        print(f"  - {os.path.basename(file)} ({size:.1f} KB)")

if __name__ == "__main__":
    main()
