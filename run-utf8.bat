@echo off
chcp 65001 >nul
echo 正在启动16位DICOM图像分析器...

REM 检查Python是否安装
python --version >nul 2>&1
if errorlevel 1 (
    echo 错误：未找到Python，请先安装Python 3.9或更高版本
    pause
    exit /b 1
)

REM 检查依赖项
echo 检查依赖项...
pip show PySide6 >nul 2>&1
if errorlevel 1 (
    echo 正在安装依赖项，请稍候...
    pip install -r requirements.txt
    if errorlevel 1 (
        echo 错误：依赖项安装失败
        pause
        exit /b 1
    )
)

REM 启动应用程序
echo 启动应用程序...
python main.py

pause