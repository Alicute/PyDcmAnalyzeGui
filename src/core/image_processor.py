import numpy as np
import cv2
from typing import Tuple, Dict, Optional, List, Any
from scipy import ndimage
import logging


class ImageProcessor:
    """图像处理工具类"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
    
    def resize_image(self, image: np.ndarray, width: int, height: int, 
                    method: str = 'linear') -> np.ndarray:
        """调整图像大小
        
        Args:
            image: 输入图像
            width: 目标宽度
            height: 目标高度
            method: 插值方法 ('linear', 'nearest', 'cubic')
        
        Returns:
            调整大小后的图像
        """
        if image is None:
            return None
        
        try:
            interpolation_map = {
                'linear': cv2.INTER_LINEAR,
                'nearest': cv2.INTER_NEAREST,
                'cubic': cv2.INTER_CUBIC,
                'area': cv2.INTER_AREA,
                'lanczos': cv2.INTER_LANCZOS4
            }
            
            interpolation = interpolation_map.get(method, cv2.INTER_LINEAR)
            resized = cv2.resize(image, (width, height), interpolation=interpolation)
            
            return resized
        except Exception as e:
            self.logger.error(f"调整图像大小失败: {str(e)}")
            return None
    
    def rotate_image(self, image: np.ndarray, angle: float, 
                    center: Optional[Tuple[int, int]] = None) -> np.ndarray:
        """旋转图像
        
        Args:
            image: 输入图像
            angle: 旋转角度（度）
            center: 旋转中心，如果为None则使用图像中心
        
        Returns:
            旋转后的图像
        """
        if image is None:
            return None
        
        try:
            h, w = image.shape[:2]
            if center is None:
                center = (w // 2, h // 2)
            
            # 计算旋转矩阵
            rotation_matrix = cv2.getRotationMatrix2D(center, angle, 1.0)
            
            # 计算新图像的大小
            cos_val = np.abs(rotation_matrix[0, 0])
            sin_val = np.abs(rotation_matrix[0, 1])
            new_w = int((h * sin_val) + (w * cos_val))
            new_h = int((h * cos_val) + (w * sin_val))
            
            # 调整旋转矩阵
            rotation_matrix[0, 2] += (new_w / 2) - center[0]
            rotation_matrix[1, 2] += (new_h / 2) - center[1]
            
            # 执行旋转
            rotated = cv2.warpAffine(image, rotation_matrix, (new_w, new_h),
                                   flags=cv2.INTER_LINEAR,
                                   borderMode=cv2.BORDER_CONSTANT,
                                   borderValue=0)
            
            return rotated
        except Exception as e:
            self.logger.error(f"旋转图像失败: {str(e)}")
            return None
    
    def flip_image(self, image: np.ndarray, direction: str = 'horizontal') -> np.ndarray:
        """翻转图像
        
        Args:
            image: 输入图像
            direction: 翻转方向 ('horizontal', 'vertical', 'both')
        
        Returns:
            翻转后的图像
        """
        if image is None:
            return None
        
        try:
            if direction == 'horizontal':
                return cv2.flip(image, 1)
            elif direction == 'vertical':
                return cv2.flip(image, 0)
            elif direction == 'both':
                return cv2.flip(image, -1)
            else:
                return image
        except Exception as e:
            self.logger.error(f"翻转图像失败: {str(e)}")
            return None
    
    def apply_gaussian_filter(self, image: np.ndarray, sigma: float = 1.0) -> np.ndarray:
        """应用高斯滤波
        
        Args:
            image: 输入图像
            sigma: 高斯核标准差
        
        Returns:
            滤波后的图像
        """
        if image is None:
            return None
        
        try:
            # 计算高斯核大小
            kernel_size = int(2 * np.ceil(3 * sigma) + 1)
            if kernel_size % 2 == 0:
                kernel_size += 1
            
            filtered = cv2.GaussianBlur(image, (kernel_size, kernel_size), sigma)
            return filtered
        except Exception as e:
            self.logger.error(f"应用高斯滤波失败: {str(e)}")
            return None
    
    def apply_median_filter(self, image: np.ndarray, kernel_size: int = 3) -> np.ndarray:
        """应用中值滤波
        
        Args:
            image: 输入图像
            kernel_size: 核大小（必须是奇数）
        
        Returns:
            滤波后的图像
        """
        if image is None:
            return None
        
        try:
            if kernel_size % 2 == 0:
                kernel_size += 1
            
            filtered = cv2.medianBlur(image.astype(np.uint8), kernel_size)
            return filtered
        except Exception as e:
            self.logger.error(f"应用中值滤波失败: {str(e)}")
            return None
    
    def enhance_contrast(self, image: np.ndarray, method: str = 'histogram_eq') -> np.ndarray:
        """增强图像对比度
        
        Args:
            image: 输入图像
            method: 增强方法 ('histogram_eq', 'clahe', 'stretch')
        
        Returns:
            增强后的图像
        """
        if image is None:
            return None
        
        try:
            if method == 'histogram_eq':
                # 直方图均衡化
                if len(image.shape) == 2:
                    return cv2.equalizeHist(image)
                else:
                    # 彩色图像
                    yuv = cv2.cvtColor(image, cv2.COLOR_BGR2YUV)
                    yuv[:,:,0] = cv2.equalizeHist(yuv[:,:,0])
                    return cv2.cvtColor(yuv, cv2.COLOR_YUV2BGR)
            
            elif method == 'clahe':
                # 限制对比度自适应直方图均衡化
                clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
                if len(image.shape) == 2:
                    return clahe.apply(image)
                else:
                    # 彩色图像
                    lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
                    lab[:,:,0] = clahe.apply(lab[:,:,0])
                    return cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)
            
            elif method == 'stretch':
                # 线性拉伸
                min_val = np.min(image)
                max_val = np.max(image)
                if max_val > min_val:
                    stretched = ((image - min_val) * 255.0 / (max_val - min_val))
                    return stretched.astype(np.uint8)
                else:
                    return image
            
            else:
                return image
        except Exception as e:
            self.logger.error(f"增强对比度失败: {str(e)}")
            return None
    
    def detect_edges(self, image: np.ndarray, method: str = 'canny', 
                    low_threshold: int = 50, high_threshold: int = 150) -> np.ndarray:
        """边缘检测
        
        Args:
            image: 输入图像
            method: 检测方法 ('canny', 'sobel', 'laplacian')
            low_threshold: 低阈值（Canny用）
            high_threshold: 高阈值（Canny用）
        
        Returns:
            边缘图像
        """
        if image is None:
            return None
        
        try:
            if method == 'canny':
                edges = cv2.Canny(image, low_threshold, high_threshold)
            elif method == 'sobel':
                sobelx = cv2.Sobel(image, cv2.CV_64F, 1, 0, ksize=3)
                sobely = cv2.Sobel(image, cv2.CV_64F, 0, 1, ksize=3)
                edges = np.sqrt(sobelx**2 + sobely**2)
                edges = np.clip(edges, 0, 255).astype(np.uint8)
            elif method == 'laplacian':
                edges = cv2.Laplacian(image, cv2.CV_64F)
                edges = np.absolute(edges)
                edges = np.clip(edges, 0, 255).astype(np.uint8)
            else:
                return image
            
            return edges
        except Exception as e:
            self.logger.error(f"边缘检测失败: {str(e)}")
            return None
    
    def calculate_histogram(self, image: np.ndarray, bins: int = 256, 
                           range_min: int = 0, range_max: int = 65535) -> Tuple[np.ndarray, np.ndarray]:
        """计算直方图
        
        Args:
            image: 输入图像
            bins: 直方图柱子数量
            range_min: 值域最小值
            range_max: 值域最大值
        
        Returns:
            (直方图数据, 边界数组)
        """
        if image is None:
            return np.array([]), np.array([])
        
        try:
            hist, bin_edges = np.histogram(image.flatten(), bins=bins, 
                                          range=(range_min, range_max))
            return hist, bin_edges
        except Exception as e:
            self.logger.error(f"计算直方图失败: {str(e)}")
            return np.array([]), np.array([])
    
    def calculate_percentile_histogram(self, image: np.ndarray, 
                                     percentile_low: float = 3.0,
                                     percentile_high: float = 97.0,
                                     bins: int = 256) -> Dict[str, Any]:
        """计算带百分位过滤的直方图
        
        Args:
            image: 输入图像
            percentile_low: 低百分位
            percentile_high: 高百分位
            bins: 直方图柱子数量
        
        Returns:
            包含直方图和百分位信息的字典
        """
        if image is None:
            return {}
        
        try:
            # 计算百分位
            p_low = np.percentile(image, percentile_low)
            p_high = np.percentile(image, percentile_high)
            
            # 过滤数据
            filtered_data = image[(image >= p_low) & (image <= p_high)]
            
            # 计算直方图
            hist, bin_edges = np.histogram(filtered_data, bins=bins, 
                                         range=(int(p_low), int(p_high)))
            
            # 计算累积分布
            cdf = np.cumsum(hist)
            cdf = cdf / cdf[-1] if cdf[-1] > 0 else cdf
            
            return {
                'histogram': hist,
                'bin_edges': bin_edges,
                'percentile_low': p_low,
                'percentile_high': p_high,
                'cdf': cdf,
                'filtered_count': len(filtered_data),
                'total_count': image.size
            }
        except Exception as e:
            self.logger.error(f"计算百分位直方图失败: {str(e)}")
            return {}
    
    def normalize_image(self, image: np.ndarray, method: str = 'minmax') -> np.ndarray:
        """图像归一化
        
        Args:
            image: 输入图像
            method: 归一化方法 ('minmax', 'zscore', 'l2')
        
        Returns:
            归一化后的图像
        """
        if image is None:
            return None
        
        try:
            if method == 'minmax':
                min_val = np.min(image)
                max_val = np.max(image)
                if max_val > min_val:
                    return (image - min_val) / (max_val - min_val)
                else:
                    return image
            elif method == 'zscore':
                mean = np.mean(image)
                std = np.std(image)
                if std > 0:
                    return (image - mean) / std
                else:
                    return image - mean
            elif method == 'l2':
                norm = np.linalg.norm(image)
                if norm > 0:
                    return image / norm
                else:
                    return image
            else:
                return image
        except Exception as e:
            self.logger.error(f"图像归一化失败: {str(e)}")
            return None
    
    def create_image_pyramid(self, image: np.ndarray, levels: int = 4) -> List[np.ndarray]:
        """创建图像金字塔
        
        Args:
            image: 输入图像
            levels: 金字塔层数
        
        Returns:
            图像金字塔列表（从大到小）
        """
        if image is None:
            return []
        
        try:
            pyramid = [image]
            for i in range(1, levels):
                # 下采样
                if len(pyramid[-1].shape) == 2:
                    small = cv2.pyrDown(pyramid[-1])
                else:
                    # 彩色图像
                    small = cv2.pyrDown(pyramid[-1])
                pyramid.append(small)
            
            return pyramid
        except Exception as e:
            self.logger.error(f"创建图像金字塔失败: {str(e)}")
            return []
    
    def calculate_image_gradients(self, image: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """计算图像梯度
        
        Args:
            image: 输入图像
        
        Returns:
            (x方向梯度, y方向梯度)
        """
        if image is None:
            return None, None
        
        try:
            # 使用Sobel算子
            grad_x = cv2.Sobel(image, cv2.CV_64F, 1, 0, ksize=3)
            grad_y = cv2.Sobel(image, cv2.CV_64F, 0, 1, ksize=3)
            
            return grad_x, grad_y
        except Exception as e:
            self.logger.error(f"计算图像梯度失败: {str(e)}")
            return None, None
    
    def morphological_operations(self, image: np.ndarray, operation: str, 
                                kernel_size: int = 3, iterations: int = 1) -> np.ndarray:
        """形态学操作
        
        Args:
            image: 输入图像
            operation: 操作类型 ('erode', 'dilate', 'open', 'close')
            kernel_size: 核大小
            iterations: 迭代次数
        
        Returns:
            处理后的图像
        """
        if image is None:
            return None
        
        try:
            # 创建核
            kernel = cv2.getStructuringElement(cv2.MORPH_RECT, 
                                              (kernel_size, kernel_size))
            
            if operation == 'erode':
                result = cv2.erode(image, kernel, iterations=iterations)
            elif operation == 'dilate':
                result = cv2.dilate(image, kernel, iterations=iterations)
            elif operation == 'open':
                result = cv2.morphologyEx(image, cv2.MORPH_OPEN, kernel, 
                                         iterations=iterations)
            elif operation == 'close':
                result = cv2.morphologyEx(image, cv2.MORPH_CLOSE, kernel, 
                                         iterations=iterations)
            else:
                return image
            
            return result
        except Exception as e:
            self.logger.error(f"形态学操作失败: {str(e)}")
            return None