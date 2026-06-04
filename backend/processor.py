"""
核心图像处理器
"""
import os
import uuid
from pathlib import Path
from typing import Optional
import numpy as np
from PIL import Image, ImageCms

from models import ProcessingParams, GCRStrength
from halftone import apply_halftone, convert_to_1bit


# 临时文件目录
TEMP_DIR = Path(__file__).parent / "temp"
OUTPUT_DIR = Path(__file__).parent / "output"

# 确保目录存在
TEMP_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)


class CMYKProcessor:
    """CMYK 分色处理器"""
    
    def __init__(self, job_id: str):
        self.job_id = job_id
        self.job_dir = OUTPUT_DIR / job_id
        self.job_dir.mkdir(exist_ok=True)
    
    def validate_image(self, image: Image.Image) -> tuple[bool, str]:
        """
        验证图像
        
        Args:
            image: PIL Image
        
        Returns:
            (是否有效, 错误信息)
        """
        # 检查尺寸
        width, height = image.size
        if width < 100 or height < 100:
            return False, f"图像太小: {width}×{height}（最小 100×100）"
        
        if width > 10000 or height > 10000:
            return False, f"图像太大: {width}×{height}（最大 10000×10000）"
        
        # 检查颜色模式
        if image.mode not in ['RGB', 'RGBA', 'L', 'CMYK']:
            return False, f"不支持的颜色模式: {image.mode}"
        
        return True, ""
    
    def prepare_image(self, image: Image.Image) -> Image.Image:
        """
        准备图像（转为RGB）
        
        Args:
            image: 原始图像
        
        Returns:
            RGB模式图像
        """
        if image.mode == 'RGBA':
            # 移除Alpha通道，使用白色背景
            background = Image.new('RGB', image.size, (255, 255, 255))
            background.paste(image, mask=image.split()[3])
            return background
        elif image.mode == 'L':
            # 灰度转RGB
            return image.convert('RGB')
        elif image.mode == 'CMYK':
            # CMYK转RGB
            return image.convert('RGB')
        elif image.mode == 'RGB':
            return image
        else:
            return image.convert('RGB')
    
    def resize_image(
        self, 
        image: Image.Image, 
        width_cm: float, 
        height_cm: float, 
        dpi: int
    ) -> Image.Image:
        """
        调整图像尺寸
        
        Args:
            image: 原始图像
            width_cm: 输出宽度（厘米）
            height_cm: 输出高度（厘米）
            dpi: 分辨率
        
        Returns:
            调整后的图像
        """
        # 计算目标像素尺寸
        # 1英寸 = 2.54厘米
        target_width = int((width_cm / 2.54) * dpi)
        target_height = int((height_cm / 2.54) * dpi)
        
        # 使用高质量重采样
        resized = image.resize((target_width, target_height), Image.Resampling.LANCZOS)
        
        return resized
    
    def rgb_to_cmyk(self, image: Image.Image) -> Image.Image:
        """
        RGB转CMYK
        
        Args:
            image: RGB图像
        
        Returns:
            CMYK图像
        
        注意：简化版本，不使用ICC配置文件
        实际生产中应该使用ICC配置文件进行准确的色彩转换
        """
        # 尝试使用ICC配置文件
        icc_path = Path(__file__).parent / "icc_profiles" / "CoatedFOGRA39.icc"
        
        if icc_path.exists():
            try:
                # 使用ICC配置文件转换
                input_profile = ImageCms.createProfile('sRGB')
                output_profile = ImageCms.ImageCmsProfile(str(icc_path))
                
                cmyk_image = ImageCms.profileToProfile(
                    image,
                    input_profile,
                    output_profile,
                    outputMode='CMYK',
                    renderingIntent=ImageCms.Intent.RELATIVE_COLORIMETRIC
                )
                return cmyk_image
            except Exception as e:
                print(f"ICC转换失败，使用默认转换: {e}")
        
        # 默认转换（无ICC配置文件）
        return image.convert('CMYK')
    
    def apply_gcr(
        self, 
        cmyk_image: Image.Image, 
        strength: GCRStrength = GCRStrength.MEDIUM
    ) -> Image.Image:
        """
        应用GCR（灰色成分替代）
        
        Args:
            cmyk_image: CMYK图像
            strength: GCR强度
        
        Returns:
            应用GCR后的CMYK图像
        """
        # GCR强度映射
        gcr_map = {
            GCRStrength.LIGHT: 0.3,
            GCRStrength.MEDIUM: 0.5,
            GCRStrength.HEAVY: 0.8
        }
        gcr_factor = gcr_map.get(strength, 0.5)
        
        # 转为numpy数组
        cmyk_array = np.array(cmyk_image, dtype=np.float32)
        
        # 提取通道
        C = cmyk_array[:, :, 0]
        M = cmyk_array[:, :, 1]
        Y = cmyk_array[:, :, 2]
        K = cmyk_array[:, :, 3]
        
        # 计算灰色成分（CMY中的最小值）
        gray = np.minimum(np.minimum(C, M), Y)
        
        # 应用GCR
        gray_to_remove = gray * gcr_factor
        
        # 更新通道
        C = np.maximum(C - gray_to_remove, 0)
        M = np.maximum(M - gray_to_remove, 0)
        Y = np.maximum(Y - gray_to_remove, 0)
        K = np.minimum(K + gray_to_remove, 255)
        
        # 重新组合
        cmyk_array[:, :, 0] = C
        cmyk_array[:, :, 1] = M
        cmyk_array[:, :, 2] = Y
        cmyk_array[:, :, 3] = K
        
        # 转回PIL Image
        return Image.fromarray(np.uint8(cmyk_array), mode='CMYK')
    
    def separate_channels(self, cmyk_image: Image.Image) -> dict[str, Image.Image]:
        """
        分离CMYK通道
        
        Args:
            cmyk_image: CMYK图像
        
        Returns:
            通道字典 {'C': Image, 'M': Image, 'Y': Image, 'K': Image}
        """
        channels = cmyk_image.split()
        
        return {
            'C': channels[0],  # Cyan
            'M': channels[1],  # Magenta
            'Y': channels[2],  # Yellow
            'K': channels[3]   # Black
        }
    
    def process_channel(
        self,
        channel_image: Image.Image,
        channel_name: str,
        lpi: int,
        angle: float,
        dpi: int,
        shape: str
    ) -> tuple[Image.Image, Image.Image]:
        """
        处理单个通道
        
        Args:
            channel_image: 通道灰度图像
            channel_name: 通道名称
            lpi: 网线数
            angle: 网点角度
            dpi: 分辨率
            shape: 网点形状
        
        Returns:
            (半色调图像, 1-bit位图)
        """
        # 应用半色调
        halftone_img = apply_halftone(channel_image, lpi, angle, dpi, shape)
        
        # 转为1-bit
        bitmap = convert_to_1bit(halftone_img)
        
        return halftone_img, bitmap
    
    def export_tiff(
        self,
        bitmap: Image.Image,
        channel_name: str,
        dpi: int,
        lpi: int,
        angle: float
    ) -> str:
        """
        导出TIFF文件
        
        Args:
            bitmap: 1-bit位图
            channel_name: 通道名称
            dpi: 分辨率
            lpi: 网线数
            angle: 角度
        
        Returns:
            输出文件路径
        """
        filename = f"{channel_name}_halftone_{lpi}lpi_{angle}deg.tif"
        output_path = self.job_dir / filename
        
        # 设置元数据
        description = f"Channel: {channel_name}, LPI: {lpi}, Angle: {angle}°, DPI: {dpi}"
        
        # 保存TIFF
        bitmap.save(
            str(output_path),
            format='TIFF',
            compression='tiff_lzw',
            dpi=(dpi, dpi),
            description=description
        )
        
        return str(output_path)
    
    def process(self, image: Image.Image, params: ProcessingParams) -> dict:
        """
        完整处理流程
        
        Args:
            image: 原始图像
            params: 处理参数
        
        Returns:
            处理结果
        """
        # 1. 验证
        valid, error = self.validate_image(image)
        if not valid:
            raise ValueError(error)
        
        # 2. 准备图像
        image = self.prepare_image(image)
        
        # 3. 调整尺寸
        image = self.resize_image(
            image, 
            params.output_width_cm, 
            params.output_height_cm, 
            params.dpi
        )
        
        # 4. RGB转CMYK
        cmyk_image = self.rgb_to_cmyk(image)
        
        # 5. 应用GCR
        cmyk_image = self.apply_gcr(cmyk_image, params.gcr)
        
        # 6. 分离通道
        channels = self.separate_channels(cmyk_image)
        
        # 7. 处理每个通道并导出
        angles = {
            'C': params.angles.C,
            'M': params.angles.M,
            'Y': params.angles.Y,
            'K': params.angles.K
        }
        
        results = {}
        halftones = {}
        
        for channel_name, channel_img in channels.items():
            # 处理通道
            halftone_img, bitmap = self.process_channel(
                channel_img,
                channel_name,
                params.lpi,
                angles[channel_name],
                params.dpi,
                params.shape.value
            )
            
            # 保存半色调图像（用于预览）
            halftone_path = self.job_dir / f"{channel_name}_halftone.png"
            halftone_img.save(str(halftone_path))
            halftones[channel_name] = halftone_img
            
            # 导出TIFF
            tiff_path = self.export_tiff(
                bitmap,
                channel_name,
                params.dpi,
                params.lpi,
                angles[channel_name]
            )
            
            results[channel_name] = {
                'halftone_path': str(halftone_path),
                'tiff_path': tiff_path
            }
        
        # 保存原始CMYK图像（用于预览）
        cmyk_rgb = cmyk_image.convert('RGB')
        cmyk_rgb.save(str(self.job_dir / "cmyk_preview.png"))
        
        return {
            'channels': results,
            'halftones': halftones,
            'job_dir': str(self.job_dir)
        }
