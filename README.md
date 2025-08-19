# PyDcmAnalyzeGui - 16位DICOM图像分析软件

## 项目简介
这是一个使用Python和PySide6开发的16位DICOM图像分析GUI软件，支持加载三张DICOM图像进行对比分析。

## 功能特点
- 支持16位DICOM图像加载
- 7行4列网格布局界面
- 窗宽窗位调节（LUT实现）
- 直方图分析（3%-97%剔除）
- 图像对比分析（直方图、差值图、散点图、CDF）
- 基础灰度信息显示
- 操作日志记录

## 安装依赖

### 使用 uv（推荐）
```bash
# 安装 uv
pip install uv

# 运行程序（会自动创建虚拟环境和安装依赖）
# Linux/macOS:
./run-uv.sh
# Windows:
run-uv.bat

# 或者手动安装依赖
uv pip install -r requirements.txt
```

### 使用 pip
```bash
pip install -r requirements.txt
```

## 运行程序

### 使用 uv
```bash
# uv 会自动处理虚拟环境
uv run python main.py
```

### 使用 pip
```bash
python main.py
```

## 使用说明
1. 点击"加载图像1/2/3"按钮加载DICOM文件
2. 使用窗宽窗位滑块调节图像显示
3. 点击"灰度分析"查看直方图
4. 点击"对比分析"查看三张图像的对比结果
5. 右侧日志区域显示操作记录

## 技术栈
- Python 3.9+
- PySide6
- pydicom
- numpy
- matplotlib
- opencv-python
- SimpleITK