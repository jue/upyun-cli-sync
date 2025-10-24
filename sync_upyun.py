#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
又拍云文件同步脚本
用于从又拍云服务同步云端文件到本地目录
"""

import os
import sys
import argparse
import json
import shutil
from pathlib import Path
from upyun import UpYun, FileStore


class UpYunSync:
    def __init__(self, bucket_name, operator, password, local_path):
        self.bucket_name = bucket_name
        self.operator = operator
        self.password = password
        self.local_path = Path(local_path)
        
        # 创建又拍云客户端
        self.client = UpYun(bucket_name, username=operator, password=password)
        
        # 创建本地目录（如果不存在）
        self.local_path.mkdir(parents=True, exist_ok=True)
        
    def list_remote_files(self, path="/"):
        """列出远程目录中的文件"""
        try:
            files = []
            for item in self.client.getlist(path):
                files.append({
                    'name': item['name'],
                    'size': int(item['size']),
                    'type': item['type'],
                    'time': int(item['time'])
                })
            return files
        except Exception as e:
            print(f"获取远程文件列表失败: {str(e)}")
            return []

    def download_file(self, remote_path, local_path):
        """下载单个文件"""
        try:
            # 确保本地目录存在
            local_path.parent.mkdir(parents=True, exist_ok=True)
            
            # 下载文件
            with open(local_path, 'wb') as f:
                self.client.get(remote_path, f)
            print(f"已下载: {remote_path} -> {local_path}")
            return True
        except Exception as e:
            print(f"下载文件失败 {remote_path}: {str(e)}")
            return False

    def sync_directory(self, remote_path="/"):
        """同步目录"""
        print(f"正在同步远程目录: {remote_path}")
        
        files = self.list_remote_files(remote_path)
        
        for file_info in files:
            name = file_info['name']
            file_type = file_info['type']
            remote_file_path = f"{remote_path}{name}".replace("//", "/")
            
            # 如果是目录（type为folder）或文件内容显示为目录列表，则处理为目录
            if file_type == 'folder':
                # 递归处理子目录
                # 通过解析远程路径来确定本地文件路径
                local_relative_path = remote_file_path.lstrip('/')
                sub_local_path = self.local_path / local_relative_path
                # 创建本地子目录
                sub_local_path.mkdir(parents=True, exist_ok=True)
                # 递归同步子目录
                self.sync_directory(remote_file_path + "/")
            else:
                # 检查是否可能是目录（根据文件内容判断）
                # 通过解析远程路径来确定本地文件路径
                local_relative_path = remote_file_path.lstrip('/')
                local_file_path = self.local_path / local_relative_path
                
                if self.is_directory_content(remote_file_path):
                    # 这实际上是一个目录，创建本地目录并递归处理
                    # 先删除可能已存在的同名文件
                    if local_file_path.exists() and local_file_path.is_file():
                        local_file_path.unlink() # 删除文件
                    local_file_path.mkdir(parents=True, exist_ok=True)
                    print(f"检测到目录: {remote_file_path}")
                    self.sync_directory(remote_file_path + "/")
                    
                    # 额外处理：如果此项目在云端是目录列表文件，则解析并下载其中的文件
                    self.process_directory_content(remote_file_path, local_file_path)
                else:
                    # 处理普通文件
                    # 确保父目录存在
                    local_file_path.parent.mkdir(parents=True, exist_ok=True)
                    
                    # 检查本地文件是否存在以及是否需要更新
                    if self.should_update_file(file_info, local_file_path):
                        # 如果本地存在同名目录，需要先删除
                        if local_file_path.exists() and local_file_path.is_dir():
                            shutil.rmtree(local_file_path)  # 删除目录
                        print(f"更新文件: {remote_file_path}")
                        self.download_file(remote_file_path, local_file_path)
                    else:
                        print(f"跳过文件 (无需更新): {remote_file_path}")

    def process_directory_content(self, remote_path, local_dir_path):
        """处理目录内容，下载其中列出的文件"""
        try:
            # 获取目录内容
            import io
            content_buffer = io.BytesIO()
            self.client.get(remote_path, content_buffer)
            content = content_buffer.getvalue().decode('utf-8', errors='ignore')
            
            # 解析目录内容并下载文件
            lines = content.strip().split('\n')
            for line in lines:
                if '\t' in line:
                    parts = line.split('\t')
                    if len(parts) >= 2:
                        file_name = parts[0]
                        file_type = parts[1]
                        
                        if file_type in ['F', 'N']:  # 文件类型
                            # 构建远程文件路径
                            remote_file_path = f"{remote_path.rstrip('/')}/{file_name}"
                            local_file_path = local_dir_path / file_name
                            
                            # 检查本地文件是否存在以及是否需要更新
                            if not local_file_path.exists():
                                print(f"下载目录内容文件: {remote_file_path}")
                                self.download_file(remote_file_path, local_file_path)
        except Exception as e:
            print(f"处理目录内容时出错 {remote_path}: {str(e)}")

    def is_directory_content(self, remote_path):
        """检查远程路径是否为目录（通过尝试获取内容并检查格式）"""
        try:
            # 尝试获取文件内容，看是否为目录列表格式
            import io
            content_buffer = io.BytesIO()
            self.client.get(remote_path, content_buffer)
            content = content_buffer.getvalue().decode('utf-8', errors='ignore')
            
            # 检查内容是否看起来像目录列表（包含制表符分隔的条目，如 "name\ttype\tsize\ttime"）
            lines = content.strip().split('\n')
            for line in lines:
                if '\t' in line:
                    parts = line.split('\t')
                    if len(parts) >= 2 and parts[1] in ['F', 'N', 'D']:  # F=file, N=file, D=directory
                        return True
            return False
        except:
            # 如果无法获取内容或解析失败，则不是目录
            return False

    def should_update_file(self, remote_file_info, local_path):
        """判断是否需要更新文件（基于修改时间和大小）"""
        if not local_path.exists():
            return True
        
        # 比较文件大小
        local_size = local_path.stat().st_size
        remote_size = remote_file_info['size']
        
        return local_size != remote_size


def load_config(config_file):
    """从配置文件加载配置"""
    config = {}
    if config_file and os.path.exists(config_file):
        with open(config_file, 'r', encoding='utf-8') as f:
            config = json.load(f)
    return config


def main():
    parser = argparse.ArgumentParser(description='又拍云文件同步工具')
    parser.add_argument('--bucket', '-b', help='又拍云空间名')
    parser.add_argument('--operator', '-o', help='操作员账号')
    parser.add_argument('--password', '-p', help='操作员密码')
    parser.add_argument('--local-path', '-l', help='本地同步路径')
    parser.add_argument('--config', '-c', help='配置文件路径')
    
    args = parser.parse_args()
    
    # 优先级：命令行参数 > 配置文件 > 环境变量 > 默认值
    config = load_config(args.config) if args.config else {}
    
    bucket_name = args.bucket or config.get('bucket') or os.getenv('UPYUN_BUCKET', 'viewer-lib')
    operator = args.operator or config.get('operator') or os.getenv('UPYUN_OPERATOR', 'juyircom')
    password = args.password or config.get('password') or os.getenv('UPYUN_PASSWORD', 'juyircom')
    local_path = args.local_path or config.get('local_path') or os.getenv('UPYUN_LOCAL_PATH', '/home/wwwroot/viewer.lib')
    
    # 如果使用默认值，提醒用户需要配置
    if bucket_name == 'viewer-lib' and operator == 'juyircom' and password == 'juyircom':
        print("警告: 使用了默认配置，请通过以下方式之一提供配置：")
        print("1. 命令行参数: --bucket <bucket> --operator <operator> --password <password> --local-path <path>")
        print("2. 配置文件: --config <config_file>")
        print("3. 环境变量: UPYUN_BUCKET, UPYUN_OPERATOR, UPYUN_PASSWORD, UPYUN_LOCAL_PATH")
        print()
    
    print("开始同步又拍云文件...")
    print(f"源: {bucket_name}")
    print(f"目标: {local_path}")
    
    try:
        # 创建同步实例
        sync = UpYunSync(bucket_name, operator, password, local_path)
        
        # 执行同步
        sync.sync_directory("/")
        
        print("同步完成！")
    except ImportError as e:
        print(f"缺少必要的依赖包: {str(e)}")
        print("请安装upyun包: pip3 install --break-system-packages upyun")
        sys.exit(1)
    except Exception as e:
        print(f"同步过程中出现错误: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    main()