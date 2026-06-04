"""
预览生成模块 - 模拟打印效果
"""
import numpy as np
from PIL import Image
from pathlib import Path


# CMYK 墨水颜色（RGB值）
CMYK_COLORS = {
    'C': (0, 174, 239),      # 青色
    'M': (236, 0, 140),      # 洋红色
    'Y': (255, 242, 0),      # 黄色
    'K': (0, 0, 0)           # 黑色
}


def generate_channel_preview(
    halftone_image: Image.Image,
    channel_name: str
) -> Image.Image:
    """
    生成单通道彩色预览
    
    Args:
        halftone_image: 半色调灰度图像
        channel_name: 通道名称 (C/M/Y/K)
    
    Returns:
        彩色预览图像 (RGB)
    """
    # 获取通道颜色
    color = CMYK_COLORS.get(channel_name, (0, 0, 0))
    
    # 转为numpy数组
    gray = np.array(halftone_image, dtype=np.float32) / 255.0
    
    # 反转（网点处为白色，需要显示为墨水颜色）
    ink = 1 - gray
    
    # 创建RGB图像
    height, width = gray.shape
    rgb = np.ones((height, width, 3), dtype=np.float32) * 255
    
    # 应用墨水颜色
    for i, c in enumerate(color):
        # 白色背景减去墨水
        rgb[:, :, i] = rgb[:, :, i] - ink * (255 - c)
    
    # 确保值在有效范围内
    rgb = np.clip(rgb, 0, 255).astype(np.uint8)
    
    return Image.fromarray(rgb, mode='RGB')


def generate_combined_preview(
    halftones: dict[str, Image.Image],
    background_color: tuple[int, int, int] = (255, 255, 255)
) -> Image.Image:
    """
    生成四色叠印模拟预览
    
    Args:
        halftones: {'C': Image, 'M': Image, 'Y': Image, 'K': Image}
        background_color: 背景颜色（模拟纸张）
    
    Returns:
        模拟打印效果的RGB图像
    """
    # 获取尺寸
    first_channel = list(halftones.values())[0]
    width, height = first_channel.size
    
    # 创建背景（白色纸张）
    preview = np.ones((height, width, 3), dtype=np.float32)
    for i, c in enumerate(background_color):
        preview[:, :, i] = c / 255.0
    
    # CMYK 到 RGB 的转换
    # 在半色调中，黑色像素（0）表示有墨水，白色像素（255）表示无墨水
    
    # 按照标准印刷顺序叠加：C → M → Y → K
    for channel_name in ['C', 'M', 'Y', 'K']:
        if channel_name not in halftones:
            continue
        
        halftone = halftones[channel_name]
        
        # 转为numpy数组，归一化
        gray = np.array(halftone, dtype=np.float32) / 255.0
        
        # 墨量：黑色像素(0) = 100%墨量, 白色像素(255) = 0%墨量
        ink_amount = 1 - gray
        
        # CMYK 减色混合
        if channel_name == 'C':
            # Cyan 吸收红光，减少 R 通道
            preview[:, :, 0] = preview[:, :, 0] * (1 - ink_amount)
        elif channel_name == 'M':
            # Magenta 吸收绿光，减少 G 通道
            preview[:, :, 1] = preview[:, :, 1] * (1 - ink_amount)
        elif channel_name == 'Y':
            # Yellow 吸收蓝光，减少 B 通道
            preview[:, :, 2] = preview[:, :, 2] * (1 - ink_amount)
        elif channel_name == 'K':
            # Black 吸收所有光，减少 RGB 所有通道
            preview[:, :, 0] = preview[:, :, 0] * (1 - ink_amount)
            preview[:, :, 1] = preview[:, :, 1] * (1 - ink_amount)
            preview[:, :, 2] = preview[:, :, 2] * (1 - ink_amount)
    
    # 转换为0-255范围
    preview = np.clip(preview * 255, 0, 255).astype(np.uint8)
    
    return Image.fromarray(preview, mode='RGB')


def generate_preview_for_job(job_dir: str) -> dict[str, str]:
    """
    为指定任务生成所有预览图
    
    Args:
        job_dir: 任务目录路径
    
    Returns:
        预览图路径字典
    """
    job_path = Path(job_dir)
    previews = {}
    
    # 加载半色调图像
    halftones = {}
    for channel in ['C', 'M', 'Y', 'K']:
        halftone_path = job_path / f"{channel}_halftone.png"
        if halftone_path.exists():
            halftones[channel] = Image.open(halftone_path).convert('L')
    
    if not halftones:
        raise FileNotFoundError("No halftone images found")
    
    # 生成单通道预览
    for channel_name, halftone in halftones.items():
        preview = generate_channel_preview(halftone, channel_name)
        preview_path = job_path / f"{channel_name}_preview.png"
        preview.save(str(preview_path))
        previews[channel_name] = str(preview_path)
    
    # 生成合成预览
    combined = generate_combined_preview(halftones)
    combined_path = job_path / "combined_preview.png"
    combined.save(str(combined_path))
    previews['combined'] = str(combined_path)
    
    return previews


def create_zoomed_preview(
    halftone_image: Image.Image,
    channel_name: str,
    zoom_factor: int = 4,
    region: tuple[int, int, int, int] = None
) -> Image.Image:
    """
    创建放大的网点预览（用于查看网点细节）
    
    Args:
        halftone_image: 半色调图像
        channel_name: 通道名称
        zoom_factor: 放大倍数
        region: 裁剪区域 (left, top, right, bottom)，None表示中心区域
    
    Returns:
        放大后的预览图
    """
    width, height = halftone_image.size
    
    # 默认取中心区域
    if region is None:
        crop_size = min(width, height) // 4
        left = (width - crop_size) // 2
        top = (height - crop_size) // 2
        region = (left, top, left + crop_size, top + crop_size)
    
    # 裁剪
    cropped = halftone_image.crop(region)
    
    # 放大
    new_size = (cropped.width * zoom_factor, cropped.height * zoom_factor)
    zoomed = cropped.resize(new_size, Image.Resampling.NEAREST)
    
    # 生成彩色预览
    return generate_channel_preview(zoomed, channel_name)
