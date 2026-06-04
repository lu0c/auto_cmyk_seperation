"""
后端单元测试
"""
import pytest
import numpy as np
from PIL import Image
import sys
import os

# 添加backend目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from halftone import create_dot_template, apply_halftone, convert_to_1bit
from processor import CMYKProcessor
from models import ProcessingParams, CMYKAngles, HalftoneShape, GCRStrength


class TestHalftone:
    """半色调算法测试"""
    
    def test_create_dot_template_circle(self):
        """测试圆形网点模板"""
        template = create_dot_template(10, "circle")
        
        assert template.shape == (10, 10)
        assert template.min() >= 0
        assert template.max() <= 1
        # 中心点应该是最大值
        assert template[5, 5] == template.max()
    
    def test_create_dot_template_square(self):
        """测试方形网点模板"""
        template = create_dot_template(10, "square")
        
        assert template.shape == (10, 10)
        assert template.min() >= 0
        assert template.max() <= 1
    
    def test_create_dot_template_ellipse(self):
        """测试椭圆形网点模板"""
        template = create_dot_template(10, "ellipse")
        
        assert template.shape == (10, 10)
        assert template.min() >= 0
        assert template.max() <= 1
    
    def test_apply_halftone_basic(self):
        """测试基本半色调处理"""
        # 创建一个灰度渐变图像
        gradient = np.linspace(0, 255, 100).reshape(10, 10).astype(np.uint8)
        gray_image = Image.fromarray(gradient, mode='L')
        
        result = apply_halftone(gray_image, lpi=45, angle=0, dpi=300, shape="circle")
        
        assert result.mode == 'L'
        assert result.size == gray_image.size
    
    def test_apply_halftone_with_angle(self):
        """测试带角度的半色调处理"""
        gray_image = Image.new('L', (100, 100), 128)
        
        result = apply_halftone(gray_image, lpi=45, angle=45, dpi=300, shape="circle")
        
        assert result.mode == 'L'
        assert result.size == gray_image.size
    
    def test_convert_to_1bit(self):
        """测试1-bit转换"""
        # 创建灰度图像
        gray_image = Image.new('L', (100, 100), 128)
        
        bitmap = convert_to_1bit(gray_image)
        
        assert bitmap.mode == '1'
        assert bitmap.size == gray_image.size
    
    def test_convert_to_1bit_threshold(self):
        """测试1-bit转换阈值"""
        # 创建一半黑一半白的图像
        array = np.zeros((100, 100), dtype=np.uint8)
        array[:, 50:] = 255
        gray_image = Image.fromarray(array, mode='L')
        
        bitmap = convert_to_1bit(gray_image, threshold=128)
        
        bitmap_array = np.array(bitmap)
        # 左边应该是黑色，右边是白色
        assert bitmap_array[:, :50].sum() == 0 or bitmap_array[:, :50].mean() < 0.5
        assert bitmap_array[:, 50:].mean() > 0.5


class TestProcessor:
    """处理器测试"""
    
    def test_processor_init(self):
        """测试处理器初始化"""
        processor = CMYKProcessor("test_job_001")
        
        assert processor.job_id == "test_job_001"
        assert processor.job_dir.exists()
        
        # 清理
        import shutil
        shutil.rmtree(processor.job_dir)
    
    def test_validate_image_valid(self):
        """测试有效图像验证"""
        processor = CMYKProcessor("test_job_002")
        image = Image.new('RGB', (500, 500), (255, 0, 0))
        
        valid, error = processor.validate_image(image)
        
        assert valid is True
        assert error == ""
        
        # 清理
        import shutil
        shutil.rmtree(processor.job_dir)
    
    def test_validate_image_too_small(self):
        """测试图像太小"""
        processor = CMYKProcessor("test_job_003")
        image = Image.new('RGB', (50, 50), (255, 0, 0))
        
        valid, error = processor.validate_image(image)
        
        assert valid is False
        assert "太小" in error
        
        # 清理
        import shutil
        shutil.rmtree(processor.job_dir)
    
    def test_prepare_image_rgba(self):
        """测试RGBA转RGB"""
        processor = CMYKProcessor("test_job_004")
        rgba_image = Image.new('RGBA', (100, 100), (255, 0, 0, 128))
        
        rgb_image = processor.prepare_image(rgba_image)
        
        assert rgb_image.mode == 'RGB'
        
        # 清理
        import shutil
        shutil.rmtree(processor.job_dir)
    
    def test_resize_image(self):
        """测试图像缩放"""
        processor = CMYKProcessor("test_job_005")
        image = Image.new('RGB', (1000, 1000), (255, 0, 0))
        
        # 21cm x 29.7cm at 300 DPI
        resized = processor.resize_image(image, 21, 29.7, 300)
        
        expected_width = int((21 / 2.54) * 300)
        expected_height = int((29.7 / 2.54) * 300)
        
        assert resized.size == (expected_width, expected_height)
        
        # 清理
        import shutil
        shutil.rmtree(processor.job_dir)
    
    def test_rgb_to_cmyk(self):
        """测试RGB转CMYK"""
        processor = CMYKProcessor("test_job_006")
        rgb_image = Image.new('RGB', (100, 100), (255, 0, 0))
        
        cmyk_image = processor.rgb_to_cmyk(rgb_image)
        
        assert cmyk_image.mode == 'CMYK'
        assert cmyk_image.size == rgb_image.size
        
        # 清理
        import shutil
        shutil.rmtree(processor.job_dir)
    
    def test_separate_channels(self):
        """测试通道分离"""
        processor = CMYKProcessor("test_job_007")
        cmyk_image = Image.new('CMYK', (100, 100), (50, 100, 150, 200))
        
        channels = processor.separate_channels(cmyk_image)
        
        assert len(channels) == 4
        assert 'C' in channels
        assert 'M' in channels
        assert 'Y' in channels
        assert 'K' in channels
        
        for name, channel in channels.items():
            assert channel.mode == 'L'
            assert channel.size == cmyk_image.size
        
        # 清理
        import shutil
        shutil.rmtree(processor.job_dir)


class TestModels:
    """数据模型测试"""
    
    def test_processing_params_defaults(self):
        """测试默认参数"""
        params = ProcessingParams(
            job_id="test",
            output_width_cm=21,
            output_height_cm=29.7
        )
        
        assert params.dpi == 300
        assert params.lpi == 45
        assert params.shape == HalftoneShape.CIRCLE
        assert params.gcr == GCRStrength.MEDIUM
    
    def test_cmyk_angles_defaults(self):
        """测试默认角度"""
        angles = CMYKAngles()
        
        assert angles.C == 105.0
        assert angles.M == 75.0
        assert angles.Y == 90.0
        assert angles.K == 45.0
    
    def test_processing_params_custom(self):
        """测试自定义参数"""
        params = ProcessingParams(
            job_id="test",
            dpi=600,
            lpi=55,
            output_width_cm=30,
            output_height_cm=40,
            angles=CMYKAngles(C=100, M=70, Y=85, K=40),
            shape=HalftoneShape.ELLIPSE,
            gcr=GCRStrength.HEAVY
        )
        
        assert params.dpi == 600
        assert params.lpi == 55
        assert params.angles.C == 100
        assert params.shape == HalftoneShape.ELLIPSE
        assert params.gcr == GCRStrength.HEAVY


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
