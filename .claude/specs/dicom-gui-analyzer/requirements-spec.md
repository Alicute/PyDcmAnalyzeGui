# 16位DICOM图像分析GUI软件 - 技术实现规范

## 问题陈述

### 业务问题
- 需要开发一个专业的16位DICOM图像分析工具
- 现有C#项目功能成熟但需要Python版本
- 医学图像分析需要精确的像素级处理
- 用户需要直观的GUI界面进行图像对比和分析

### 当前状态
- 项目为空目录，需要从零开始构建
- 已有参考项目提供成熟的功能需求和技术方案
- 需要支持大尺寸DICOM图像（2432x3072+）的高效处理

### 预期成果
- 完整的Python GUI应用程序，支持16位DICOM图像分析
- 7x4网格布局的专业界面
- 实时图像处理和分析功能
- 多图像对比和可视化能力

## 解决方案概述

### 技术架构
采用Python + PyQt5技术栈，结合专业的医学图像处理库，构建高性能的DICOM分析工具。

### 核心组件
1. **DICOM加载器** - 16位图像高效加载
2. **图像处理器** - 像素级处理和增强
3. **GUI界面** - 7x4网格布局的专业界面
4. **分析引擎** - 统计分析和对比功能
5. **可视化组件** - 直方图、散点图等图表

### 成功标准
- 能够加载和处理2432x3072+的16位DICOM图像
- 实现所有7x4网格布局功能
- 提供流畅的用户交互体验
- 生成准确的分析结果

## 技术实现

### 项目结构
```
PyDcmAnalyzeGui/
├── pyproject.toml              # uv项目配置
├── src/
│   ├── __init__.py
│   ├── main.py                # 应用程序入口点
│   ├── gui/
│   │   ├── __init__.py
│   │   ├── main_window.py     # 主窗口(7x4布局)
│   │   ├── image_widget.py    # DICOM图像显示组件
│   │   ├── histogram_widget.py # 直方图显示组件
│   │   └── comparison_widget.py # 对比分析组件
│   ├── core/
│   │   ├── __init__.py
│   │   ├── dicom_loader.py    # 16位DICOM加载器
│   │   ├── image_processor.py # 图像处理工具
│   │   └── lut_generator.py   # 窗宽窗位LUT生成器
│   └── utils/
│       ├── __init__.py
│       ├── logger.py          # 操作日志
│       └── font_helper.py     # 字体管理
└── resources/
    └── fonts/                 # 备用字体(微软雅黑等)
```

### 依赖配置 (pyproject.toml)
```toml
[project]
name = "PyDcmAnalyzeGui"
version = "0.1.0"
description = "16位DICOM图像分析GUI软件"
requires-python = ">=3.9"
dependencies = [
    "PyQt5>=5.15.0",
    "pydicom>=2.3.0",
    "numpy>=1.21.0",
    "matplotlib>=3.5.0",
    "opencv-python>=4.5.0",
    "SimpleITK>=2.2.0",
    "scipy>=1.9.0",
    "pandas>=1.5.0"
]

[build-system]
requires = ["setuptools>=65.0", "wheel"]
build-backend = "setuptools.build_meta"

[tool.setuptools]
package-dir = {"" = "src"}

[tool.setuptools.packages.find]
where = ["src"]
```

### 核心组件实现

#### 1. DICOM加载器 (dicom_loader.py)
```python
import pydicom
import numpy as np
from typing import Tuple, Dict, Optional

class DicomLoader:
    """16位DICOM图像加载器"""
    
    def __init__(self):
        self.current_image = None
        self.current_metadata = None
    
    def load_dicom(self, file_path: str) -> Tuple[np.ndarray, Dict]:
        """加载DICOM文件并返回图像数据和元数据"""
        try:
            ds = pydicom.dcmread(file_path)
            
            # 验证16位图像
            if not self._validate_16bit(ds):
                raise ValueError("不支持非16位DICOM图像")
            
            # 获取像素数据
            pixel_array = ds.pixel_array.astype(np.uint16)
            
            # 提取元数据
            metadata = {
                'filename': file_path,
                'rows': ds.Rows,
                'columns': ds.Columns,
                'bits_stored': ds.BitsStored,
                'window_center': getattr(ds, 'WindowCenter', None),
                'window_width': getattr(ds, 'WindowWidth', None),
                'rescale_slope': getattr(ds, 'RescaleSlope', 1.0),
                'rescale_intercept': getattr(ds, 'RescaleIntercept', 0.0)
            }
            
            self.current_image = pixel_array
            self.current_metadata = metadata
            
            return pixel_array, metadata
            
        except Exception as e:
            raise Exception(f"加载DICOM文件失败: {str(e)}")
    
    def _validate_16bit(self, dataset) -> bool:
        """验证是否为16位DICOM图像"""
        return hasattr(dataset, 'BitsStored') and dataset.BitsStored == 16
    
    def get_image_stats(self, image: np.ndarray) -> Dict:
        """获取图像统计信息"""
        return {
            'min': np.min(image),
            'max': np.max(image),
            'mean': np.mean(image),
            'std': np.std(image),
            'median': np.median(image)
        }
```

#### 2. 图像显示组件 (image_widget.py)
```python
from PyQt5.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QSlider, QPushButton
from PyQt5.QtGui import QPixmap, QImage, QPainter
from PyQt5.QtCore import Qt, pyqtSignal
import numpy as np
import cv2

class DicomImageWidget(QWidget):
    """DICOM图像显示组件"""
    
    window_level_changed = pyqtSignal(int, int)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.image_data = None
        self.filename = ""
        self.window = 400
        self.level = 1000
        self.inverted = False
        self.lut = None
        self.init_ui()
    
    def init_ui(self):
        layout = QVBoxLayout()
        
        # 文件名显示
        self.filename_label = QLabel("未加载图像")
        self.filename_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.filename_label)
        
        # 图像显示区域
        self.image_label = QLabel()
        self.image_label.setMinimumSize(300, 300)
        self.image_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.image_label)
        
        # 控制面板
        controls_layout = QHBoxLayout()
        
        # 窗宽滑块
        self.window_slider = QSlider(Qt.Horizontal)
        self.window_slider.setRange(1, 65535)
        self.window_slider.setValue(400)
        self.window_slider.valueChanged.connect(self.on_window_changed)
        
        # 窗位滑块
        self.level_slider = QSlider(Qt.Horizontal)
        self.level_slider.setRange(0, 65535)
        self.level_slider.setValue(1000)
        self.level_slider.valueChanged.connect(self.on_level_changed)
        
        controls_layout.addWidget(QLabel("窗宽:"))
        controls_layout.addWidget(self.window_slider)
        controls_layout.addWidget(QLabel("窗位:"))
        controls_layout.addWidget(self.level_slider)
        
        # 反转按钮
        self.invert_btn = QPushButton("反转")
        self.invert_btn.clicked.connect(self.toggle_invert)
        controls_layout.addWidget(self.invert_btn)
        
        layout.addLayout(controls_layout)
        self.setLayout(layout)
    
    def set_image(self, image: np.ndarray, filename: str):
        """设置图像数据"""
        self.image_data = image
        self.filename = filename
        self.filename_label.setText(filename)
        
        # 自动计算窗宽窗位
        self.auto_window_level()
        self.update_display()
    
    def auto_window_level(self):
        """自动计算窗宽窗位"""
        if self.image_data is None:
            return
        
        # 使用百分位数法
        p2, p98 = np.percentile(self.image_data, [2, 98])
        self.window = p98 - p2
        self.level = (p98 + p2) / 2
        
        self.window_slider.setValue(int(self.window))
        self.level_slider.setValue(int(self.level))
    
    def generate_lut(self):
        """生成查找表"""
        if self.image_data is None:
            return
        
        self.lut = np.zeros(65536, dtype=np.uint8)
        
        # 应用窗宽窗位
        for i in range(65536):
            value = ((i - self.level + self.window / 2) * 255 / self.window)
            value = np.clip(value, 0, 255)
            self.lut[i] = int(value)
        
        if self.inverted:
            self.lut = 255 - self.lut
    
    def update_display(self):
        """更新图像显示"""
        if self.image_data is None:
            return
        
        self.generate_lut()
        
        # 应用LUT
        display_image = self.lut[self.image_data]
        
        # 转换为QImage
        height, width = display_image.shape
        bytes_per_line = width
        q_image = QImage(display_image.data, width, height, bytes_per_line, QImage.Format_Grayscale8)
        
        # 缩放以适应显示区域
        pixmap = QPixmap.fromImage(q_image)
        scaled_pixmap = pixmap.scaled(self.image_label.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation)
        
        self.image_label.setPixmap(scaled_pixmap)
    
    def on_window_changed(self, value):
        """窗宽改变事件"""
        self.window = value
        self.window_level_changed.emit(self.window, self.level)
        self.update_display()
    
    def on_level_changed(self, value):
        """窗位改变事件"""
        self.level = value
        self.window_level_changed.emit(self.window, self.level)
        self.update_display()
    
    def toggle_invert(self):
        """切换图像反转"""
        self.inverted = not self.inverted
        self.update_display()
    
    def reset_window_level(self):
        """重置窗宽窗位"""
        self.auto_window_level()
```

#### 3. 直方图组件 (histogram_widget.py)
```python
from PyQt5.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel
from PyQt5.QtCore import pyqtSignal
import matplotlib.pyplot as plt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
import numpy as np

class HistogramWidget(QWidget):
    """直方图显示组件"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.image_data = None
        self.log_scale = False
        self.histogram_data = None
        self.init_ui()
    
    def init_ui(self):
        layout = QVBoxLayout()
        
        # 标题
        title_label = QLabel("直方图分析")
        title_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(title_label)
        
        # matplotlib图表
        self.figure = Figure(figsize=(5, 4))
        self.canvas = FigureCanvas(self.figure)
        layout.addWidget(self.canvas)
        
        # 控制按钮
        controls_layout = QHBoxLayout()
        
        self.log_btn = QPushButton("对数刻度")
        self.log_btn.clicked.connect(self.toggle_log_scale)
        
        self.percentile_btn = QPushButton("3%-97%")
        self.percentile_btn.clicked.connect(self.apply_percentile_filter)
        
        controls_layout.addWidget(self.log_btn)
        controls_layout.addWidget(self.percentile_btn)
        
        layout.addLayout(controls_layout)
        self.setLayout(layout)
    
    def update_histogram(self, image: np.ndarray):
        """更新直方图"""
        self.image_data = image
        self.histogram_data = self.calculate_histogram(image)
        self.plot_histogram()
    
    def calculate_histogram(self, image: np.ndarray) -> np.ndarray:
        """计算直方图数据"""
        hist, bins = np.histogram(image.flatten(), bins=65536, range=(0, 65535))
        return hist
    
    def plot_histogram(self):
        """绘制直方图"""
        if self.histogram_data is None:
            return
        
        self.figure.clear()
        ax = self.figure.add_subplot(111)
        
        # 绘制直方图
        x = np.arange(65536)
        if self.log_scale:
            ax.semilogy(x, self.histogram_data)
        else:
            ax.plot(x, self.histogram_data)
        
        ax.set_xlabel('像素值')
        ax.set_ylabel('频次')
        ax.set_title('16位直方图')
        ax.grid(True, alpha=0.3)
        
        # 设置x轴范围
        ax.set_xlim(0, 65535)
        
        self.canvas.draw()
    
    def toggle_log_scale(self):
        """切换对数刻度"""
        self.log_scale = not self.log_scale
        self.log_btn.setText("线性刻度" if self.log_scale else "对数刻度")
        self.plot_histogram()
    
    def apply_percentile_filter(self):
        """应用3%-97%百分位过滤"""
        if self.image_data is None:
            return
        
        p3, p97 = np.percentile(self.image_data, [3, 97])
        
        # 在图上标记百分位
        self.figure.clear()
        ax = self.figure.add_subplot(111)
        
        x = np.arange(65536)
        if self.log_scale:
            ax.semilogy(x, self.histogram_data)
        else:
            ax.plot(x, self.histogram_data)
        
        # 标记百分位
        ax.axvline(x=p3, color='red', linestyle='--', label='3%')
        ax.axvline(x=p97, color='blue', linestyle='--', label='97%')
        
        ax.set_xlabel('像素值')
        ax.set_ylabel('频次')
        ax.set_title(f'直方图 (3%-97%: {p3:.0f}-{p97:.0f})')
        ax.legend()
        ax.grid(True, alpha=0.3)
        ax.set_xlim(0, 65535)
        
        self.canvas.draw()
```

#### 4. 对比分析组件 (comparison_widget.py)
```python
from PyQt5.QtWidgets import QWidget, QVBoxLayout, QGridLayout, QLabel
from PyQt5.QtCore import Qt
import matplotlib.pyplot as plt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
import numpy as np

class ComparisonWidget(QWidget):
    """对比分析组件"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.images = [None, None, None]
        self.init_ui()
    
    def init_ui(self):
        layout = QVBoxLayout()
        
        # 标题
        title_label = QLabel("对比分析")
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setStyleSheet("font-size: 14px; font-weight: bold;")
        layout.addWidget(title_label)
        
        # 2x2网格布局
        grid_layout = QGridLayout()
        
        # 直方图对比
        self.hist_canvas = FigureCanvas(Figure(figsize=(4, 3)))
        grid_layout.addWidget(self.hist_canvas, 0, 0)
        
        # 差值图像
        self.diff_canvas = FigureCanvas(Figure(figsize=(4, 3)))
        grid_layout.addWidget(self.diff_canvas, 0, 1)
        
        # 散点图
        self.scatter_canvas = FigureCanvas(Figure(figsize=(4, 3)))
        grid_layout.addWidget(self.scatter_canvas, 1, 0)
        
        # CDF对比
        self.cdf_canvas = FigureCanvas(Figure(figsize=(4, 3)))
        grid_layout.addWidget(self.cdf_canvas, 1, 1)
        
        layout.addLayout(grid_layout)
        self.setLayout(layout)
    
    def update_comparisons(self, image1: np.ndarray, image2: np.ndarray, image3: np.ndarray):
        """更新对比分析"""
        self.images[0] = image1
        self.images[1] = image2
        self.images[2] = image3
        
        self.plot_histogram_comparison()
        self.plot_difference_image()
        self.plot_scatter_plot()
        self.plot_cdf_comparison()
    
    def plot_histogram_comparison(self):
        """绘制直方图对比"""
        self.hist_canvas.figure.clear()
        ax = self.hist_canvas.figure.add_subplot(111)
        
        colors = ['red', 'green', 'blue']
        labels = ['图像1', '图像2', '图像3']
        
        for i, (image, color, label) in enumerate(zip(self.images, colors, labels)):
            if image is not None:
                hist, bins = np.histogram(image.flatten(), bins=256, range=(0, 65535))
                ax.plot(bins[:-1], hist, color=color, label=label, alpha=0.7)
        
        ax.set_xlabel('像素值')
        ax.set_ylabel('频次')
        ax.set_title('直方图对比')
        ax.legend()
        ax.grid(True, alpha=0.3)
        
        self.hist_canvas.draw()
    
    def plot_difference_image(self):
        """绘制差值图像"""
        self.diff_canvas.figure.clear()
        ax = self.diff_canvas.figure.add_subplot(111)
        
        if self.images[0] is not None and self.images[1] is not None:
            diff = self.images[0].astype(np.float32) - self.images[1].astype(np.float32)
            im = ax.imshow(diff, cmap='RdBu', aspect='auto')
            ax.set_title('图像1 - 图像2')
            self.diff_canvas.figure.colorbar(im, ax=ax)
        
        self.diff_canvas.draw()
    
    def plot_scatter_plot(self):
        """绘制散点图"""
        self.scatter_canvas.figure.clear()
        ax = self.scatter_canvas.figure.add_subplot(111)
        
        if self.images[0] is not None and self.images[1] is not None:
            # 采样以提高性能
            sample_size = min(10000, self.images[0].size)
            indices = np.random.choice(self.images[0].size, sample_size, replace=False)
            
            x = self.images[0].flatten()[indices]
            y = self.images[1].flatten()[indices]
            
            ax.scatter(x, y, alpha=0.5, s=1)
            ax.set_xlabel('图像1像素值')
            ax.set_ylabel('图像2像素值')
            ax.set_title('像素值相关性')
            ax.grid(True, alpha=0.3)
        
        self.scatter_canvas.draw()
    
    def plot_cdf_comparison(self):
        """绘制CDF对比"""
        self.cdf_canvas.figure.clear()
        ax = self.cdf_canvas.figure.add_subplot(111)
        
        colors = ['red', 'green', 'blue']
        labels = ['图像1', '图像2', '图像3']
        
        for i, (image, color, label) in enumerate(zip(self.images, colors, labels)):
            if image is not None:
                sorted_data = np.sort(image.flatten())
                cdf = np.arange(1, len(sorted_data) + 1) / len(sorted_data)
                ax.plot(sorted_data, cdf, color=color, label=label, alpha=0.7)
        
        ax.set_xlabel('像素值')
        ax.set_ylabel('累积概率')
        ax.set_title('累积分布函数对比')
        ax.legend()
        ax.grid(True, alpha=0.3)
        
        self.cdf_canvas.draw()
```

#### 5. 主窗口 (main_window.py)
```python
from PyQt5.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                            QGridLayout, QPushButton, QTextEdit, QLabel,
                            QFileDialog, QMessageBox, QApplication)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QFont
import sys
import logging

from .image_widget import DicomImageWidget
from .histogram_widget import HistogramWidget
from .comparison_widget import ComparisonWidget
from ..core.dicom_loader import DicomLoader
from ..utils.logger import setup_logger
from ..utils.font_helper import FontHelper

class MainWindow(QMainWindow):
    """主窗口 - 7x4网格布局"""
    
    def __init__(self):
        super().__init__()
        self.dicom_loader = DicomLoader()
        self.loaded_images = [None, None, None]
        self.loaded_filenames = ["", "", ""]
        self.logger = setup_logger()
        self.font_helper = FontHelper()
        
        self.init_ui()
        self.setup_connections()
    
    def init_ui(self):
        self.setWindowTitle("16位DICOM图像分析器")
        self.setGeometry(100, 100, 1400, 900)
        
        # 设置字体
        self.font_helper.apply_font(self)
        
        # 中央组件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # 7x4网格布局
        self.grid_layout = QGridLayout()
        central_widget.setLayout(self.grid_layout)
        
        # 第0行：按钮
        self.create_button_row()
        
        # 第1行：图像显示区域
        self.create_image_row()
        
        # 第2行：直方图区域
        self.create_histogram_row()
        
        # 第3行：对比分析区域
        self.create_comparison_row()
        
        # 第4行：基本信息区域
        self.create_info_row()
        
        # 第5行：预留区域
        self.create_reserved_row()
        
        # 第6行：日志区域
        self.create_log_row()
    
    def create_button_row(self):
        """创建按钮行"""
        button_layout = QHBoxLayout()
        
        # 加载图像按钮
        self.load_buttons = []
        for i in range(3):
            btn = QPushButton(f"加载图像{i+1}")
            btn.clicked.connect(lambda checked, idx=i: self.load_image(idx))
            button_layout.addWidget(btn)
            self.load_buttons.append(btn)
        
        # 分析按钮
        self.grayscale_btn = QPushButton("灰度分析")
        self.grayscale_btn.clicked.connect(self.analyze_grayscale)
        button_layout.addWidget(self.grayscale_btn)
        
        self.comparison_btn = QPushButton("对比分析")
        self.comparison_btn.clicked.connect(self.analyze_comparison)
        button_layout.addWidget(self.comparison_btn)
        
        self.advanced_btn = QPushButton("高级分析")
        self.advanced_btn.clicked.connect(self.advanced_analysis)
        button_layout.addWidget(self.advanced_btn)
        
        # 添加到网格布局
        container = QWidget()
        container.setLayout(button_layout)
        self.grid_layout.addWidget(container, 0, 0, 1, 4)
    
    def create_image_row(self):
        """创建图像显示行"""
        self.image_widgets = []
        
        for i in range(3):
            widget = DicomImageWidget()
            self.image_widgets.append(widget)
            self.grid_layout.addWidget(widget, 1, i)
        
        # 日志组件
        self.log_widget = QTextEdit()
        self.log_widget.setReadOnly(True)
        self.log_widget.setMaximumHeight(200)
        self.grid_layout.addWidget(self.log_widget, 1, 3)
    
    def create_histogram_row(self):
        """创建直方图行"""
        self.histogram_widgets = []
        
        for i in range(3):
            widget = HistogramWidget()
            self.histogram_widgets.append(widget)
            self.grid_layout.addWidget(widget, 2, i)
    
    def create_comparison_row(self):
        """创建对比分析行"""
        self.comparison_widget = ComparisonWidget()
        self.grid_layout.addWidget(self.comparison_widget, 3, 0, 1, 4)
    
    def create_info_row(self):
        """创建基本信息行"""
        self.info_widgets = []
        
        for i in range(3):
            widget = QTextEdit()
            widget.setReadOnly(True)
            widget.setMaximumHeight(100)
            self.info_widgets.append(widget)
            self.grid_layout.addWidget(widget, 4, i)
    
    def create_reserved_row(self):
        """创建预留行"""
        self.reserved_widgets = []
        
        for i in range(3):
            widget = QTextEdit()
            widget.setReadOnly(True)
            widget.setMaximumHeight(100)
            widget.setPlaceholderText("预留区域")
            self.reserved_widgets.append(widget)
            self.grid_layout.addWidget(widget, 5, i)
    
    def create_log_row(self):
        """创建日志行"""
        # 日志已在第1行第4列创建
        pass
    
    def setup_connections(self):
        """设置信号连接"""
        for widget in self.image_widgets:
            widget.window_level_changed.connect(self.on_window_level_changed)
    
    def load_image(self, index: int):
        """加载DICOM图像"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, f"选择DICOM图像{index+1}", "", "DICOM文件 (*.dcm);;所有文件 (*)"
        )
        
        if file_path:
            try:
                image_data, metadata = self.dicom_loader.load_dicom(file_path)
                
                self.loaded_images[index] = image_data
                self.loaded_filenames[index] = file_path
                
                # 更新显示
                self.image_widgets[index].set_image(image_data, metadata['filename'])
                self.histogram_widgets[index].update_histogram(image_data)
                
                # 更新基本信息
                self.update_basic_info(index, image_data, metadata)
                
                # 记录日志
                self.log_message(f"成功加载图像{index+1}: {metadata['filename']}")
                
            except Exception as e:
                QMessageBox.critical(self, "错误", f"加载图像失败: {str(e)}")
                self.log_message(f"加载图像{index+1}失败: {str(e)}")
    
    def update_basic_info(self, index: int, image: np.ndarray, metadata: dict):
        """更新基本信息"""
        stats = self.dicom_loader.get_image_stats(image)
        
        info_text = f"""图像{index+1}基本信息:
文件名: {metadata['filename']}
尺寸: {metadata['rows']} x {metadata['columns']}
位深度: {metadata['bits_stored']}
最小值: {stats['min']:.0f}
最大值: {stats['max']:.0f}
平均值: {stats['mean']:.0f}
标准差: {stats['std']:.0f}"""
        
        self.info_widgets[index].setText(info_text)
    
    def analyze_grayscale(self):
        """灰度分析"""
        self.log_message("开始灰度分析...")
        
        for i, image in enumerate(self.loaded_images):
            if image is not None:
                # 这里可以添加更详细的灰度分析
                self.log_message(f"图像{i+1}灰度分析完成")
        
        self.log_message("灰度分析完成")
    
    def analyze_comparison(self):
        """对比分析"""
        self.log_message("开始对比分析...")
        
        if all(img is not None for img in self.loaded_images):
            self.comparison_widget.update_comparisons(
                self.loaded_images[0], 
                self.loaded_images[1], 
                self.loaded_images[2]
            )
            self.log_message("对比分析完成")
        else:
            self.log_message("请先加载所有三张图像")
    
    def advanced_analysis(self):
        """高级分析"""
        self.log_message("开始高级分析...")
        # 这里可以添加更多高级分析功能
        self.log_message("高级分析完成")
    
    def on_window_level_changed(self, window: int, level: int):
        """窗宽窗位改变事件"""
        self.log_message(f"窗宽窗位调整: 窗宽={window}, 窗位={level}")
    
    def log_message(self, message: str):
        """记录日志消息"""
        from datetime import datetime
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_entry = f"[{timestamp}] {message}\n"
        
        self.log_widget.append(log_entry)
        self.logger.info(message)
    
    def closeEvent(self, event):
        """窗口关闭事件"""
        self.log_message("应用程序关闭")
        event.accept()
```

### 工具类实现

#### 1. 日志工具 (logger.py)
```python
import logging
import os
from datetime import datetime

def setup_logger():
    """设置日志记录器"""
    # 创建日志目录
    log_dir = os.path.join(os.path.dirname(__file__), '..', '..', 'logs')
    os.makedirs(log_dir, exist_ok=True)
    
    # 创建日志文件名
    log_filename = f"dcm_analyze_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
    log_path = os.path.join(log_dir, log_filename)
    
    # 配置日志记录器
    logger = logging.getLogger('DcmAnalyze')
    logger.setLevel(logging.DEBUG)
    
    # 文件处理器
    file_handler = logging.FileHandler(log_path, encoding='utf-8')
    file_handler.setLevel(logging.DEBUG)
    
    # 控制台处理器
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    
    # 格式化器
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    file_handler.setFormatter(formatter)
    console_handler.setFormatter(formatter)
    
    # 添加处理器
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    
    return logger
```

#### 2. 字体工具 (font_helper.py)
```python
from PyQt5.QtWidgets import QApplication
from PyQt5.QtGui import QFont
import platform

class FontHelper:
    """字体管理工具"""
    
    def __init__(self):
        self.font_families = self.get_font_families()
    
    def get_font_families(self):
        """获取字体家族列表"""
        system = platform.system()
        
        if system == "Windows":
            return ["Microsoft YaHei", "SimHei", "Arial"]
        elif system == "Linux":
            return ["SimHei", "WenQuanYi Micro Hei", "Arial"]
        else:  # macOS
            return ["Arial Unicode MS", "Helvetica Neue", "Arial"]
    
    def apply_font(self, widget):
        """应用字体到组件"""
        font = QFont()
        
        for family in self.font_families:
            font.setFamily(family)
            if QFontInfo(font).family() == family:
                break
        
        font.setPointSize(10)
        widget.setFont(font)
        
        # 递归应用到子组件
        for child in widget.children():
            if hasattr(child, 'setFont'):
                self.apply_font(child)
```

### 应用程序入口点 (main.py)
```python
import sys
from PyQt5.QtWidgets import QApplication
from gui.main_window import MainWindow

def main():
    """应用程序入口点"""
    app = QApplication(sys.argv)
    
    # 设置应用程序信息
    app.setApplicationName("PyDcmAnalyzeGui")
    app.setApplicationVersion("0.1.0")
    
    # 创建主窗口
    window = MainWindow()
    window.show()
    
    # 运行应用程序
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()
```

## 实施顺序

### 阶段1：基础架构 (1-2天)
1. 创建项目目录结构
2. 配置pyproject.toml和依赖
3. 实现核心数据结构和工具类
4. 创建应用程序入口点

### 阶段2：DICOM处理 (2-3天)
1. 实现DicomLoader类
2. 添加16位图像验证
3. 实现元数据提取
4. 添加图像统计功能

### 阶段3：GUI组件 (3-4天)
1. 实现DicomImageWidget
2. 实现HistogramWidget
3. 实现ComparisonWidget
4. 创建MainWindow布局

### 阶段4：功能集成 (2-3天)
1. 集成所有组件到主窗口
2. 实现信号连接和事件处理
3. 添加错误处理和日志记录
4. 实现字体管理

### 阶段5：测试和优化 (2-3天)
1. 单元测试核心组件
2. 集成测试GUI功能
3. 性能优化大图像处理
4. 用户体验优化

## 验证计划

### 单元测试
- 测试DicomLoader的16位图像加载
- 测试LUT生成的正确性
- 测试直方图计算准确性
- 测试图像统计功能

### 集成测试
- 测试完整的图像加载和显示流程
- 测试窗宽窗位调整功能
- 测试对比分析功能
- 测试日志记录功能

### 性能测试
- 测试大尺寸图像(2432x3072)加载时间
- 测试窗宽窗位调整的响应速度
- 测试直方图计算性能
- 测试内存使用情况

### 业务逻辑验证
- 验证16位图像数据完整性
- 验证分析结果准确性
- 验证用户界面响应性
- 验证跨平台兼容性

## 关键技术要点

### 1. 16位图像处理
- 使用numpy.uint16确保16位精度
- 避免数据类型转换导致的精度损失
- 实现高效的LUT查找表算法

### 2. 性能优化
- 使用numpy向量化操作
- 实现图像数据的缓存机制
- 采用采样策略处理大图像统计

### 3. 内存管理
- 及时释放大图像内存
- 使用生成器处理流式数据
- 实现图像数据的懒加载

### 4. 用户体验
- 实现响应式界面设计
- 添加进度指示器
- 提供错误恢复机制

## 风险评估和缓解

### 技术风险
- **大图像处理性能**: 实现分块处理和缓存机制
- **内存溢出**: 添加内存监控和垃圾回收
- **16位精度损失**: 严格的数据类型检查

### 依赖风险
- **库版本兼容性**: 固定关键依赖版本
- **跨平台问题**: 使用条件编译和平台检测

### 用户风险
- **操作复杂性**: 提供清晰的界面指引
- **数据丢失**: 添加自动保存和恢复功能

---

**技术规范完成时间**: 2025-08-19  
**规范目标**: 为16位DICOM图像分析GUI软件提供完整的实现指导  
**技术栈**: Python + PyQt5 + pydicom + numpy + matplotlib  
**预期开发周期**: 10-15天  
**项目状态**: 准备开始开发阶段