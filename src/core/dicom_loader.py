import pydicom
import numpy as np
from typing import Tuple, Dict, Optional, Any
import logging


class DicomLoader:
    """16位DICOM图像加载器"""
    
    def __init__(self):
        self.current_image = None
        self.current_metadata = None
        self.logger = logging.getLogger(__name__)
    
    def load_dicom(self, file_path: str) -> Tuple[np.ndarray, Dict]:
        """加载DICOM文件并返回图像数据和元数据"""
        try:
            self.logger.info(f"正在加载DICOM文件: {file_path}")
            ds = pydicom.dcmread(file_path)
            
            # 验证16位图像
            if not self._validate_16bit(ds):
                raise ValueError("不支持非16位DICOM图像")
            
            # 获取像素数据
            pixel_array = ds.pixel_array.astype(np.uint16)
            
            # 应用重置斜率和截距（如果存在）
            if hasattr(ds, 'RescaleSlope') and hasattr(ds, 'RescaleIntercept'):
                pixel_array = pixel_array * float(ds.RescaleSlope) + float(ds.RescaleIntercept)
                pixel_array = np.clip(pixel_array, 0, 65535).astype(np.uint16)
            
            # 提取元数据
            metadata = {
                'filename': file_path,
                'rows': int(ds.Rows),
                'columns': int(ds.Columns),
                'bits_stored': int(ds.BitsStored),
                'bits_allocated': int(getattr(ds, 'BitsAllocated', 16)),
                'high_bit': int(getattr(ds, 'HighBit', 15)),
                'pixel_representation': int(getattr(ds, 'PixelRepresentation', 0)),
                'window_center': getattr(ds, 'WindowCenter', None),
                'window_width': getattr(ds, 'WindowWidth', None),
                'rescale_slope': float(getattr(ds, 'RescaleSlope', 1.0)),
                'rescale_intercept': float(getattr(ds, 'RescaleIntercept', 0.0)),
                'samples_per_pixel': int(getattr(ds, 'SamplesPerPixel', 1)),
                'photometric_interpretation': str(getattr(ds, 'PhotometricInterpretation', 'MONOCHROME2')),
                'modality': str(getattr(ds, 'Modality', 'CT')),
                'patient_id': str(getattr(ds, 'PatientID', '')),
                'study_date': str(getattr(ds, 'StudyDate', '')),
                'series_description': str(getattr(ds, 'SeriesDescription', ''))
            }
            
            self.current_image = pixel_array
            self.current_metadata = metadata
            
            self.logger.info(f"成功加载DICOM图像: {metadata['rows']}x{metadata['columns']}")
            return pixel_array, metadata
            
        except Exception as e:
            self.logger.error(f"加载DICOM文件失败: {str(e)}")
            raise Exception(f"加载DICOM文件失败: {str(e)}")
    
    def _validate_16bit(self, dataset) -> bool:
        """验证是否为16位DICOM图像"""
        try:
            # 检查位数存储
            if hasattr(dataset, 'BitsStored') and dataset.BitsStored != 16:
                return False
            
            # 检查像素数据类型
            if hasattr(dataset, 'PixelData'):
                pixel_array = dataset.pixel_array
                if pixel_array.dtype != np.uint16:
                    return False
            
            return True
        except Exception as e:
            self.logger.error(f"验证16位图像失败: {str(e)}")
            return False
    
    def get_image_stats(self, image: np.ndarray) -> Dict[str, float]:
        """获取图像统计信息"""
        if image is None:
            return {}
        
        flat_image = image.flatten()
        
        # 计算百分位数
        p1, p5, p25, p50, p75, p95, p99 = np.percentile(flat_image, [1, 5, 25, 50, 75, 95, 99])
        
        stats = {
            'min': float(np.min(image)),
            'max': float(np.max(image)),
            'mean': float(np.mean(image)),
            'std': float(np.std(image)),
            'median': float(np.median(image)),
            'p1': float(p1),
            'p5': float(p5),
            'p25': float(p25),
            'p50': float(p50),
            'p75': float(p75),
            'p95': float(p95),
            'p99': float(p99),
            'pixel_count': int(image.size),
            'dynamic_range': float(np.max(image) - np.min(image))
        }
        
        return stats
    
    def get_optimal_window_level(self, image: np.ndarray, method: str = 'percentile') -> Tuple[float, float]:
        """获取最优窗宽窗位"""
        if image is None:
            return 400.0, 1000.0
        
        if method == 'percentile':
            # 使用1%和99%百分位
            p1, p99 = np.percentile(image, [1, 99])
            window = p99 - p1
            level = (p99 + p1) / 2
        elif method == 'minmax':
            # 使用最小最大值
            window = np.max(image) - np.min(image)
            level = (np.max(image) + np.min(image)) / 2
        else:  # default
            window = 400.0
            level = 1000.0
        
        return float(window), float(level)
    
    def get_pixel_value_at_position(self, image: np.ndarray, x: int, y: int) -> Optional[int]:
        """获取指定位置的像素值"""
        if image is None:
            return None
        
        try:
            if 0 <= y < image.shape[0] and 0 <= x < image.shape[1]:
                return int(image[y, x])
            return None
        except Exception:
            return None
    
    def get_roi_stats(self, image: np.ndarray, x1: int, y1: int, x2: int, y2: int) -> Dict[str, Any]:
        """获取感兴趣区域(ROI)的统计信息"""
        if image is None:
            return {}
        
        try:
            # 确保坐标在有效范围内
            x1, x2 = min(x1, x2), max(x1, x2)
            y1, y2 = min(y1, y2), max(y1, y2)
            
            x1 = max(0, x1)
            y1 = max(0, y1)
            x2 = min(image.shape[1] - 1, x2)
            y2 = min(image.shape[0] - 1, y2)
            
            roi = image[y1:y2+1, x1:x2+1]
            
            if roi.size == 0:
                return {}
            
            stats = self.get_image_stats(roi)
            stats.update({
                'roi_x1': x1,
                'roi_y1': y1,
                'roi_x2': x2,
                'roi_y2': y2,
                'roi_width': x2 - x1 + 1,
                'roi_height': y2 - y1 + 1,
                'roi_area': roi.size
            })
            
            return stats
        except Exception as e:
            self.logger.error(f"获取ROI统计信息失败: {str(e)}")
            return {}
    
    def is_valid_dicom(self, file_path: str) -> bool:
        """检查文件是否为有效的DICOM文件"""
        try:
            pydicom.dcmread(file_path, stop_before_pixels=True)
            return True
        except Exception:
            return False
    
    def get_dicom_info(self, file_path: str) -> Dict[str, Any]:
        """获取DICOM文件基本信息（不加载像素数据）"""
        try:
            ds = pydicom.dcmread(file_path, stop_before_pixels=True)
            
            info = {
                'filename': file_path,
                'rows': int(getattr(ds, 'Rows', 0)),
                'columns': int(getattr(ds, 'Columns', 0)),
                'bits_stored': int(getattr(ds, 'BitsStored', 0)),
                'modality': str(getattr(ds, 'Modality', '')),
                'patient_id': str(getattr(ds, 'PatientID', '')),
                'study_date': str(getattr(ds, 'StudyDate', '')),
                'series_description': str(getattr(ds, 'SeriesDescription', '')),
                'instance_number': str(getattr(ds, 'InstanceNumber', '')),
                'image_position': str(getattr(ds, 'ImagePositionPatient', '')),
                'image_orientation': str(getattr(ds, 'ImageOrientationPatient', '')),
                'pixel_spacing': str(getattr(ds, 'PixelSpacing', '')),
                'slice_thickness': str(getattr(ds, 'SliceThickness', ''))
            }
            
            return info
        except Exception as e:
            self.logger.error(f"获取DICOM信息失败: {str(e)}")
            return {}