from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
                            QCheckBox, QComboBox, QSpinBox, QFrame, QSizePolicy)
from PySide6.QtCore import Signal, Qt
from PySide6.QtGui import QFont, QColor
import matplotlib.pyplot as plt
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
from matplotlib.patches import Rectangle
import numpy as np
from typing import Optional, Dict, Any, Tuple
import logging

from ..core.image_processor import ImageProcessor


class HistogramWidget(QWidget):
    """直方图显示组件"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.logger = logging.getLogger(__name__)
        
        # 数据
        self.image_data = None
        self.histogram_data = None
        self.cached_histogram = {}  # 缓存不同参数的直方图
        
        # 显示参数
        self.log_scale = False
        self.show_percentiles = True
        self.percentile_low = 3.0
        self.percentile_high = 97.0
        self.bins = 256
        
        # 颜色设置
        self.hist_color = '#3498db'  # 蓝色
        self.percentile_color_low = '#e74c3c'  # 红色
        self.percentile_color_high = '#2ecc71'  # 绿色
        
        # 图像处理器
        self.image_processor = ImageProcessor()
        
        # 初始化UI
        self.init_ui()
        
        # 设置样式
        self.setStyleSheet("""
            HistogramWidget {
                background-color: #ffffff;
                border: 1px solid #dee2e6;
                border-radius: 5px;
                padding: 5px;
            }
            QLabel {
                color: #495057;
            }
            QPushButton {
                background-color: #6c757d;
                color: white;
                border: none;
                border-radius: 3px;
                padding: 5px 10px;
                font-weight: bold;
                min-width: 80px;
            }
            QPushButton:hover {
                background-color: #5a6268;
            }
            QPushButton:pressed {
                background-color: #495057;
            }
            QPushButton:checked {
                background-color: #007bff;
            }
            QCheckBox {
                color: #495057;
                font-weight: bold;
            }
            QComboBox, QSpinBox {
                border: 1px solid #ced4da;
                border-radius: 3px;
                padding: 3px;
                background-color: white;
            }
        """)
    
    def init_ui(self):
        """初始化用户界面"""
        layout = QVBoxLayout(self)
        layout.setSpacing(5)
        layout.setContentsMargins(5, 5, 5, 5)
        
        # 标题
        title_label = QLabel("直方图分析")
        title_font = QFont()
        title_font.setBold(True)
        title_font.setPointSize(12)
        title_label.setFont(title_font)
        title_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(title_label)
        
        # matplotlib图表
        self.figure = Figure(figsize=(6, 4), dpi=100)
        self.canvas = FigureCanvas(self.figure)
        self.canvas.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        layout.addWidget(self.canvas, 1)  # 伸缩因子为1
        
        # 控制面板
        control_panel = QFrame()
        control_layout = QHBoxLayout(control_panel)
        control_layout.setSpacing(10)
        
        # 对数刻度复选框
        self.log_checkbox = QCheckBox("对数刻度")
        self.log_checkbox.stateChanged.connect(self.on_log_scale_changed)
        control_layout.addWidget(self.log_checkbox)
        
        # 显示百分位复选框
        self.percentile_checkbox = QCheckBox("显示百分位")
        self.percentile_checkbox.setChecked(True)
        self.percentile_checkbox.stateChanged.connect(self.on_percentile_changed)
        control_layout.addWidget(self.percentile_checkbox)
        
        control_layout.addStretch()  # 弹性空间
        
        # 百分位设置
        percentile_layout = QHBoxLayout()
        percentile_layout.addWidget(QLabel("百分位范围:"))
        
        self.low_percentile_spin = QSpinBox()
        self.low_percentile_spin.setRange(0, 95)
        self.low_percentile_spin.setValue(int(self.percentile_low))
        self.low_percentile_spin.setSuffix("%")
        self.low_percentile_spin.valueChanged.connect(self.on_percentile_range_changed)
        percentile_layout.addWidget(self.low_percentile_spin)
        
        percentile_layout.addWidget(QLabel("-"))
        
        self.high_percentile_spin = QSpinBox()
        self.high_percentile_spin.setRange(5, 100)
        self.high_percentile_spin.setValue(int(self.percentile_high))
        self.high_percentile_spin.setSuffix("%")
        self.high_percentile_spin.valueChanged.connect(self.on_percentile_range_changed)
        percentile_layout.addWidget(self.high_percentile_spin)
        
        control_layout.addLayout(percentile_layout)
        
        # 柱子数量
        bin_layout = QHBoxLayout()
        bin_layout.addWidget(QLabel("柱子数:"))
        
        self.bin_combo = QComboBox()
        self.bin_combo.addItems(['64', '128', '256', '512', '1024'])
        self.bin_combo.setCurrentText(str(self.bins))
        self.bin_combo.currentTextChanged.connect(self.on_bin_count_changed)
        bin_layout.addWidget(self.bin_combo)
        
        control_layout.addLayout(bin_layout)
        
        # 操作按钮
        self.apply_btn = QPushButton("应用")
        self.apply_btn.clicked.connect(self.apply_percentile_filter)
        control_layout.addWidget(self.apply_btn)
        
        self.reset_btn = QPushButton("重置")
        self.reset_btn.clicked.connect(self.reset_histogram)
        control_layout.addWidget(self.reset_btn)
        
        layout.addWidget(control_panel)
        
        # 初始化图表
        self.init_plot()
    
    def init_plot(self):
        """初始化图表"""
        self.figure.clear()
        self.ax = self.figure.add_subplot(111)
        self.ax.set_xlabel('像素值', fontsize=10)
        self.ax.set_ylabel('频次', fontsize=10)
        self.ax.set_title('灰度直方图', fontsize=12, fontweight='bold')
        self.ax.grid(True, alpha=0.3)
        
        # 设置初始范围
        self.ax.set_xlim(0, 65535)
        
        self.figure.tight_layout()
        self.canvas.draw()
    
    def update_histogram(self, image: np.ndarray):
        """更新直方图"""
        try:
            self.image_data = image
            
            # 检查缓存
            cache_key = (self.bins, self.percentile_low, self.percentile_high)
            if cache_key in self.cached_histogram:
                self.histogram_data = self.cached_histogram[cache_key]
            else:
                # 计算直方图
                self.histogram_data = self.image_processor.calculate_percentile_histogram(
                    image, self.percentile_low, self.percentile_high, self.bins
                )
                # 缓存结果
                self.cached_histogram[cache_key] = self.histogram_data
            
            # 绘制直方图
            self.plot_histogram()
            
            self.logger.info("直方图更新成功")
            
        except Exception as e:
            self.logger.error(f"更新直方图失败: {str(e)}")
    
    def plot_histogram(self):
        """绘制直方图"""
        if self.histogram_data is None:
            return
        
        try:
            # 清除当前图表
            self.ax.clear()
            
            # 获取数据
            hist = self.histogram_data['histogram']
            bin_edges = self.histogram_data['bin_edges']
            
            # 计算柱子中心
            bin_centers = (bin_edges[:-1] + bin_edges[1:]) / 2
            
            # 绘制直方图
            if self.log_scale:
                # 避免log(0)
                hist_log = np.where(hist > 0, hist, 1)
                self.ax.semilogy(bin_centers, hist_log, 
                               color=self.hist_color, linewidth=1.5)
                self.ax.set_ylabel('频次 (对数)', fontsize=10)
            else:
                self.ax.bar(bin_centers, hist, width=bin_edges[1]-bin_edges[0],
                           color=self.hist_color, alpha=0.7, edgecolor='none')
                self.ax.set_ylabel('频次', fontsize=10)
            
            # 设置标题和标签
            self.ax.set_xlabel('像素值', fontsize=10)
            self.ax.set_title('灰度直方图', fontsize=12, fontweight='bold')
            self.ax.grid(True, alpha=0.3)
            
            # 设置x轴范围
            if self.show_percentiles and 'percentile_low' in self.histogram_data:
                # 在百分位范围内显示
                p_low = self.histogram_data['percentile_low']
                p_high = self.histogram_data['percentile_high']
                margin = (p_high - p_low) * 0.05
                self.ax.set_xlim(p_low - margin, p_high + margin)
            else:
                self.ax.set_xlim(0, 65535)
            
            # 显示百分位线
            if self.show_percentiles and 'percentile_low' in self.histogram_data:
                p_low = self.histogram_data['percentile_low']
                p_high = self.histogram_data['percentile_high']
                
                # 绘制百分位线
                self.ax.axvline(x=p_low, color=self.percentile_color_low, 
                               linestyle='--', linewidth=2, 
                               label=f'{self.percentile_low:.0f}%')
                self.ax.axvline(x=p_high, color=self.percentile_color_high, 
                               linestyle='--', linewidth=2,
                               label=f'{self.percentile_high:.0f}%')
                
                # 添加百分位区域
                self.ax.axvspan(p_low, p_high, alpha=0.1, color='gray')
                
                # 添加图例
                self.ax.legend(loc='upper right', fontsize=8)
                
                # 在图表上添加统计信息
                stats_text = (f"范围: [{p_low:.0f}, {p_high:.0f}]\n"
                            f"像素数: {self.histogram_data['filtered_count']:,} "
                            f"({self.histogram_data['filtered_count']/self.histogram_data['total_count']*100:.1f}%)")
                
                self.ax.text(0.02, 0.98, stats_text, transform=self.ax.transAxes,
                           verticalalignment='top', bbox=dict(boxstyle='round', 
                           facecolor='white', alpha=0.8), fontsize=8)
            
            self.figure.tight_layout()
            self.canvas.draw()
            
        except Exception as e:
            self.logger.error(f"绘制直方图失败: {str(e)}")
    
    def apply_percentile_filter(self):
        """应用百分位过滤器"""
        if self.image_data is None:
            return
        
        # 更新参数
        self.percentile_low = self.low_percentile_spin.value()
        self.percentile_high = self.high_percentile_spin.value()
        
        # 清除缓存
        self.cached_histogram.clear()
        
        # 重新计算和绘制
        self.update_histogram(self.image_data)
        
        self.logger.info(f"应用百分位过滤: {self.percentile_low}%-{self.percentile_high}%")
    
    def on_log_scale_changed(self, state):
        """对数刻度改变事件"""
        self.log_scale = state == Qt.Checked
        self.plot_histogram()
    
    def on_percentile_changed(self, state):
        """百分位显示改变事件"""
        self.show_percentiles = state == Qt.Checked
        self.plot_histogram()
    
    def on_percentile_range_changed(self):
        """百分位范围改变事件"""
        # 确保低百分位小于高百分位
        low = self.low_percentile_spin.value()
        high = self.high_percentile_spin.value()
        
        if low >= high:
            if self.sender() == self.low_percentile_spin:
                self.high_percentile_spin.setValue(low + 1)
            else:
                self.low_percentile_spin.setValue(high - 1)
    
    def on_bin_count_changed(self, text):
        """柱子数量改变事件"""
        self.bins = int(text)
        self.cached_histogram.clear()
        if self.image_data is not None:
            self.update_histogram(self.image_data)
    
    def reset_histogram(self):
        """重置直方图"""
        # 重置参数
        self.log_scale = False
        self.show_percentiles = True
        self.percentile_low = 3.0
        self.percentile_high = 97.0
        self.bins = 256
        
        # 更新UI
        self.log_checkbox.setChecked(False)
        self.percentile_checkbox.setChecked(True)
        self.low_percentile_spin.setValue(3)
        self.high_percentile_spin.setValue(97)
        self.bin_combo.setCurrentText("256")
        
        # 清除缓存
        self.cached_histogram.clear()
        
        # 重新绘制
        if self.image_data is not None:
            self.update_histogram(self.image_data)
    
    def get_histogram_data(self) -> Optional[Dict[str, Any]]:
        """获取当前直方图数据"""
        return self.histogram_data
    
    def get_histogram_image(self) -> Optional[np.ndarray]:
        """获取直方图图像"""
        """将直方图转换为numpy数组"""
        try:
            # 将matplotlib图形转换为numpy数组
            buf = np.frombuffer(self.canvas.tostring_rgb(), dtype=np.uint8)
            buf = buf.reshape(self.canvas.get_width_height()[::-1] + (3,))
            return buf
        except Exception as e:
            self.logger.error(f"获取直方图图像失败: {str(e)}")
            return None
    
    def save_histogram(self, file_path: str):
        """保存直方图到文件"""
        try:
            self.figure.savefig(file_path, dpi=300, bbox_inches='tight')
            self.logger.info(f"直方图已保存到: {file_path}")
        except Exception as e:
            self.logger.error(f"保存直方图失败: {str(e)}")
    
    def set_histogram_style(self, color: str = None, alpha: float = None):
        """设置直方图样式"""
        if color:
            self.hist_color = color
        if alpha is not None:
            self.hist_alpha = alpha
        
        if self.image_data is not None:
            self.plot_histogram()
    
    def show_cumulative_histogram(self, show: bool = False):
        """显示或隐藏累积直方图"""
        if show and self.histogram_data is not None:
            # 在同一图上绘制累积直方图
            ax2 = self.ax.twinx()
            cdf = self.histogram_data['cdf']
            bin_centers = (self.histogram_data['bin_edges'][:-1] + 
                          self.histogram_data['bin_edges'][1:]) / 2
            ax2.plot(bin_centers, cdf, 'r-', linewidth=2, label='CDF')
            ax2.set_ylabel('累积概率', color='r')
            ax2.tick_params(axis='y', labelcolor='r')
            ax2.set_ylim(0, 1)
            
            self.canvas.draw()
        else:
            self.plot_histogram()