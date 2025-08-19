@echo off
echo 正在使用uv启动16位DICOM图像分析器...

REM 检查uv是否安装
uv --version >nul 2>&1
if errorlevel 1 (
    echo 错误：未找到uv，请先安装uv
    echo 安装命令：pip install uv
    pause
    exit /b 1
)

REM 检查虚拟环境
if not exist ".venv" (
    echo 创建虚拟环境...
    uv venv
)

REM 激活虚拟环境并检查依赖项
echo 检查依赖项...
uv run -q python -c "import PySide6" >nul 2>&1
if errorlevel 1 (
    echo 正在安装依赖项，请稍候...
    uv pip install -r requirements.txt
    if errorlevel 1 (
        echo 错误：依赖项安装失败
        pause
        exit /b 1
    )
)

REM 启动应用程序
echo 启动应用程序...
uv run python main.py

pause