#!/bin/bash

echo "正在启动16位DICOM图像分析器..."

# 检查Python是否安装
if ! command -v python3 &> /dev/null; then
    echo "错误：未找到Python3，请先安装Python 3.9或更高版本"
    exit 1
fi

# 检查依赖项
echo "检查依赖项..."
if ! python3 -c "import PySide6" 2>/dev/null; then
    echo "正在安装依赖项，请稍候..."
    pip3 install -r requirements.txt
    if [ $? -ne 0 ]; then
        echo "错误：依赖项安装失败"
        exit 1
    fi
fi

# 启动应用程序
echo "启动应用程序..."
python3 main.py