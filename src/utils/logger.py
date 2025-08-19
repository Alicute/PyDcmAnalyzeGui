import logging
import os
from datetime import datetime
import sys


def setup_logger(name: str = 'DcmAnalyze', level: int = logging.INFO) -> logging.Logger:
    """设置日志记录器
    
    Args:
        name: 日志记录器名称
        level: 日志级别
    
    Returns:
        配置好的日志记录器
    """
    # 创建日志目录
    log_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'logs')
    os.makedirs(log_dir, exist_ok=True)
    
    # 创建日志文件名
    log_filename = f"dcm_analyze_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
    log_path = os.path.join(log_dir, log_filename)
    
    # 配置日志记录器
    logger = logging.getLogger(name)
    logger.setLevel(level)
    
    # 清除现有的处理器
    logger.handlers.clear()
    
    # 文件处理器
    file_handler = logging.FileHandler(log_path, encoding='utf-8')
    file_handler.setLevel(logging.DEBUG)
    
    # 控制台处理器
    console_handler = logging.StreamHandler(sys.stdout)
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


class LoggerMixin:
    """日志混入类，为其他类提供日志功能"""
    
    @property
    def logger(self) -> logging.Logger:
        """获取日志记录器"""
        if not hasattr(self, '_logger'):
            self._logger = logging.getLogger(self.__class__.__name__)
        return self._logger


def log_function_call(func):
    """函数调用日志装饰器"""
    def wrapper(*args, **kwargs):
        logger = logging.getLogger(func.__module__)
        logger.debug(f"调用函数 {func.__name__}")
        try:
            result = func(*args, **kwargs)
            logger.debug(f"函数 {func.__name__} 执行成功")
            return result
        except Exception as e:
            logger.error(f"函数 {func.__name__} 执行失败: {str(e)}")
            raise
    return wrapper


class OperationLogger:
    """操作日志记录器"""
    
    def __init__(self, max_entries: int = 1000):
        self.logger = logging.getLogger(__name__)
        self.max_entries = max_entries
        self.entries = []
    
    def log_operation(self, operation: str, details: str = "", level: str = "info"):
        """记录操作
        
        Args:
            operation: 操作名称
            details: 操作详情
            level: 日志级别
        """
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
        
        entry = {
            'timestamp': timestamp,
            'operation': operation,
            'details': details,
            'level': level
        }
        
        self.entries.append(entry)
        
        # 限制条目数量
        if len(self.entries) > self.max_entries:
            self.entries.pop(0)
        
        # 记录到日志
        log_msg = f"[{operation}] {details}"
        if level.lower() == "debug":
            self.logger.debug(log_msg)
        elif level.lower() == "info":
            self.logger.info(log_msg)
        elif level.lower() == "warning":
            self.logger.warning(log_msg)
        elif level.lower() == "error":
            self.logger.error(log_msg)
        elif level.lower() == "critical":
            self.logger.critical(log_msg)
    
    def get_log_text(self, max_lines: int = 100) -> str:
        """获取日志文本
        
        Args:
            max_lines: 最大行数
        
        Returns:
            格式化的日志文本
        """
        lines = []
        for entry in self.entries[-max_lines:]:
            line = f"[{entry['timestamp']}] {entry['operation']}: {entry['details']}"
            lines.append(line)
        
        return "\n".join(lines)
    
    def clear_logs(self):
        """清除日志"""
        self.entries.clear()
        self.logger.info("操作日志已清除")
    
    def export_logs(self, file_path: str):
        """导出日志到文件
        
        Args:
            file_path: 导出文件路径
        """
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write("Timestamp,Operation,Details,Level\n")
                for entry in self.entries:
                    f.write(f"{entry['timestamp']},{entry['operation']},"
                           f"{entry['details']},{entry['level']}\n")
            self.logger.info(f"日志已导出到: {file_path}")
        except Exception as e:
            self.logger.error(f"导出日志失败: {str(e)}")
    
    def get_operations_by_type(self, operation_type: str) -> list:
        """根据操作类型获取日志
        
        Args:
            operation_type: 操作类型
        
        Returns:
            匹配的日志条目列表
        """
        return [entry for entry in self.entries if entry['operation'] == operation_type]
    
    def get_log_stats(self) -> dict:
        """获取日志统计信息
        
        Returns:
            统计信息字典
        """
        stats = {
            'total_entries': len(self.entries),
            'operations_by_type': {},
            'operations_by_level': {'debug': 0, 'info': 0, 'warning': 0, 'error': 0, 'critical': 0}
        }
        
        for entry in self.entries:
            # 按类型统计
            op_type = entry['operation']
            if op_type not in stats['operations_by_type']:
                stats['operations_by_type'][op_type] = 0
            stats['operations_by_type'][op_type] += 1
            
            # 按级别统计
            level = entry['level'].lower()
            if level in stats['operations_by_level']:
                stats['operations_by_level'][level] += 1
        
        return stats