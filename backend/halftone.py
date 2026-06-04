"""
半色调网点生成算法 - 正确的 Screen Angle 实现

Screen Angle (网屏角度) 是指网点网格的方向角，
而不是旋转整张图片。图片保持原来的方向不动，
只是在生成网点时，把"点阵网格"旋转到指定角度。
"""
import numpy as np
from PIL import Image
from typing import Literal
import math


def apply_halftone(
    grayscale_image: Image.Image,
    lpi: int,
    angle: float,
    dpi: int = 300,
    shape: Literal["circle", "ellipse", "square"] = "circle"
) -> Image.Image:
    """
    应用半色调网点处理（正确的 Screen Angle 实现）
    
    Args:
        grayscale_image: 灰度图像 (PIL Image, mode='L')
        lpi: 网线数 (Lines Per Inch)
        angle: 网屏角度 (Screen Angle, 度) - 网点网格的方向，不是图像旋转
        dpi: 分辨率 (Dots Per Inch)
        shape: 网点形状
    
    Returns:
        半色调处理后的灰度图像（图像边界保持不变）
    
    原理:
    1. 对于每个像素位置(x, y)，计算它在旋转后的网格坐标系中的位置
    2. 根据网格坐标确定该像素属于哪个网点单元
    3. 根据原图灰度值和像素在单元中的位置决定是黑还是白
    """
    # 转换为numpy数组
    img_array = np.array(grayscale_image, dtype=np.float32) / 255.0
    height, width = img_array.shape
    
    # 计算网点周期（像素）
    cell_size = dpi / lpi
    
    # 将角度转换为弧度
    angle_rad = math.radians(angle)
    cos_a = math.cos(angle_rad)
    sin_a = math.sin(angle_rad)
    
    # 创建输出图像
    output = np.zeros_like(img_array)
    
    # 创建像素坐标网格
    y_coords, x_coords = np.mgrid[0:height, 0:width]
    
    # 将坐标旋转到网屏坐标系（网格方向）
    # 这是关键：我们旋转坐标系，而不是旋转图像
    x_rotated = x_coords * cos_a + y_coords * sin_a
    y_rotated = -x_coords * sin_a + y_coords * cos_a
    
    # 计算每个像素在网格单元中的位置（0-1范围）
    x_in_cell = (x_rotated % cell_size) / cell_size
    y_in_cell = (y_rotated % cell_size) / cell_size
    
    # 计算到单元中心的距离（用于生成网点）
    # 中心点是 (0.5, 0.5)
    dx = x_in_cell - 0.5
    dy = y_in_cell - 0.5
    
    if shape == "circle":
        # 圆形网点：基于欧几里得距离
        # 距离越小（越靠近中心），越容易是黑色
        distance = np.sqrt(dx**2 + dy**2)
        # 最大距离是 sqrt(0.5^2 + 0.5^2) ≈ 0.707
        # 归一化到 0-1
        normalized_dist = distance / 0.707
        
    elif shape == "ellipse":
        # 椭圆形网点：x方向压缩
        distance = np.sqrt((dx * 1.5)**2 + dy**2)
        normalized_dist = distance / 0.707
        
    elif shape == "square":
        # 方形网点：基于切比雪夫距离
        distance = np.maximum(np.abs(dx), np.abs(dy))
        normalized_dist = distance / 0.5
    
    else:
        raise ValueError(f"不支持的网点形状: {shape}")
    
    # 根据灰度值确定网点大小
    # 
    # ⚠️ 重要：PIL CMYK 通道中，高值(255) = 高墨量，低值(0) = 无墨
    # 所以我们不需要反转：高灰度值 → 大网点 → 更多黑色像素
    #
    # 当 normalized_dist < threshold 时，像素为黑（有墨水）
    # threshold = gray_value / 255 (灰度值直接作为阈值)
    # 灰度值高 → 阈值高 → 更多像素满足条件 → 更大的网点
    threshold = img_array  # 直接使用，不反转
    
    # 生成半色调图像
    # 如果距离 < 阈值，则该像素在网点内（黑色）
    # 否则在网点外（白色）
    output = np.where(normalized_dist < threshold, 0, 255)
    
    # 转回PIL Image
    return Image.fromarray(output.astype(np.uint8), mode='L')


def convert_to_1bit(halftone_image: Image.Image, threshold: int = 128) -> Image.Image:
    """
    将半色调图像转换为1-bit位图
    
    Args:
        halftone_image: 半色调灰度图像
        threshold: 二值化阈值 (0-255)
    
    Returns:
        1-bit位图 (mode='1')
    """
    # 使用阈值二值化
    # 灰度 < threshold → 黑色 (0)
    # 灰度 >= threshold → 白色 (255)
    bitmap = halftone_image.point(lambda x: 0 if x < threshold else 255, '1')
    
    return bitmap


# 保留旧函数以兼容
def create_dot_template(size: int, shape: Literal["circle", "ellipse", "square"]) -> np.ndarray:
    """
    创建网点模板（保留用于测试）
    """
    center = size / 2
    y, x = np.ogrid[:size, :size]
    
    x_dist = (x - center) / center
    y_dist = (y - center) / center
    
    if shape == "circle":
        distance = np.sqrt(x_dist**2 + y_dist**2)
        template = 1 - np.clip(distance, 0, 1)
    elif shape == "ellipse":
        distance = np.sqrt((x_dist * 0.7)**2 + y_dist**2)
        template = 1 - np.clip(distance, 0, 1)
    elif shape == "square":
        distance = np.maximum(np.abs(x_dist), np.abs(y_dist))
        template = 1 - np.clip(distance, 0, 1)
    else:
        raise ValueError(f"不支持的网点形状: {shape}")
    
    return template
