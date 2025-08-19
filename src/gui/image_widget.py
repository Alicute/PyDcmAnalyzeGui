from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QSlider, 
                            QPushButton, QFrame, QScrollArea, QGraphicsView, 
                            QGraphicsScene, QGraphicsItem, QMenu, QSizePolicy)
from PySide6.QtCore import Qt, Signal, QPointF, QRectF, QSize
from PySide6.QtGui import QPixmap, QImage, QPainter, QPen, QColor, QWheelEvent, QCursor, QFontMetrics, QAction
import numpy as np
import cv2
from typing import Optional, Tuple, Dict, Any
import logging

from ..core.lut_generator import LUTGenerator


class DicomGraphicsScene(QGraphicsScene):
    """自定义图形场景，支持缩放和平移"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.logger = logging.getLogger(__name__)
        self.image_data = None
        self.current_pixmap = None
        self.zoom_factor = 1.0
        self.scene_rect = QRectF()
    
    def set_image(self, pixmap: QPixmap):
        """设置图像"""
        self.clear()
        self.current_pixmap = pixmap
        self.addPixmap(pixmap)
        self.scene_rect = self.itemsBoundingRect()
        self.setSceneRect(self.scene_rect)
    
    def wheelEvent(self, event: QWheelEvent):
        """鼠标滚轮缩放"""
        if not self.current_pixmap:
            return
        
        # 获取鼠标位置
        mouse_pos = event.scenePos()
        
        # 计算缩放因子
        zoom_in_factor = 1.25
        zoom_out_factor = 1.0 / zoom_in_factor
        
        # 根据滚轮方向确定缩放
        if event.angleDelta().y() > 0:
            zoom_factor = zoom_in_factor
        else:
            zoom_factor = zoom_out_factor
        
        self.zoom_factor *= zoom_factor
        
        # 限制缩放范围
        self.zoom_factor = max(0.1, min(10.0, self.zoom_factor))
        
        # 应用缩放
        self.views()[0].resetTransform()
        self.views()[0].scale(self.zoom_factor, self.zoom_factor)
        
        # 调整视图中心以保持鼠标位置不变
        view_center = self.views()[0].mapToScene(self.views()[0].viewport().rect().center())
        new_center = mouse_pos + (view_center - mouse_pos) * zoom_factor
        self.views()[0].centerOn(new_center)


class DicomGraphicsView(QGraphicsView):
    """自定义图形视图，支持平移和缩放"""
    
    image_clicked = Signal(int, int)  # x, y坐标
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.logger = logging.getLogger(__name__)
        self.setDragMode(QGraphicsView.ScrollHandDrag)
        self.setRenderHint(QPainter.Antialiasing)
        self.setRenderHint(QPainter.SmoothPixmapTransform)
        self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)
        self.setResizeAnchor(QGraphicsView.AnchorUnderMouse)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.setMouseTracking(True)
        
        # 用于存储原始图像数据
        self.original_image = None
        self.current_scale = 1.0
        
        # 右键菜单
        self.setContextMenuPolicy(Qt.CustomContextMenu)
        self.customContextMenuRequested.connect(self.show_context_menu)
    
    def set_original_image(self, image: np.ndarray):
        """设置原始图像数据"""
        self.original_image = image
    
    def show_context_menu(self, position):
        """显示右键菜单"""
        menu = QMenu(self)
        
        # 重置缩放
        reset_action = QAction("重置缩放", self)
        reset_action.triggered.connect(self.reset_zoom)
        menu.addAction(reset_action)
        
        # 适应窗口
        fit_action = QAction("适应窗口", self)
        fit_action.triggered.connect(self.fit_to_window)
        menu.addAction(fit_action)
        
        menu.addSeparator()
        
        # 实际大小
        actual_size_action = QAction("实际大小", self)
        actual_size_action.triggered.connect(self.actual_size)
        menu.addAction(actual_size_action)
        
        # 缩放级别
        zoom_in_action = QAction("放大 (25%)", self)
        zoom_in_action.triggered.connect(lambda: self.zoom(1.25))
        menu.addAction(zoom_in_action)
        
        zoom_out_action = QAction("缩小 (25%)", self)
        zoom_out_action.triggered.connect(lambda: self.zoom(0.8))
        menu.addAction(zoom_out_action)
        
        menu.exec_(self.viewport().mapToGlobal(position))
    
    def reset_zoom(self):
        """重置缩放"""
        self.resetTransform()
        self.current_scale = 1.0
    
    def fit_to_window(self):
        """适应窗口大小"""
        if self.scene() and self.scene().items():
            self.fitInView(self.scene().itemsBoundingRect(), Qt.KeepAspectRatio)
            self.current_scale = self.transform().m11()
    
    def actual_size(self):
        """显示实际大小"""
        self.resetTransform()
        self.current_scale = 1.0
    
    def zoom(self, factor: float):
        """缩放"""
        self.scale(factor, factor)
        self.current_scale *= factor
    
    def mousePressEvent(self, event):
        """鼠标按下事件"""
        if event.button() == Qt.LeftButton:
            # 获取点击位置的图像坐标
            scene_pos = self.mapToScene(event.pos())
            if self.original_image is not None:
                x = int(scene_pos.x())
                y = int(scene_pos.y())
                if 0 <= x < self.original_image.shape[1] and 0 <= y < self.original_image.shape[0]:
                    self.image_clicked.emit(x, y)
        
        super().mousePressEvent(event)
    
    def wheelEvent(self, event: QWheelEvent):
        """鼠标滚轮事件"""
        # 传递给场景处理
        if self.scene():
            self.scene().wheelEvent(event)


class DicomImageWidget(QWidget):
    """DICOM图像显示组件"""
    
    window_level_changed = Signal(int, int)  # window, level
    image_clicked = Signal(int, int)  # x, y坐标
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.logger = logging.getLogger(__name__)
        
        # 图像数据
        self.image_data = None
        self.filename = ""
        self.metadata = {}
        
        # 窗宽窗位参数
        self.window = 400
        self.level = 1000
        self.inverted = False
        self.auto_window_level = True
        
        # LUT生成器
        self.lut_generator = LUTGenerator()
        
        # 组件
        self.filename_label = None
        self.graphics_view = None
        self.scene = None
        self.window_slider = None
        self.level_slider = None
        self.window_label = None
        self.level_label = None
        self.invert_btn = None
        self.reset_btn = None
        
        # 初始化UI
        self.init_ui()
        
        # 设置样式
        self.setStyleSheet("""
            DicomImageWidget {
                background-color: #ffffff;
                border: 1px solid #dee2e6;
                border-radius: 5px;
                padding: 5px;
            }
            QLabel {
                color: #495057;
            }
            QPushButton {
                background-color: #007bff;
                color: white;
                border: none;
                border-radius: 3px;
                padding: 5px 10px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #0056b3;
            }
            QPushButton:pressed {
                background-color: #004085;
            }
            QSlider::groove:horizontal {
                border: 1px solid #bbb;
                background: white;
                height: 10px;
                border-radius: 4px;
            }
            QSlider::handle:horizontal {
                background: #007bff;
                border: 1px solid #007bff;
                width: 18px;
                margin: -2px 0;
                border-radius: 9px;
            }
            QSlider::handle:horizontal:hover {
                background: #0056b3;
                border: 1px solid #0056b3;
            }
        """)
    
    def init_ui(self):
        """初始化用户界面"""
        layout = QVBoxLayout(self)
        layout.setSpacing(5)
        layout.setContentsMargins(5, 5, 5, 5)
        
        # 文件名显示
        self.filename_label = QLabel("未加载图像")
        self.filename_label.setAlignment(Qt.AlignCenter)
        self.filename_label.setStyleSheet("font-weight: bold; font-size: 12px; padding: 5px;")
        layout.addWidget(self.filename_label)
        
        # 图像显示区域
        self.graphics_view = DicomGraphicsView()
        self.scene = DicomGraphicsScene(self.graphics_view)
        self.graphics_view.setScene(self.scene)
        self.graphics_view.setMinimumSize(300, 300)
        self.graphics_view.setMaximumHeight(400)
        self.graphics_view.image_clicked.connect(self.on_image_clicked)
        layout.addWidget(self.graphics_view, 1)  # 伸缩因子为1
        
        # 控制面板
        control_panel = QWidget()
        control_layout = QHBoxLayout(control_panel)
        control_layout.setSpacing(10)
        
        # 窗宽控制
        window_layout = QVBoxLayout()
        self.window_label = QLabel("窗宽: 400")
        window_layout.addWidget(self.window_label)
        
        self.window_slider = QSlider(Qt.Horizontal)
        self.window_slider.setRange(1, 65535)
        self.window_slider.setValue(400)
        self.window_slider.setTickPosition(QSlider.TicksBelow)
        self.window_slider.setTickInterval(1000)
        self.window_slider.valueChanged.connect(self.on_window_changed)
        window_layout.addWidget(self.window_slider)
        
        control_layout.addLayout(window_layout)
        
        # 窗位控制
        level_layout = QVBoxLayout()
        self.level_label = QLabel("窗位: 1000")
        level_layout.addWidget(self.level_label)
        
        self.level_slider = QSlider(Qt.Horizontal)
        self.level_slider.setRange(0, 65535)
        self.level_slider.setValue(1000)
        self.level_slider.setTickPosition(QSlider.TicksBelow)
        self.level_slider.setTickInterval(1000)
        self.level_slider.valueChanged.connect(self.on_level_changed)
        level_layout.addWidget(self.level_slider)
        
        control_layout.addLayout(level_layout)
        
        # 按钮组
        button_layout = QVBoxLayout()
        
        self.invert_btn = QPushButton("反转")
        self.invert_btn.setMaximumWidth(60)
        self.invert_btn.clicked.connect(self.toggle_invert)
        button_layout.addWidget(self.invert_btn)
        
        self.reset_btn = QPushButton("重置")
        self.reset_btn.setMaximumWidth(60)
        self.reset_btn.clicked.connect(self.reset_window_level)
        button_layout.addWidget(self.reset_btn)
        
        control_layout.addLayout(button_layout)
        
        layout.addWidget(control_panel)
    
    def set_image(self, image: np.ndarray, filename: str):
        """设置图像数据"""
        try:
            self.image_data = image
            self.filename = filename
            self.filename_label.setText(filename)
            
            # 设置图形视图的原始图像
            self.graphics_view.set_original_image(image)
            
            # 自动计算窗宽窗位
            if self.auto_window_level:
                self.calculate_auto_window_level()
            
            # 更新显示
            self.update_display()
            
            self.logger.info(f"图像设置成功: {filename}")
            
        except Exception as e:
            self.logger.error(f"设置图像失败: {str(e)}")
    
    def calculate_auto_window_level(self):
        """自动计算窗宽窗位"""
        if self.image_data is None:
            return
        
        # 使用LUT生成器的优化方法
        self.window, self.level = self.lut_generator.optimize_lut_for_range(
            self.image_data, 1.0, 99.0
        )
        
        # 更新滑块
        self.window_slider.setValue(int(self.window))
        self.level_slider.setValue(int(self.level))
        
        # 更新标签
        self.update_slider_labels()
    
    def update_display(self):
        """更新图像显示"""
        if self.image_data is None:
            return
        
        try:
            # 生成LUT并应用
            display_image = self.lut_generator.apply_window_level(
                self.image_data, self.window, self.level, self.inverted
            )
            
            # 转换为QPixmap
            height, width = display_image.shape
            bytes_per_line = width
            q_image = QImage(display_image.data, width, height, 
                           bytes_per_line, QImage.Format_Grayscale8)
            
            pixmap = QPixmap.fromImage(q_image)
            
            # 设置到场景
            self.scene.set_image(pixmap)
            
            # 适应视图
            self.graphics_view.fit_to_window()
            
        except Exception as e:
            self.logger.error(f"更新显示失败: {str(e)}")
    
    def on_window_changed(self, value: int):
        """窗宽改变事件"""
        self.window = value
        self.window_label.setText(f"窗宽: {value}")
        self.window_level_changed.emit(self.window, self.level)
        self.update_display()
    
    def on_level_changed(self, value: int):
        """窗位改变事件"""
        self.level = value
        self.level_label.setText(f"窗位: {value}")
        self.window_level_changed.emit(self.window, self.level)
        self.update_display()
    
    def on_image_clicked(self, x: int, y: int):
        """图像点击事件"""
        self.image_clicked.emit(x, y)
    
    def toggle_invert(self):
        """切换图像反转"""
        self.inverted = not self.inverted
        self.invert_btn.setText("正常" if self.inverted else "反转")
        self.update_display()
    
    def reset_window_level(self):
        """重置窗宽窗位"""
        self.calculate_auto_window_level()
        self.update_display()
    
    def set_window_level(self, window: int, level: int):
        """设置窗宽窗位"""
        self.window = window
        self.level = level
        self.window_slider.setValue(window)
        self.level_slider.setValue(level)
        self.update_display()
    
    def update_slider_labels(self):
        """更新滑块标签"""
        self.window_label.setText(f"窗宽: {int(self.window)}")
        self.level_label.setText(f"窗位: {int(self.level)}")
    
    def get_current_display_image(self) -> Optional[np.ndarray]:
        """获取当前显示的图像数据"""
        if self.image_data is None:
            return None
        
        return self.lut_generator.apply_window_level(
            self.image_data, self.window, self.level, self.inverted
        )
    
    def get_window_level_info(self) -> Dict[str, Any]:
        """获取窗宽窗位信息"""
        return {
            'window': self.window,
            'level': self.level,
            'inverted': self.inverted,
            'auto_window_level': self.auto_window_level
        }
    
    def set_auto_window_level(self, auto: bool):
        """设置是否自动计算窗宽窗位"""
        self.auto_window_level = auto
        if auto and self.image_data is not None:
            self.calculate_auto_window_level()
            self.update_display()
    
    def resizeEvent(self, event):
        """窗口大小改变事件"""
        super().resizeEvent(event)
        # 如果已有图像，重新适应窗口
        if self.image_data is not None:
            self.graphics_view.fit_to_window()