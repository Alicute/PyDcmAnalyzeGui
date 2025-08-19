#!/bin/bash

echo "正在使用uv启动16位DICOM图像分析器..."

# 检查uv是否安装
if ! command -v uv &> /dev/null; then
    echo "错误：未找到uv，请先安装uv"
    echo "安装命令：pip install uv"
    exit 1
fi

# 检查虚拟环境
if [ ! -d ".venv" ]; then
    echo "创建虚拟环境..."
    uv venv
fi

# 激活虚拟环境并检查依赖项
echo "检查依赖项..."
if ! uv run -q python -c "import PySide6" 2>/dev/null; then
    echo "正在安装依赖项，请稍候..."
    uv pip install -r requirements.txt
    if [ $? -ne 0 ]; then
        echo "错误：依赖项安装失败"
        exit 1
    fi
fi

# 启动应用程序
echo "启动应用程序..."
uv run python main.py