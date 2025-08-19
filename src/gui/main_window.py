import sys
from PySide6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                            QGridLayout, QPushButton, QTextEdit, QLabel,
                            QFileDialog, QMessageBox, QApplication, QScrollArea,
                            QFrame, QSplitter, QSizePolicy)
from PySide6.QtCore import Qt, Signal, QSize
from PySide6.QtGui import QFont, QPixmap, QPainter, QPen, QColor
import numpy as np
from datetime import datetime

from .image_widget import DicomImageWidget
from .histogram_widget import HistogramWidget
from .comparison_widget import ComparisonWidget
from ..core.dicom_loader import DicomLoader
from ..core.image_processor import ImageProcessor
from ..utils.logger import setup_logger, OperationLogger
from ..utils.font_helper import FontHelper


class MainWindow(QMainWindow):
    """主窗口 - 7行4列网格布局"""
    
    # 自定义信号
    image_loaded = Signal(int, object, object)  # 图像索引, 图像数据, 元数据
    window_level_changed = Signal(int, int, int)  # 图像索引, 窗宽, 窗位
    
    def __init__(self):
        super().__init__()
        
        # 初始化组件
        self.dicom_loader = DicomLoader()
        self.image_processor = ImageProcessor()
        self.font_helper = FontHelper()
        self.operation_logger = OperationLogger()
        
        # 数据存储
        self.loaded_images = [None, None, None]
        self.loaded_filenames = ["", "", ""]
        self.loaded_metadata = [None, None, None]
        
        # 设置日志
        self.logger = setup_logger()
        
        # 初始化UI
        self.init_ui()
        self.setup_connections()
        
        # 记录启动
        self.operation_logger.log_operation("应用程序启动", "PyDcmAnalyzeGui已启动")
    
    def init_ui(self):
        """初始化用户界面"""
        self.setWindowTitle("16位DICOM图像分析器 v0.1.0")
        self.setGeometry(100, 100, 1600, 1000)
        
        # 设置应用字体
        self.font_helper.apply_font(self, font_size=10)
        
        # 创建中央组件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # 创建主布局
        main_layout = QVBoxLayout(central_widget)
        main_layout.setSpacing(10)
        main_layout.setContentsMargins(10, 10, 10, 10)
        
        # 创建标题
        title_label = QLabel("16位DICOM图像分析系统")
        title_font = self.font_helper.create_title_font(1.5)
        title_label.setFont(title_font)
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setStyleSheet("QLabel { color: #2c3e50; margin: 10px; }")
        main_layout.addWidget(title_label)
        
        # 创建主网格布局容器
        grid_container = QWidget()
        self.grid_layout = QGridLayout(grid_container)
        self.grid_layout.setSpacing(10)
        
        # 设置行和列的拉伸因子
        for i in range(7):
            self.grid_layout.setRowStretch(i, 1)
        for i in range(4):
            self.grid_layout.setColumnStretch(i, 1)
        
        # 第4列（日志列）设置固定宽度
        self.grid_layout.setColumnStretch(3, 0)
        
        main_layout.addWidget(grid_container)
        
        # 创建各个行的组件
        self.create_button_row()
        self.create_image_row()
        self.create_histogram_row()
        self.create_comparison_row()
        self.create_info_row()
        self.create_reserved_row()
        self.create_status_row()
    
    def create_button_row(self):
        """创建按钮行（第0行）"""
        button_widget = QWidget()
        button_layout = QHBoxLayout(button_widget)
        button_layout.setSpacing(10)
        
        # 加载图像按钮组
        self.load_buttons = []
        for i in range(3):
            btn = QPushButton(f"加载图像{i+1}")
            btn.setMinimumWidth(120)
            btn.clicked.connect(lambda checked, idx=i: self.load_image(idx))
            button_layout.addWidget(btn)
            self.load_buttons.append(btn)
        
        button_layout.addSpacing(20)  # 间距
        
        # 分析按钮组
        self.grayscale_btn = QPushButton("灰度分析")
        self.grayscale_btn.setMinimumWidth(120)
        self.grayscale_btn.clicked.connect(self.analyze_grayscale)
        button_layout.addWidget(self.grayscale_btn)
        
        self.comparison_btn = QPushButton("对比分析")
        self.comparison_btn.setMinimumWidth(120)
        self.comparison_btn.clicked.connect(self.analyze_comparison)
        button_layout.addWidget(self.comparison_btn)
        
        self.advanced_btn = QPushButton("高级分析")
        self.advanced_btn.setMinimumWidth(120)
        self.advanced_btn.clicked.connect(self.advanced_analysis)
        button_layout.addWidget(self.advanced_btn)
        
        button_layout.addStretch()  # 弹性空间
        
        # 添加到网格布局
        self.grid_layout.addWidget(button_widget, 0, 0, 1, 4)
    
    def create_image_row(self):
        """创建图像显示行（第1行）"""
        self.image_widgets = []
        
        # 创建三个图像显示组件
        for i in range(3):
            widget = DicomImageWidget()
            widget.setObjectName(f"image_widget_{i}")
            self.image_widgets.append(widget)
            self.grid_layout.addWidget(widget, 1, i)
        
        # 创建日志区域（占据第1行第4列以及向下6行）
        log_container = QWidget()
        log_layout = QVBoxLayout(log_container)
        
        # 日志标题
        log_title = QLabel("操作日志")
        log_title.setFont(self.font_helper.create_title_font())
        log_title.setAlignment(Qt.AlignCenter)
        log_layout.addWidget(log_title)
        
        # 日志文本区域（带滚动）
        log_scroll = QScrollArea()
        log_scroll.setWidgetResizable(True)
        log_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        log_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        
        self.log_widget = QTextEdit()
        self.log_widget.setReadOnly(True)
        self.log_widget.setMaximumHeight(600)
        self.log_widget.setFont(self.font_helper.create_monospace_font())
        self.log_widget.setStyleSheet("""
            QTextEdit {
                background-color: #f8f9fa;
                border: 1px solid #dee2e6;
                border-radius: 4px;
                padding: 5px;
                font-family: Consolas, monospace;
            }
        """)
        
        log_scroll.setWidget(self.log_widget)
        log_layout.addWidget(log_scroll)
        
        # 清除日志按钮
        clear_log_btn = QPushButton("清除日志")
        clear_log_btn.clicked.connect(self.clear_log)
        log_layout.addWidget(clear_log_btn)
        
        # 添加到网格布局（占据1-6行，第4列）
        self.grid_layout.addWidget(log_container, 1, 3, 6, 1)
    
    def create_histogram_row(self):
        """创建直方图行（第2行）"""
        self.histogram_widgets = []
        
        for i in range(3):
            widget = HistogramWidget()
            widget.setObjectName(f"histogram_widget_{i}")
            self.histogram_widgets.append(widget)
            self.grid_layout.addWidget(widget, 2, i)
    
    def create_comparison_row(self):
        """创建对比分析行（第3行）"""
        self.comparison_widget = ComparisonWidget()
        self.comparison_widget.setObjectName("comparison_widget")
        self.grid_layout.addWidget(self.comparison_widget, 3, 0, 1, 3)
    
    def create_info_row(self):
        """创建基本信息行（第4行）"""
        self.info_widgets = []
        
        for i in range(3):
            # 创建滚动区域
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
            scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            
            info_text = QTextEdit()
            info_text.setReadOnly(True)
            info_text.setMaximumHeight(150)
            info_text.setFont(self.font_helper.create_monospace_font())
            info_text.setStyleSheet("""
                QTextEdit {
                    background-color: #f8f9fa;
                    border: 1px solid #dee2e6;
                    border-radius: 4px;
                    padding: 5px;
                }
            """)
            
            scroll.setWidget(info_text)
            self.info_widgets.append(info_text)
            self.grid_layout.addWidget(scroll, 4, i)
    
    def create_reserved_row(self):
        """创建预留行（第5行）"""
        self.reserved_widgets = []
        
        for i in range(3):
            # 创建滚动区域
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
            scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            
            reserved_text = QTextEdit()
            reserved_text.setReadOnly(True)
            reserved_text.setMaximumHeight(150)
            reserved_text.setPlaceholderText("预留区域 - 第6行")
            reserved_text.setStyleSheet("""
                QTextEdit {
                    background-color: #ffffff;
                    border: 1px solid #dee2e6;
                    border-radius: 4px;
                    padding: 5px;
                }
            """)
            
            scroll.setWidget(reserved_text)
            self.reserved_widgets.append(reserved_text)
            self.grid_layout.addWidget(scroll, 5, i)
    
    def create_status_row(self):
        """创建状态行（第6行）"""
        status_widget = QWidget()
        status_layout = QHBoxLayout(status_widget)
        
        # 状态标签
        self.status_label = QLabel("就绪")
        self.status_label.setStyleSheet("QLabel { color: #28a745; font-weight: bold; }")
        status_layout.addWidget(self.status_label)
        
        status_layout.addStretch()
        
        # 图像信息标签
        self.image_info_label = QLabel("未加载图像")
        status_layout.addWidget(self.image_info_label)
        
        # 添加到网格布局
        self.grid_layout.addWidget(status_widget, 6, 0, 1, 3)
    
    def setup_connections(self):
        """设置信号连接"""
        # 图像组件的信号连接
        for i, widget in enumerate(self.image_widgets):
            widget.window_level_changed.connect(
                lambda w, l, idx=i: self.on_window_level_changed(idx, w, l)
            )
            widget.image_clicked.connect(
                lambda x, y, idx=i: self.on_image_clicked(idx, x, y)
            )
        
        # 自定义信号连接
        self.image_loaded.connect(self.on_image_loaded)
        self.window_level_changed.connect(self.on_window_level_changed_internal)
    
    def load_image(self, index: int):
        """加载DICOM图像"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, 
            f"选择DICOM图像{index+1}", 
            "", 
            "DICOM文件 (*.dcm *.dicom);;所有文件 (*)"
        )
        
        if file_path:
            try:
                self.status_label.setText(f"正在加载图像{index+1}...")
                QApplication.processEvents()  # 更新UI
                
                # 加载DICOM文件
                image_data, metadata = self.dicom_loader.load_dicom(file_path)
                
                # 存储数据
                self.loaded_images[index] = image_data
                self.loaded_filenames[index] = file_path
                self.loaded_metadata[index] = metadata
                
                # 发射信号
                self.image_loaded.emit(index, image_data, metadata)
                
                # 记录日志
                self.operation_logger.log_operation(
                    "加载图像", 
                    f"图像{index+1}: {metadata['filename']} ({metadata['rows']}x{metadata['columns']})"
                )
                
                self.status_label.setText("图像加载成功")
                
            except Exception as e:
                QMessageBox.critical(self, "错误", f"加载图像失败: {str(e)}")
                self.operation_logger.log_operation(
                    "加载图像失败", 
                    f"图像{index+1}: {str(e)}",
                    "error"
                )
                self.status_label.setText("图像加载失败")
    
    def on_image_loaded(self, index: int, image_data: np.ndarray, metadata: dict):
        """图像加载完成事件"""
        # 更新图像显示
        self.image_widgets[index].set_image(image_data, metadata['filename'])
        
        # 更新直方图
        self.histogram_widgets[index].update_histogram(image_data)
        
        # 更新基本信息
        self.update_basic_info(index, image_data, metadata)
        
        # 更新状态信息
        loaded_count = sum(1 for img in self.loaded_images if img is not None)
        self.image_info_label.setText(f"已加载 {loaded_count}/3 张图像")
        
        # 记录到日志显示
        self.log_message(f"图像{index+1}加载成功: {metadata['rows']}x{metadata['columns']}")
    
    def update_basic_info(self, index: int, image: np.ndarray, metadata: dict):
        """更新基本信息显示"""
        stats = self.dicom_loader.get_image_stats(image)
        
        info_text = f"""图像{index+1}基本信息：
━━━━━━━━━━━━━━━━━━━━━━━━
文件名：{metadata['filename']}
图像尺寸：{metadata['rows']} × {metadata['columns']}
位深度：{metadata['bits_stored']}位
像素表示：{metadata['pixel_representation']} (0=无符号, 1=有符号)
模态：{metadata['modality']}

灰度统计信息：
━━━━━━━━━━━━━━━━━━━━━━━━
最小值：{stats['min']:.0f}
最大值：{stats['max']:.0f}
动态范围：{stats['dynamic_range']:.0f}
平均值：{stats['mean']:.2f}
标准差：{stats['std']:.2f}
中位数：{stats['median']:.0f}

百分位信息：
━━━━━━━━━━━━━━━━━━━━━━━━
1%：{stats['p1']:.0f}
5%：{stats['p5']:.0f}
25%：{stats['p25']:.0f}
50%：{stats['p50']:.0f}
75%：{stats['p75']:.0f}
95%：{stats['p95']:.0f}
99%：{stats['p99']:.0f}

像素总数：{stats['pixel_count']:,}
"""
        
        self.info_widgets[index].setText(info_text)
    
    def on_window_level_changed(self, index: int, window: int, level: int):
        """窗宽窗位改变事件"""
        # 记录到操作日志
        self.operation_logger.log_operation(
            "窗宽窗位调整",
            f"图像{index+1}: 窗宽={window}, 窗位={level}"
        )
        
        # 更新日志显示
        self.log_message(f"图像{index+1}窗宽窗位调整: 窗宽={window}, 窗位={level}")
    
    def on_window_level_changed_internal(self, index: int, window: int, level: int):
        """内部窗宽窗位改变事件处理"""
        # 可以在这里添加全局的窗宽窗位同步逻辑
        pass
    
    def on_image_clicked(self, index: int, x: int, y: int):
        """图像点击事件"""
        if self.loaded_images[index] is not None:
            pixel_value = self.dicom_loader.get_pixel_value_at_position(
                self.loaded_images[index], x, y
            )
            if pixel_value is not None:
                self.log_message(f"图像{index+1}点击位置 ({x}, {y}): 像素值={pixel_value}")
    
    def analyze_grayscale(self):
        """灰度分析"""
        self.operation_logger.log_operation("灰度分析", "开始执行灰度分析")
        self.log_message("开始灰度分析...")
        
        for i, image in enumerate(self.loaded_images):
            if image is not None:
                # 计算详细的灰度分析
                stats = self.dicom_loader.get_image_stats(image)
                
                # 更新直方图显示
                self.histogram_widgets[i].apply_percentile_filter()
                
                self.log_message(f"图像{i+1}灰度分析完成: "
                               f"范围[{stats['min']:.0f}, {stats['max']:.0f}], "
                               f"均值{stats['mean']:.2f}, 标准差{stats['std']:.2f}")
        
        self.operation_logger.log_operation("灰度分析", "灰度分析完成")
        self.log_message("灰度分析完成")
    
    def analyze_comparison(self):
        """对比分析"""
        self.operation_logger.log_operation("对比分析", "开始执行对比分析")
        self.log_message("开始对比分析...")
        
        loaded_count = sum(1 for img in self.loaded_images if img is not None)
        
        if loaded_count < 2:
            QMessageBox.warning(self, "警告", "至少需要加载2张图像才能进行对比分析")
            self.log_message("对比分析失败: 需要至少2张图像")
            return
        
        # 更新对比分析组件
        self.comparison_widget.update_comparisons(
            self.loaded_images[0], 
            self.loaded_images[1] if self.loaded_images[1] is not None else self.loaded_images[0],
            self.loaded_images[2] if self.loaded_images[2] is not None else self.loaded_images[0]
        )
        
        self.operation_logger.log_operation("对比分析", "对比分析完成")
        self.log_message("对比分析完成")
    
    def advanced_analysis(self):
        """高级分析（占位）"""
        self.operation_logger.log_operation("高级分析", "高级分析功能待实现")
        QMessageBox.information(self, "提示", "高级分析功能正在开发中...")
        self.log_message("高级分析功能待实现")
    
    def log_message(self, message: str):
        """记录日志消息到界面"""
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        log_entry = f"[{timestamp}] {message}\n"
        
        self.log_widget.append(log_entry)
        
        # 自动滚动到底部
        scrollbar = self.log_widget.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())
    
    def clear_log(self):
        """清除日志"""
        self.log_widget.clear()
        self.operation_logger.clear_logs()
        self.log_message("日志已清除")
    
    def closeEvent(self, event):
        """窗口关闭事件"""
        self.operation_logger.log_operation("应用程序关闭", "用户关闭应用程序")
        
        # 导出日志
        log_dir = "logs"
        import os
        os.makedirs(log_dir, exist_ok=True)
        log_file = os.path.join(log_dir, f"operation_log_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt")
        self.operation_logger.export_logs(log_file)
        
        event.accept()
    
    def keyPressEvent(self, event):
        """键盘按键事件"""
        # 快捷键支持
        if event.key() == Qt.Key_F1:
            self.show_help()
        elif event.key() == Qt.Key_F5:
            # 重新加载所有图像
            for i in range(3):
                if self.loaded_filenames[i]:
                    self.load_image(i)
        else:
            super().keyPressEvent(event)
    
    def show_help(self):
        """显示帮助信息"""
        help_text = """
16位DICOM图像分析器 - 帮助

快捷键：
• F1 - 显示此帮助
• F5 - 重新加载所有图像

使用说明：
1. 点击"加载图像"按钮选择DICOM文件
2. 使用窗宽窗位滑块调整图像显示
3. 点击"灰度分析"查看直方图信息
4. 点击"对比分析"查看多图对比结果
5. 右侧日志区域显示操作记录

注意事项：
• 仅支持16位DICOM图像
• 图像大小建议不超过2048×2048
• 支持标准DICOM格式(.dcm)
"""
        
        QMessageBox.information(self, "帮助", help_text)