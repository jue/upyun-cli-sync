# 又拍云文件同步脚本

## 概述

本项目提供一个 Python 脚本，用于从又拍云服务同步云端文件到本地目录。

主要文件：

- `sync_upyun.py` - 核心同步脚本
- `config.json` - 示例配置文件

## 功能特性

- 自动递归同步所有目录和文件
- 支持增量同步（只下载更新的文件）
- 自动创建本地目录结构
- 智能识别目录列表文件并下载其中内容
- 支持多种配置方式（命令行参数、配置文件、环境变量）
- 完整的错误处理和进度提示

## 环境准备

在运行脚本前，需要安装又拍云 Python SDK：

### 在 Debian/Ubuntu 系统上：

```bash
# 安装pip（如果系统未安装）
apt-get update && apt-get install -y python3-pip

# 安装upyun SDK
pip3 install --break-system-packages upyun
```

### 在 CentOS/RHEL 系统上：

```bash
# 安装pip（如果系统未安装）
sudo yum update && sudo yum install -y python3-pip
# 或者对于较新版本的系统
sudo dnf update && sudo dnf install -y python3-pip

# 安装upyun SDK
pip3 install --break-system-packages upyun
```

### 在 macOS 上：

```bash
# 如果没有安装pip，需要先安装
# 安装upyun SDK
pip3 install upyun
```

### 通用方法（推荐）：

```bash
# 使用pip安装upyun SDK
pip3 install upyun
```

## 使用方法

### 1. 命令行参数方式

```bash
# 基本用法
python3 sync_upyun.py --bucket <bucket_name> --operator <operator> --password <password> --local-path <local_path>

# 示例
python3 sync_upyun.py --bucket my-bucket --operator my-operator --password my-password --local-path ./my-local-dir
```

### 2. 配置文件方式

创建 `config.json` 文件：

```json
{
  "bucket": "your-bucket-name",
  "operator": "your-operator-name",
  "password": "your-password",
  "local_path": "/path/to/local/directory"
}
```

然后运行：

```bash
python3 sync_upyun.py --config config.json
```

### 3. 环境变量方式

```bash
export UPYUN_BUCKET=your-bucket-name
export UPYUN_OPERATOR=your-operator-name
export UPYUN_PASSWORD=your-password
export UPYUN_LOCAL_PATH=/path/to/local/directory

python3 sync_upyun.py
```

### 4. 参数优先级

参数优先级（从高到低）：

1. 命令行参数
2. 配置文件
3. 环境变量
4. 默认值

### 5. 帮助信息

```bash
python3 sync_upyun.py --help
```

## 脚本工作原理

1. 使用又拍云 API 获取远程目录列表
2. 递归遍历所有子目录
3. 智能识别目录列表文件（内容包含制表符分隔的文件信息）
4. 对比本地文件大小，只下载不存在或已更新的文件
5. 保持完整的目录结构

## 目录结构

脚本会保持云端的完整目录结构，例如（以实际同步的云端内容为准）：

```
<本地同步路径>/
├── assets/
│   ├── fonts/
│   │   └── [字体文件夹]
│   ├── images/
│   │   └── [图片文件夹]
│   └── scripts/
│       └── [脚本文件夹]
└── [其他文件和文件夹]
```

## 故障排除

### 常见问题

1. **模块未找到错误**：

   ```
   ModuleNotFoundError: No module named 'upyun'
   ```

   解决方案：安装 upyun 模块

   ```bash
   pip3 install --break-system-packages upyun
   ```

2. **权限错误**：
   确保脚本有权限创建目标目录和写入文件

3. **认证失败**：
   检查又拍云账号和密码是否正确

### 检查同步结果

同步完成后，可以使用以下命令检查文件：

```bash
# 查看目录结构
find /path/to/local/directory -type d | head -20

# 查看文件数量
find /path/to/local/directory -type f | wc -l
```

## 注意事项

1. 确保网络连接正常且有访问又拍云服务的权限
2. 确保有足够的磁盘空间存储同步的文件
3. 脚本会自动处理目录结构，无需手动创建子目录
4. 支持断点续传，如果同步中断可以重新运行脚本
5. 请妥善保管配置信息，不要将敏感信息提交到公共代码仓库
