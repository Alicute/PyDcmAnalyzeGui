import numpy as np
from typing import Tuple, Optional
import logging


class LUTGenerator:
    """查找表(LUT)生成器，用于窗宽窗位调整"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.lut_cache = {}  # 缓存LUT以提高性能
    
    def generate_lut(self, window: float, level: float, inverted: bool = False) -> np.ndarray:
        """生成8位查找表
        
        Args:
            window: 窗宽
            level: 窗位
            inverted: 是否反转
        
        Returns:
            65536长度的8位LUT数组
        """
        # 检查缓存
        cache_key = (window, level, inverted)
        if cache_key in self.lut_cache:
            return self.lut_cache[cache_key]
        
        # 处理无效窗宽
        if window <= 0:
            window = 1.0
        
        # 生成LUT
        lut = np.zeros(65536, dtype=np.uint8)
        
        # 计算窗宽窗位映射
        # 公式: output = ((value - level + window/2) * 255 / window)
        for i in range(65536):
            value = ((i - level + window / 2) * 255.0 / window)
            value = np.clip(value, 0, 255)
            lut[i] = int(value)
        
        # 反转处理
        if inverted:
            lut = 255 - lut
        
        # 缓存结果
        self.lut_cache[cache_key] = lut
        
        # 如果缓存太大，清除最旧的条目
        if len(self.lut_cache) > 100:
            oldest_key = next(iter(self.lut_cache))
            del self.lut_cache[oldest_key]
        
        return lut
    
    def apply_lut(self, image: np.ndarray, lut: np.ndarray) -> np.ndarray:
        """应用LUT到图像
        
        Args:
            image: 输入图像（16位）
            lut: 查找表
        
        Returns:
            8位显示图像
        """
        if image is None or lut is None:
            return None
        
        try:
            # 使用LUT映射
            display_image = lut[image]
            return display_image
        except Exception as e:
            self.logger.error(f"应用LUT失败: {str(e)}")
            return None
    
    def apply_window_level(self, image: np.ndarray, window: float, level: float, 
                          inverted: bool = False) -> np.ndarray:
        """直接应用窗宽窗位到图像
        
        Args:
            image: 输入图像
            window: 窗宽
            level: 窗位
            inverted: 是否反转
        
        Returns:
            8位显示图像
        """
        lut = self.generate_lut(window, level, inverted)
        return self.apply_lut(image, lut)
    
    def generate_linear_lut(self, min_val: int, max_val: int, inverted: bool = False) -> np.ndarray:
        """生成线性映射LUT
        
        Args:
            min_val: 最小输入值
            max_val: 最大输入值
            inverted: 是否反转
        
        Returns:
            65536长度的8位LUT数组
        """
        lut = np.zeros(65536, dtype=np.uint8)
        
        if max_val <= min_val:
            return lut
        
        # 线性映射
        scale = 255.0 / (max_val - min_val)
        for i in range(65536):
            if i < min_val:
                value = 0
            elif i > max_val:
                value = 255
            else:
                value = (i - min_val) * scale
            lut[i] = int(value)
        
        if inverted:
            lut = 255 - lut
        
        return lut
    
    def generate_gamma_lut(self, gamma: float, inverted: bool = False) -> np.ndarray:
        """生成伽马校正LUT
        
        Args:
            gamma: 伽马值
            inverted: 是否反转
        
        Returns:
            65536长度的8位LUT数组
        """
        lut = np.zeros(65536, dtype=np.uint8)
        
        # 伽马校正
        for i in range(65536):
            value = (i / 65535.0) ** gamma * 255
            value = np.clip(value, 0, 255)
            lut[i] = int(value)
        
        if inverted:
            lut = 255 - lut
        
        return lut
    
    def generate_sigmoid_lut(self, center: float, width: float, inverted: bool = False) -> np.ndarray:
        """生成S型曲线LUT
        
        Args:
            center: 中心点
            width: 宽度
            inverted: 是否反转
        
        Returns:
            65536长度的8位LUT数组
        """
        lut = np.zeros(65536, dtype=np.uint8)
        
        # S型曲线
        for i in range(65536):
            x = (i - center) / width
            value = 1.0 / (1.0 + np.exp(-x)) * 255
            value = np.clip(value, 0, 255)
            lut[i] = int(value)
        
        if inverted:
            lut = 255 - lut
        
        return lut
    
    def get_window_level_from_lut(self, lut: np.ndarray) -> Tuple[float, float]:
        """从LUT反推窗宽窗位（近似值）"""
        try:
            # 找到LUT值为0和255对应的输入值
            zero_indices = np.where(lut == 0)[0]
            full_indices = np.where(lut == 255)[0]
            
            if len(zero_indices) > 0 and len(full_indices) > 0:
                min_val = zero_indices[-1]  # 最后一个0值
                max_val = full_indices[0]   # 第一个255值
                
                window = max_val - min_val
                level = (max_val + min_val) / 2
                
                return float(window), float(level)
            else:
                return 400.0, 1000.0
        except Exception:
            return 400.0, 1000.0
    
    def clear_cache(self):
        """清除LUT缓存"""
        self.lut_cache.clear()
        self.logger.info("LUT缓存已清除")
    
    def get_cache_size(self) -> int:
        """获取缓存大小"""
        return len(self.lut_cache)
    
    def optimize_lut_for_range(self, image: np.ndarray, percentile_low: float = 1.0, 
                               percentile_high: float = 99.0) -> Tuple[float, float]:
        """基于图像数据优化窗宽窗位
        
        Args:
            image: 输入图像
            percentile_low: 低百分位
            percentile_high: 高百分位
        
        Returns:
            优化的窗宽和窗位
        """
        if image is None:
            return 400.0, 1000.0
        
        try:
            # 计算百分位数值
            p_low = np.percentile(image, percentile_low)
            p_high = np.percentile(image, percentile_high)
            
            window = p_high - p_low
            level = (p_high + p_low) / 2
            
            return float(window), float(level)
        except Exception as e:
            self.logger.error(f"优化窗宽窗位失败: {str(e)}")
            return 400.0, 1000.0
    
    def apply_custom_lut(self, image: np.ndarray, lut_function) -> np.ndarray:
        """应用自定义LUT函数
        
        Args:
            image: 输入图像
            lut_function: LUT函数，接受一个值返回映射后的值
        
        Returns:
            处理后的图像
        """
        if image is None or lut_function is None:
            return None
        
        try:
            # 向量化应用LUT函数
            display_image = np.vectorize(lut_function)(image)
            display_image = np.clip(display_image, 0, 255).astype(np.uint8)
            return display_image
        except Exception as e:
            self.logger.error(f"应用自定义LUT失败: {str(e)}")
            return None