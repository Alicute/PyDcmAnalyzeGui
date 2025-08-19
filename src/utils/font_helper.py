from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QFont, QFontDatabase, QFontInfo
import platform
import os
import logging


class FontHelper:
    """字体管理工具"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.font_families = self.get_font_families()
        self.backup_fonts_loaded = False
        self.load_backup_fonts()
    
    def get_font_families(self) -> list:
        """获取字体家族列表（按优先级排序）"""
        system = platform.system()
        
        if system == "Windows":
            return [
                "Microsoft YaHei",     # 微软雅黑
                "SimHei",              # 黑体
                "SimSun",              # 宋体
                "KaiTi",               # 楷体
                "Arial",
                "Tahoma",
                "Verdana"
            ]
        elif system == "Linux":
            return [
                "SimHei",              # 中文字体
                "WenQuanYi Micro Hei",  # 文泉驿微米黑
                "WenQuanYi Zen Hei",   # 文泉驿正黑
                "Noto Sans CJK SC",    # 思源黑体
                "Arial Unicode MS",
                "DejaVu Sans",
                "Liberation Sans",
                "Arial"
            ]
        else:  # macOS
            return [
                "PingFang SC",         # 苹方
                "Hiragino Sans GB",    # 冬青黑体
                "Microsoft YaHei",     # 微软雅黑
                "Arial Unicode MS",
                "Helvetica Neue",
                "Arial"
            ]
    
    def load_backup_fonts(self):
        """加载备用字体"""
        if self.backup_fonts_loaded:
            return
        
        try:
            # 尝试从资源目录加载字体
            resource_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 
                                       'resources', 'fonts')
            
            if os.path.exists(resource_dir):
                font_files = [f for f in os.listdir(resource_dir) 
                             if f.lower().endswith(('.ttf', '.ttc', '.otf'))]
                
                for font_file in font_files:
                    font_path = os.path.join(resource_dir, font_file)
                    font_id = QFontDatabase.addApplicationFont(font_path)
                    if font_id >= 0:
                        font_families = QFontDatabase.applicationFontFamilies(font_id)
                        self.logger.info(f"成功加载字体: {font_file} -> {font_families}")
                    else:
                        self.logger.warning(f"加载字体失败: {font_file}")
            
            self.backup_fonts_loaded = True
        except Exception as e:
            self.logger.error(f"加载备用字体失败: {str(e)}")
    
    def get_available_font(self) -> str:
        """获取可用的最佳字体"""
        # 首先尝试系统字体
        for family in self.font_families:
            font = QFont(family)
            font_info = QFontInfo(font)
            if font_info.family() == family:
                return family
        
        # 如果没有找到合适的字体，使用默认字体
        default_font = QApplication.font()
        self.logger.warning(f"未找到合适的字体，使用默认字体: {default_font.family()}")
        return default_font.family()
    
    def apply_font(self, widget, font_size: int = 10, font_weight: QFont.Weight = QFont.Normal):
        """应用字体到组件及其子组件
        
        Args:
            widget: 要应用字体的组件
            font_size: 字体大小
            font_weight: 字体粗细
        """
        font_family = self.get_available_font()
        
        font = QFont(font_family)
        font.setPointSize(font_size)
        font.setWeight(font_weight)
        
        widget.setFont(font)
        
        # 递归应用到子组件
        for child in widget.children():
            if hasattr(child, 'setFont'):
                self.apply_font(child, font_size, font_weight)
    
    def create_title_font(self, size_multiplier: float = 1.2) -> QFont:
        """创建标题字体
        
        Args:
            size_multiplier: 大小倍数
        
        Returns:
            配置好的标题字体
        """
        font_family = self.get_available_font()
        font = QFont(font_family)
        font.setPointSize(int(10 * size_multiplier))
        font.setBold(True)
        return font
    
    def create_monospace_font(self) -> QFont:
        """创建等宽字体（用于显示代码或日志）"""
        # 尝试找到等宽字体
        monospace_fonts = [
            "Consolas",
            "Courier New",
            "Monaco",
            "Menlo",
            "DejaVu Sans Mono",
            "Liberation Mono"
        ]
        
        for family in monospace_fonts:
            font = QFont(family)
            font_info = QFontInfo(font)
            if font_info.family() == family:
                font.setPointSize(9)
                return font
        
        # 如果没有找到等宽字体，使用默认字体
        font = QApplication.font()
        font.setPointSize(9)
        return font
    
    def get_system_fonts(self) -> list:
        """获取系统所有可用字体"""
        font_db = QFontDatabase()
        font_families = font_db.families()
        return sorted(font_families)
    
    def has_chinese_support(self, font_family: str) -> bool:
        """检查字体是否支持中文
        
        Args:
            font_family: 字体家族名称
        
        Returns:
            是否支持中文
        """
        # 简单的检查方法：尝试创建包含中文字符的字体
        font = QFont(font_family)
        test_text = "测试中文Test"
        
        # 获取字体的度量信息
        font_metrics = QFontMetrics(font)
        text_width = font_metrics.width(test_text)
        
        # 如果宽度为0或很小，可能不支持中文
        return text_width > 0
    
    def get_best_chinese_font(self) -> str:
        """获取最佳中文字体"""
        for family in self.font_families:
            if self.has_chinese_support(family):
                return family
        
        # 如果没有找到支持中文的字体，返回默认字体
        return QApplication.font().family()
    
    def set_font_by_role(self, widget, role: str = "default"):
        """根据角色设置字体
        
        Args:
            widget: 要设置字体的组件
            role: 字体角色 ('default', 'title', 'subtitle', 'monospace', 'button')
        """
        font_family = self.get_available_font()
        font = QFont(font_family)
        
        if role == "title":
            font.setPointSize(14)
            font.setBold(True)
        elif role == "subtitle":
            font.setPointSize(12)
            font.setBold(True)
        elif role == "monospace":
            font = self.create_monospace_font()
        elif role == "button":
            font.setPointSize(10)
            font.setBold(True)
        else:  # default
            font.setPointSize(10)
        
        widget.setFont(font)
    
    def measure_text_width(self, text: str, font_size: int = 10) -> int:
        """测量文本宽度
        
        Args:
            text: 要测量的文本
            font_size: 字体大小
        
        Returns:
            文本宽度（像素）
        """
        font_family = self.get_available_font()
        font = QFont(font_family)
        font.setPointSize(font_size)
        
        font_metrics = QFontMetrics(font)
        return font_metrics.width(text)
    
    def get_font_height(self, font_size: int = 10) -> int:
        """获取字体高度
        
        Args:
            font_size: 字体大小
        
        Returns:
            字体高度（像素）
        """
        font_family = self.get_available_font()
        font = QFont(font_family)
        font.setPointSize(font_size)
        
        font_metrics = QFontMetrics(font)
        return font_metrics.height()
    
    def create_font_with_style(self, family: str = None, size: int = 10, 
                              bold: bool = False, italic: bool = False, 
                              underline: bool = False) -> QFont:
        """创建带样式的字体
        
        Args:
            family: 字体家族（None表示使用默认）
            size: 字体大小
            bold: 是否粗体
            italic: 是否斜体
            underline: 是否下划线
        
        Returns:
            配置好的字体
        """
        if family is None:
            family = self.get_available_font()
        
        font = QFont(family)
        font.setPointSize(size)
        font.setBold(bold)
        font.setItalic(italic)
        font.setUnderline(underline)
        
        return font