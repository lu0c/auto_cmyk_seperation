"""
使用真实图片测试 CMYK 分色处理
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PIL import Image
from processor import CMYKProcessor
from preview import generate_preview_for_job
from models import ProcessingParams, CMYKAngles, HalftoneShape, GCRStrength

def test_real_image():
    """使用 001620240002.jpg 测试完整流程"""
    
    image_path = "001620240002.jpg"
    
    if not os.path.exists(image_path):
        print(f"❌ 图片文件不存在: {image_path}")
        return
    
    # 加载图片
    print(f"📷 加载图片: {image_path}")
    image = Image.open(image_path)
    print(f"   尺寸: {image.width} x {image.height}")
    print(f"   模式: {image.mode}")
    
    # 创建处理器
    job_id = "test_real_image"
    processor = CMYKProcessor(job_id)
    
    # 创建参数
    params = ProcessingParams(
        job_id=job_id,
        dpi=300,
        lpi=45,
        output_width_cm=20,  # 20cm 宽
        output_height_cm=20,  # 20cm 高
        angles=CMYKAngles(C=105, M=75, Y=90, K=45),
        shape=HalftoneShape.CIRCLE,
        gcr=GCRStrength.MEDIUM
    )
    
    print(f"\n⚙️ 处理参数:")
    print(f"   DPI: {params.dpi}")
    print(f"   LPI: {params.lpi}")
    print(f"   输出尺寸: {params.output_width_cm} x {params.output_height_cm} cm")
    print(f"   网点形状: {params.shape.value}")
    print(f"   GCR: {params.gcr.value}")
    print(f"   角度: C={params.angles.C}°, M={params.angles.M}°, Y={params.angles.Y}°, K={params.angles.K}°")
    
    # 处理图片
    print(f"\n🔄 开始处理...")
    try:
        result = processor.process(image, params)
        print(f"✅ 处理完成!")
        
        # 生成预览
        print(f"\n🎨 生成预览...")
        previews = generate_preview_for_job(result['job_dir'])
        print(f"✅ 预览生成完成!")
        
        # 输出结果
        print(f"\n📁 输出文件:")
        print(f"   目录: {result['job_dir']}")
        
        for channel, info in result['channels'].items():
            print(f"\n   【{channel} 通道】")
            print(f"      半色调: {os.path.basename(info['halftone_path'])}")
            print(f"      TIFF:   {os.path.basename(info['tiff_path'])}")
            
            # 检查TIFF文件
            tiff = Image.open(info['tiff_path'])
            print(f"      格式:   {tiff.mode} ({tiff.format})")
            print(f"      尺寸:   {tiff.width} x {tiff.height}")
            if 'dpi' in tiff.info:
                print(f"      DPI:    {tiff.info['dpi']}")
        
        print(f"\n🖼️ 预览文件:")
        for name, path in previews.items():
            print(f"   {name}: {os.path.basename(path)}")
        
        print(f"\n✅ 测试完成! 请查看 output/{job_id}/ 目录")
        
    except Exception as e:
        print(f"❌ 处理失败: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    test_real_image()
