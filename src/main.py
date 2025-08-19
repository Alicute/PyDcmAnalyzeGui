#!/usr/bin/env python
"""
16位DICOM图像分析GUI软件 - 应用程序入口点
"""

import sys
import os
import argparse
import logging
from PySide6.QtWidgets import QApplication, QMessageBox
from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon


from gui.main_window import MainWindow
from utils.logger import setup_logger
from utils.font_helper import FontHelper


def parse_arguments():
    """解析命令行参数"""
    parser = argparse.ArgumentParser(description='16位DICOM图像分析器')
    parser.add_argument('--version', action='version', version='PyDcmAnalyzeGui 0.1.0')
    parser.add_argument('--debug', action='store_true', help='启用调试模式')
    parser.add_argument('--log-level', choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'],
                       default='INFO', help='设置日志级别')
    parser.add_argument('--maximize', action='store_true', help='启动时最大化窗口')
    parser.add_argument('--load-images', nargs='+', help='启动时加载的DICOM文件路径')
    return parser.parse_args()


def setup_application(args):
    """设置应用程序"""
    # 创建QApplication实例
    app = QApplication(sys.argv)
    
    # 设置应用程序信息
    app.setApplicationName("PyDcmAnalyzeGui")
    app.setApplicationVersion("0.1.0")
    app.setOrganizationName("PyDcmAnalyze")
    app.setOrganizationDomain("pydcmanalyze.com")
    
    # 设置高DPI支持
    app.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    app.setAttribute(Qt.AA_UseHighDpiPixmaps, True)
    
    # 设置日志级别
    log_level = getattr(logging, args.log_level)
    logger = setup_logger(level=log_level)
    
    if args.debug:
        logger.debug("调试模式已启用")
    
    return app, logger


def load_images_on_startup(main_window, image_paths):
    """启动时加载图像"""
    if not image_paths:
        return
    
    logger = logging.getLogger(__name__)
    
    for i, path in enumerate(image_paths[:3]):  # 最多加载3张
        if os.path.exists(path):
            try:
                main_window.load_image(i)
                logger.info(f"自动加载图像: {path}")
            except Exception as e:
                logger.error(f"自动加载图像失败 {path}: {str(e)}")
        else:
            logger.warning(f"文件不存在: {path}")


def show_splash_screen():
    """显示启动画面"""
    splash_text = """
    ╔══════════════════════════════════════════════════════════════╗
    ║                                                              ║
    ║                    16位DICOM图像分析器                       ║
    ║                                                              ║
    ║                          v0.1.0                             ║
    ║                                                              ║
    ║                正在初始化，请稍候...                         ║
    ║                                                              ║
    ╚══════════════════════════════════════════════════════════════╝
    """
    
    print(splash_text)


def check_dependencies():
    """检查依赖项"""
    required_packages = [
        'PySide6', 'pydicom', 'numpy', 'matplotlib', 
        'opencv-python', 'SimpleITK', 'scipy', 'pandas'
    ]
    
    missing_packages = []
    
    for package in required_packages:
        try:
            __import__(package.replace('-', '_'))
        except ImportError:
            missing_packages.append(package)
    
    if missing_packages:
        print(f"错误：缺少以下依赖项：")
        for pkg in missing_packages:
            print(f"  - {pkg}")
        print(f"\n请使用以下命令安装依赖项：")
        print(f"pip install {' '.join(missing_packages)}")
        return False
    
    return True


def main():
    """主函数"""
    # 显示启动画面
    show_splash_screen()
    
    # 解析命令行参数
    args = parse_arguments()
    
    # 检查依赖项
    if not check_dependencies():
        sys.exit(1)
    
    try:
        # 设置应用程序
        app, logger = setup_application(args)
        
        logger.info("启动16位DICOM图像分析器...")
        
        # 创建主窗口
        main_window = MainWindow()
        
        # 最大化窗口（如果指定）
        if args.maximize:
            main_window.showMaximized()
        else:
            main_window.show()
        
        # 自动加载图像（如果指定）
        if args.load_images:
            load_images_on_startup(main_window, args.load_images)
        
        logger.info("应用程序启动完成")
        
        # 运行应用程序
        sys.exit(app.exec_())
        
    except Exception as e:
        print(f"启动失败: {str(e)}")
        if 'logger' in locals():
            logger.critical(f"应用程序启动失败: {str(e)}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()