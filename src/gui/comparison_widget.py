from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QComboBox,
                            QFrame, QSizePolicy, QGridLayout)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
import matplotlib.pyplot as plt
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
import matplotlib.gridspec as gridspec
import numpy as np
from typing import List, Optional, Tuple, Dict, Any
import logging

from ..core.image_processor import ImageProcessor


class ComparisonWidget(QWidget):
    """对比分析组件 - 2x2网格显示4种对比方式"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.logger = logging.getLogger(__name__)
        
        # 数据
        self.images = [None, None, None]  # 三张图像
        self.image_names = ["图像1", "图像2", "图像3"]
        
        # 图像处理器
        self.image_processor = ImageProcessor()
        
        # 颜色设置
        self.colors = ['#e74c3c', '#3498db', '#2ecc71']  # 红、蓝、绿
        
        # 采样参数（用于散点图）
        self.scatter_sample_size = 10000
        
        # 初始化UI
        self.init_ui()
        
        # 设置样式
        self.setStyleSheet("""
            ComparisonWidget {
                background-color: #ffffff;
                border: 1px solid #dee2e6;
                border-radius: 5px;
                padding: 5px;
            }
            QLabel {
                color: #495057;
                font-weight: bold;
            }
            QComboBox {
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
        title_label = QLabel("对比分析")
        title_font = QFont()
        title_font.setBold(True)
        title_font.setPointSize(12)
        title_label.setFont(title_font)
        title_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(title_label)
        
        # 图像选择控制
        control_panel = QFrame()
        control_layout = QHBoxLayout(control_panel)
        control_layout.setSpacing(10)
        
        # 基准图像选择
        control_layout.addWidget(QLabel("基准图像:"))
        self.reference_combo = QComboBox()
        self.reference_combo.addItems(["图像1", "图像2", "图像3"])
        self.reference_combo.currentIndexChanged.connect(self.on_reference_changed)
        control_layout.addWidget(self.reference_combo)
        
        control_layout.addWidget(QLabel("对比图像1:"))
        self.compare1_combo = QComboBox()
        self.compare1_combo.addItems(["图像1", "图像2", "图像3"])
        self.compare1_combo.setCurrentIndex(1)
        control_layout.addWidget(self.compare1_combo)
        
        control_layout.addWidget(QLabel("对比图像2:"))
        self.compare2_combo = QComboBox()
        self.compare2_combo.addItems(["图像1", "图像2", "图像3"])
        self.compare2_combo.setCurrentIndex(2)
        control_layout.addWidget(self.compare2_combo)
        
        layout.addWidget(control_panel)
        
        # 创建2x2网格的图表容器
        self.plot_container = QWidget()
        self.plot_layout = QGridLayout(self.plot_container)
        self.plot_layout.setSpacing(10)
        
        # 创建4个子图
        self.canvases = []
        plot_titles = ["直方图对比", "差值图像", "像素散点图", "CDF对比"]
        
        for i in range(4):
            row = i // 2
            col = i % 2
            
            # 创建子容器
            sub_container = QWidget()
            sub_layout = QVBoxLayout(sub_container)
            
            # 子图标题
            title = QLabel(plot_titles[i])
            title.setAlignment(Qt.AlignCenter)
            title.setStyleSheet("font-size: 10px; padding: 2px;")
            sub_layout.addWidget(title)
            
            # 创建画布
            figure = Figure(figsize=(4, 3), dpi=80)
            canvas = FigureCanvas(figure)
            canvas.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
            sub_layout.addWidget(canvas, 1)
            
            # 添加到网格
            self.plot_layout.addWidget(sub_container, row, col)
            self.canvases.append((figure, canvas, title))
        
        layout.addWidget(self.plot_container, 1)  # 伸缩因子为1
    
    def update_comparisons(self, image1: np.ndarray, image2: np.ndarray, image3: np.ndarray):
        """更新对比分析"""
        try:
            self.images[0] = image1
            self.images[1] = image2
            self.images[2] = image3
            
            # 更新所有对比图
            self.plot_histogram_comparison()
            self.plot_difference_image()
            self.plot_scatter_plot()
            self.plot_cdf_comparison()
            
            self.logger.info("对比分析更新成功")
            
        except Exception as e:
            self.logger.error(f"更新对比分析失败: {str(e)}")
    
    def plot_histogram_comparison(self):
        """绘制直方图对比"""
        figure, canvas, title = self.canvases[0]
        figure.clear()
        ax = figure.add_subplot(111)
        
        # 获取当前选择的图像索引
        ref_idx = self.reference_combo.currentIndex()
        comp1_idx = self.compare1_combo.currentIndex()
        comp2_idx = self.compare2_combo.currentIndex()
        
        # 绘制每个图像的直方图
        for idx, name in [(ref_idx, "基准"), (comp1_idx, "对比1"), (comp2_idx, "对比2")]:
            if self.images[idx] is not None:
                # 使用较少的柱子以获得更清晰的对比
                hist, bins = np.histogram(self.images[idx].flatten(), 
                                        bins=128, range=(0, 65535))
                bin_centers = (bins[:-1] + bins[1:]) / 2
                
                ax.plot(bin_centers, hist, color=self.colors[idx], 
                       label=f"{name} ({self.image_names[idx]})", 
                       alpha=0.7, linewidth=1.5)
        
        ax.set_xlabel('像素值', fontsize=9)
        ax.set_ylabel('频次', fontsize=9)
        ax.set_title('灰度直方图对比', fontsize=10, fontweight='bold')
        ax.legend(fontsize=8)
        ax.grid(True, alpha=0.3)
        
        # 设置合适的范围
        all_data = []
        for idx in [ref_idx, comp1_idx, comp2_idx]:
            if self.images[idx] is not None:
                all_data.extend(self.images[idx].flatten())
        
        if all_data:
            p5, p95 = np.percentile(all_data, [5, 95])
            ax.set_xlim(p5, p95)
        
        figure.tight_layout()
        canvas.draw()
    
    def plot_difference_image(self):
        """绘制差值图像"""
        figure, canvas, title = self.canvases[1]
        figure.clear()
        ax = figure.add_subplot(111)
        
        ref_idx = self.reference_combo.currentIndex()
        comp1_idx = self.compare1_combo.currentIndex()
        
        if (self.images[ref_idx] is not None and 
            self.images[comp1_idx] is not None):
            
            # 计算差值
            diff = self.images[ref_idx].astype(np.float32) - self.images[comp1_idx].astype(np.float32)
            
            # 显示差值图像
            im = ax.imshow(diff, cmap='RdBu_r', aspect='auto')
            
            # 设置标题
            title.setText(f"差值图像 ({self.image_names[ref_idx]} - {self.image_names[comp1_idx]})")
            
            # 添加颜色条
            figure.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
            
            # 计算并显示统计信息
            mean_diff = np.mean(diff)
            std_diff = np.std(diff)
            ax.text(0.02, 0.98, f"均值: {mean_diff:.2f}\n标准差: {std_diff:.2f}",
                   transform=ax.transAxes, verticalalignment='top',
                   bbox=dict(boxstyle='round', facecolor='white', alpha=0.8),
                   fontsize=8)
        else:
            ax.text(0.5, 0.5, '需要两张图像', transform=ax.transAxes,
                   ha='center', va='center', fontsize=12)
            ax.set_title('差值图像', fontsize=10, fontweight='bold')
        
        ax.set_xlabel('X坐标', fontsize=9)
        ax.set_ylabel('Y坐标', fontsize=9)
        
        figure.tight_layout()
        canvas.draw()
    
    def plot_scatter_plot(self):
        """绘制像素散点图"""
        figure, canvas, title = self.canvases[2]
        figure.clear()
        ax = figure.add_subplot(111)
        
        ref_idx = self.reference_combo.currentIndex()
        comp1_idx = self.compare1_combo.currentIndex()
        
        if (self.images[ref_idx] is not None and 
            self.images[comp1_idx] is not None):
            
            # 获取图像数据
            ref_flat = self.images[ref_idx].flatten()
            comp_flat = self.images[comp1_idx].flatten()
            
            # 采样以提高性能
            if len(ref_flat) > self.scatter_sample_size:
                indices = np.random.choice(len(ref_flat), self.scatter_sample_size, 
                                         replace=False)
                ref_sample = ref_flat[indices]
                comp_sample = comp_flat[indices]
            else:
                ref_sample = ref_flat
                comp_sample = comp_flat
            
            # 绘制散点图
            ax.scatter(ref_sample, comp_sample, alpha=0.3, s=1, 
                      color=self.colors[0])
            
            # 添加对角线
            min_val = min(np.min(ref_sample), np.min(comp_sample))
            max_val = max(np.max(ref_sample), np.max(comp_sample))
            ax.plot([min_val, max_val], [min_val, max_val], 'r--', alpha=0.5)
            
            # 计算相关系数
            correlation = np.corrcoef(ref_sample, comp_sample)[0, 1]
            
            # 设置标题和标签
            title.setText(f"散点图 (r={correlation:.3f})")
            ax.set_xlabel(f'{self.image_names[ref_idx]} 像素值', fontsize=9)
            ax.set_ylabel(f'{self.image_names[comp1_idx]} 像素值', fontsize=9)
            
            # 添加统计信息
            ax.text(0.02, 0.98, f"相关系数: {correlation:.3f}",
                   transform=ax.transAxes, verticalalignment='top',
                   bbox=dict(boxstyle='round', facecolor='white', alpha=0.8),
                   fontsize=8)
        else:
            ax.text(0.5, 0.5, '需要两张图像', transform=ax.transAxes,
                   ha='center', va='center', fontsize=12)
            ax.set_title('像素散点图', fontsize=10, fontweight='bold')
        
        ax.grid(True, alpha=0.3)
        
        figure.tight_layout()
        canvas.draw()
    
    def plot_cdf_comparison(self):
        """绘制累积分布函数(CDF)对比"""
        figure, canvas, title = self.canvases[3]
        figure.clear()
        ax = figure.add_subplot(111)
        
        # 获取当前选择的图像索引
        ref_idx = self.reference_combo.currentIndex()
        comp1_idx = self.compare1_combo.currentIndex()
        comp2_idx = self.compare2_combo.currentIndex()
        
        # 绘制每个图像的CDF
        for idx, name in [(ref_idx, "基准"), (comp1_idx, "对比1"), (comp2_idx, "对比2")]:
            if self.images[idx] is not None:
                # 计算CDF
                sorted_data = np.sort(self.images[idx].flatten())
                cdf = np.arange(1, len(sorted_data) + 1) / len(sorted_data)
                
                ax.plot(sorted_data, cdf, color=self.colors[idx], 
                       label=f"{name} ({self.image_names[idx]})", 
                       alpha=0.7, linewidth=1.5)
        
        ax.set_xlabel('像素值', fontsize=9)
        ax.set_ylabel('累积概率', fontsize=9)
        ax.set_title('累积分布函数(CDF)对比', fontsize=10, fontweight='bold')
        ax.legend(fontsize=8)
        ax.grid(True, alpha=0.3)
        ax.set_ylim(0, 1)
        
        # 设置合适的x轴范围
        all_data = []
        for idx in [ref_idx, comp1_idx, comp2_idx]:
            if self.images[idx] is not None:
                all_data.extend(self.images[idx].flatten())
        
        if all_data:
            p5, p95 = np.percentile(all_data, [5, 95])
            ax.set_xlim(p5, p95)
        
        figure.tight_layout()
        canvas.draw()
    
    def on_reference_changed(self, index):
        """基准图像改变事件"""
        if any(img is not None for img in self.images):
            self.update_all_plots()
    
    def update_all_plots(self):
        """更新所有图表"""
        self.plot_histogram_comparison()
        self.plot_difference_image()
        self.plot_scatter_plot()
        self.plot_cdf_comparison()
    
    def get_comparison_statistics(self) -> Dict[str, Any]:
        """获取对比统计信息"""
        stats = {}
        
        ref_idx = self.reference_combo.currentIndex()
        comp1_idx = self.compare1_combo.currentIndex()
        
        if (self.images[ref_idx] is not None and 
            self.images[comp1_idx] is not None):
            
            ref_img = self.images[ref_idx]
            comp_img = self.images[comp1_idx]
            
            # 计算各种统计量
            stats['mean_difference'] = np.mean(ref_img.astype(float) - comp_img.astype(float))
            stats['std_difference'] = np.std(ref_img.astype(float) - comp_img.astype(float))
            stats['correlation'] = np.corrcoef(ref_img.flatten(), comp_img.flatten())[0, 1]
            
            # 计算SSIM（结构相似性）
            try:
                from skimage.metrics import structural_similarity as ssim
                stats['ssim'] = ssim(ref_img, comp_img, data_range=65535)
            except ImportError:
                stats['ssim'] = None
            
            # 计算MSE（均方误差）
            stats['mse'] = np.mean((ref_img.astype(float) - comp_img.astype(float)) ** 2)
            
            # 计算PSNR（峰值信噪比）
            if stats['mse'] > 0:
                stats['psnr'] = 20 * np.log10(65535 / np.sqrt(stats['mse']))
            else:
                stats['psnr'] = float('inf')
        
        return stats
    
    def save_comparison_report(self, file_path: str):
        """保存对比报告"""
        try:
            # 创建新图形
            fig = plt.figure(figsize=(12, 10))
            gs = gridspec.GridSpec(3, 2, figure=fig, hspace=0.3, wspace=0.3)
            
            # 重新绘制所有图表（更大尺寸）
            ref_idx = self.reference_combo.currentIndex()
            comp1_idx = self.compare1_combo.currentIndex()
            
            if all(self.images[i] is not None for i in [ref_idx, comp1_idx]):
                # 直方图对比
                ax1 = fig.add_subplot(gs[0, :])
                for idx, name, color in [(ref_idx, "基准", self.colors[0]), 
                                        (comp1_idx, "对比", self.colors[1])]:
                    hist, bins = np.histogram(self.images[idx].flatten(), 
                                            bins=256, range=(0, 65535))
                    bin_centers = (bins[:-1] + bins[1:]) / 2
                    ax1.plot(bin_centers, hist, color=color, label=name, alpha=0.7)
                ax1.set_xlabel('像素值')
                ax1.set_ylabel('频次')
                ax1.set_title('灰度直方图对比')
                ax1.legend()
                ax1.grid(True, alpha=0.3)
                
                # 差值图像
                ax2 = fig.add_subplot(gs[1, 0])
                diff = self.images[ref_idx].astype(float) - self.images[comp1_idx].astype(float)
                im = ax2.imshow(diff, cmap='RdBu_r')
                ax2.set_title('差值图像')
                fig.colorbar(im, ax=ax2)
                
                # 散点图
                ax3 = fig.add_subplot(gs[1, 1])
                ref_flat = self.images[ref_idx].flatten()
                comp_flat = self.images[comp1_idx].flatten()
                if len(ref_flat) > self.scatter_sample_size:
                    indices = np.random.choice(len(ref_flat), self.scatter_sample_size, replace=False)
                    ax3.scatter(ref_flat[indices], comp_flat[indices], alpha=0.3, s=1)
                else:
                    ax3.scatter(ref_flat, comp_flat, alpha=0.3, s=1)
                ax3.plot([np.min(ref_flat), np.max(ref_flat)], 
                        [np.min(ref_flat), np.max(ref_flat)], 'r--')
                ax3.set_xlabel('基准图像像素值')
                ax3.set_ylabel('对比图像像素值')
                ax3.set_title('像素散点图')
                ax3.grid(True, alpha=0.3)
                
                # CDF对比
                ax4 = fig.add_subplot(gs[2, :])
                for idx, name, color in [(ref_idx, "基准", self.colors[0]), 
                                        (comp1_idx, "对比", self.colors[1])]:
                    sorted_data = np.sort(self.images[idx].flatten())
                    cdf = np.arange(1, len(sorted_data) + 1) / len(sorted_data)
                    ax4.plot(sorted_data, cdf, color=color, label=name, alpha=0.7)
                ax4.set_xlabel('像素值')
                ax4.set_ylabel('累积概率')
                ax4.set_title('累积分布函数(CDF)对比')
                ax4.legend()
                ax4.grid(True, alpha=0.3)
                ax4.set_ylim(0, 1)
                
                # 添加统计信息
                stats = self.get_comparison_statistics()
                stats_text = (f"统计信息：\n"
                            f"平均差值: {stats.get('mean_difference', 0):.2f}\n"
                            f"标准差: {stats.get('std_difference', 0):.2f}\n"
                            f"相关系数: {stats.get('correlation', 0):.3f}\n"
                            f"MSE: {stats.get('mse', 0):.2f}\n"
                            f"PSNR: {stats.get('psnr', 0):.2f} dB")
                if stats.get('ssim') is not None:
                    stats_text += f"\nSSIM: {stats['ssim']:.3f}"
                
                fig.text(0.02, 0.02, stats_text, transform=fig.transFigure,
                        fontsize=10, verticalalignment='bottom',
                        bbox=dict(boxstyle='round', facecolor='white', alpha=0.8))
            
            # 保存图像
            fig.savefig(file_path, dpi=300, bbox_inches='tight')
            plt.close(fig)
            
            self.logger.info(f"对比报告已保存到: {file_path}")
            
        except Exception as e:
            self.logger.error(f"保存对比报告失败: {str(e)}")
    
    def set_scatter_sample_size(self, size: int):
        """设置散点图采样大小"""
        self.scatter_sample_size = size
        if any(img is not None for img in self.images):
            self.plot_scatter_plot()
    
    def set_colors(self, colors: List[str]):
        """设置颜色方案"""
        if len(colors) >= 3:
            self.colors = colors[:3]
            if any(img is not None for img in self.images):
                self.update_all_plots()