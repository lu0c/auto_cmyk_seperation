"""
FastAPI 应用入口
"""
import os
import uuid
import shutil
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import FileResponse, Response
from fastapi.middleware.cors import CORSMiddleware
from PIL import Image
import io

from models import (
    ProcessingParams, 
    UploadResponse, 
    StatusResponse, 
    ProcessResponse,
    JobStatus,
    ChannelStatus
)
from processor import CMYKProcessor, TEMP_DIR, OUTPUT_DIR
from preview import generate_preview_for_job


# 创建FastAPI应用
app = FastAPI(
    title="CMYK 网印分色 API",
    description="将RGB图像转换为CMYK半色调分色文件",
    version="1.0.0"
)

# 配置CORS（允许前端跨域访问）
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 生产环境应限制具体域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 任务状态存储（简单版本使用内存存储）
jobs_status: dict[str, dict] = {}


def clear_generated_files(job: dict) -> None:
    """删除任务目录中的旧输出，保留原始上传文件。"""
    original_path = Path(job['original_path'])
    job_dir = original_path.parent

    if not job_dir.exists():
        return

    for path in job_dir.iterdir():
        if path == original_path:
            continue
        if path.is_dir():
            shutil.rmtree(path)
        else:
            path.unlink()


@app.get("/")
async def root():
    """API 根路径"""
    return {
        "name": "CMYK Screen Printing API",
        "version": "1.0.0",
        "endpoints": [
            "POST /api/upload",
            "POST /api/process",
            "GET /api/status/{job_id}",
            "GET /api/preview/{job_id}",
            "GET /api/download/{job_id}/{channel}"
        ]
    }


@app.post("/api/upload", response_model=UploadResponse)
async def upload_image(file: UploadFile = File(...)):
    """
    上传图像
    
    接受 JPEG、PNG、TIFF 格式
    返回 job_id 用于后续操作
    """
    # 验证文件类型
    allowed_types = ['image/jpeg', 'image/png', 'image/tiff']
    if file.content_type not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail=f"不支持的文件类型: {file.content_type}。请上传 JPEG、PNG 或 TIFF 格式。"
        )
    
    # 读取文件内容
    content = await file.read()
    
    # 验证文件大小（最大 50MB）
    if len(content) > 50 * 1024 * 1024:
        raise HTTPException(
            status_code=400,
            detail="文件过大，最大支持 50MB"
        )
    
    # 尝试打开图像
    try:
        image = Image.open(io.BytesIO(content))
    except Exception as e:
        raise HTTPException(
            status_code=400,
            detail=f"无法读取图像: {str(e)}"
        )
    
    # 生成 job_id
    job_id = str(uuid.uuid4())
    
    # 保存原始图像
    job_dir = OUTPUT_DIR / job_id
    job_dir.mkdir(exist_ok=True)
    
    original_path = job_dir / f"original_{file.filename}"
    with open(original_path, 'wb') as f:
        f.write(content)
    
    # 初始化任务状态
    jobs_status[job_id] = {
        'status': JobStatus.PENDING,
        'progress': 0,
        'current_step': 'uploaded',
        'original_path': str(original_path),
        'filename': file.filename,
        'width': image.width,
        'height': image.height,
        'format': image.format
    }
    
    return UploadResponse(
        job_id=job_id,
        filename=file.filename,
        width=image.width,
        height=image.height,
        format=image.format or 'UNKNOWN'
    )


@app.post("/api/process", response_model=ProcessResponse)
async def process_image(params: ProcessingParams):
    """
    开始处理图像
    
    需要先上传图像获取 job_id
    """
    job_id = params.job_id
    
    # 检查任务是否存在
    if job_id not in jobs_status:
        raise HTTPException(
            status_code=404,
            detail=f"任务不存在: {job_id}"
        )
    
    job = jobs_status[job_id]
    
    # 检查是否已经在处理
    if job['status'] == JobStatus.PROCESSING:
        raise HTTPException(
            status_code=400,
            detail="任务正在处理中"
        )
    
    # 清理上次处理结果，允许基于同一原图重复调整参数并重新生成
    clear_generated_files(job)

    # 更新状态
    job['status'] = JobStatus.PROCESSING
    job['progress'] = 10
    job['current_step'] = 'loading_image'
    job.pop('error', None)
    job.pop('channels', None)
    job.pop('previews', None)
    
    try:
        # 加载原始图像
        original_path = job['original_path']
        image = Image.open(original_path)
        
        job['progress'] = 20
        job['current_step'] = 'processing'
        
        # 创建处理器并处理
        processor = CMYKProcessor(job_id)
        result = processor.process(image, params)
        
        job['progress'] = 80
        job['current_step'] = 'generating_preview'
        
        # 生成预览
        previews = generate_preview_for_job(result['job_dir'])
        
        # 更新任务状态
        job['status'] = JobStatus.COMPLETED
        job['progress'] = 100
        job['current_step'] = 'done'
        job['channels'] = {}
        
        for channel in ['C', 'M', 'Y', 'K']:
            if channel in result['channels']:
                job['channels'][channel] = {
                    'status': JobStatus.COMPLETED,
                    'tiff_path': result['channels'][channel]['tiff_path'],
                    'halftone_path': result['channels'][channel]['halftone_path']
                }
        
        job['previews'] = previews
        
        return ProcessResponse(
            job_id=job_id,
            status=JobStatus.COMPLETED
        )
        
    except Exception as e:
        job['status'] = JobStatus.FAILED
        job['error'] = str(e)
        raise HTTPException(
            status_code=500,
            detail=f"处理失败: {str(e)}"
        )


@app.get("/api/status/{job_id}", response_model=StatusResponse)
async def get_status(job_id: str):
    """
    查询任务状态
    """
    if job_id not in jobs_status:
        raise HTTPException(
            status_code=404,
            detail=f"任务不存在: {job_id}"
        )
    
    job = jobs_status[job_id]
    
    channels = None
    if 'channels' in job:
        channels = {}
        for ch, info in job['channels'].items():
            channels[ch] = ChannelStatus(
                status=info['status'],
                file=Path(info['tiff_path']).name if 'tiff_path' in info else None
            )
    
    return StatusResponse(
        job_id=job_id,
        status=job['status'],
        progress=job.get('progress', 0),
        current_step=job.get('current_step', ''),
        error=job.get('error'),
        channels=channels
    )


@app.get("/api/preview/{job_id}")
async def get_preview(job_id: str, type: str = None, channels: str = None):
    """
    获取预览图
    
    Args:
        job_id: 任务ID
        type: 预览类型 (combined, C, M, Y, K) - 兼容旧参数
        channels: 通道组合 (如 "CMYK", "CM", "CK" 等) - 新参数
    """
    if job_id not in jobs_status:
        raise HTTPException(
            status_code=404,
            detail=f"任务不存在: {job_id}"
        )
    
    job = jobs_status[job_id]
    
    if job['status'] != JobStatus.COMPLETED:
        raise HTTPException(
            status_code=400,
            detail="任务未完成，无法获取预览"
        )
    
    # 处理通道组合参数
    if channels:
        # 新参数：支持任意通道组合
        channels = channels.upper()
        valid_channels = set('CMYK')
        requested = set(channels)
        
        if not requested.issubset(valid_channels):
            raise HTTPException(
                status_code=400,
                detail=f"无效的通道: {channels}. 有效值: C, M, Y, K"
            )
        
        if len(requested) == 0:
            raise HTTPException(
                status_code=400,
                detail="至少需要选择一个通道"
            )
        
        # 如果是全部通道，返回预生成的combined
        if requested == valid_channels:
            preview_path = job.get('previews', {}).get('combined')
            if preview_path and os.path.exists(preview_path):
                return FileResponse(
                    preview_path,
                    media_type="image/png",
                    filename="combined_preview.png"
                )
        
        # 如果是单个通道，返回预生成的单通道预览
        if len(requested) == 1:
            ch = list(requested)[0]
            preview_path = job.get('previews', {}).get(ch)
            if preview_path and os.path.exists(preview_path):
                return FileResponse(
                    preview_path,
                    media_type="image/png",
                    filename=f"{ch}_preview.png"
                )
        
        # 动态生成通道组合预览
        from preview import generate_combined_preview
        import numpy as np
        from PIL import Image as PILImage
        
        job_dir = OUTPUT_DIR / job_id
        halftones = {}
        
        for ch in requested:
            halftone_path = job_dir / f"{ch}_halftone.png"
            if halftone_path.exists():
                halftones[ch] = PILImage.open(halftone_path).convert('L')
        
        if not halftones:
            raise HTTPException(
                status_code=404,
                detail="半色调文件不存在"
            )
        
        # 生成组合预览
        combined = generate_combined_preview(halftones)
        
        # 保存到内存并返回
        import io
        img_buffer = io.BytesIO()
        combined.save(img_buffer, format='PNG')
        img_buffer.seek(0)
        
        channel_str = ''.join(sorted(requested))
        return Response(
            content=img_buffer.getvalue(),
            media_type="image/png",
            headers={
                "Content-Disposition": f"inline; filename={channel_str}_preview.png"
            }
        )
    
    # 兼容旧参数
    if type is None:
        type = "combined"
    
    previews = job.get('previews', {})
    
    if type not in previews:
        raise HTTPException(
            status_code=404,
            detail=f"预览类型不存在: {type}"
        )
    
    preview_path = previews[type]
    
    if not os.path.exists(preview_path):
        raise HTTPException(
            status_code=404,
            detail="预览文件不存在"
        )
    
    return FileResponse(
        preview_path,
        media_type="image/png",
        filename=f"{type}_preview.png"
    )


@app.get("/api/download/{job_id}/{channel}")
async def download_tiff(job_id: str, channel: str):
    """
    下载TIFF文件
    
    Args:
        job_id: 任务ID
        channel: 通道名称 (C, M, Y, K)
    """
    if job_id not in jobs_status:
        raise HTTPException(
            status_code=404,
            detail=f"任务不存在: {job_id}"
        )
    
    job = jobs_status[job_id]
    
    if job['status'] != JobStatus.COMPLETED:
        raise HTTPException(
            status_code=400,
            detail="任务未完成，无法下载"
        )
    
    channel = channel.upper()
    if channel not in ['C', 'M', 'Y', 'K']:
        raise HTTPException(
            status_code=400,
            detail=f"无效的通道名称: {channel}"
        )
    
    channels = job.get('channels', {})
    if channel not in channels:
        raise HTTPException(
            status_code=404,
            detail=f"通道 {channel} 不存在"
        )
    
    tiff_path = channels[channel]['tiff_path']
    
    if not os.path.exists(tiff_path):
        raise HTTPException(
            status_code=404,
            detail="TIFF文件不存在"
        )
    
    return FileResponse(
        tiff_path,
        media_type="image/tiff",
        filename=Path(tiff_path).name
    )


@app.delete("/api/job/{job_id}")
async def delete_job(job_id: str):
    """
    删除任务及其所有文件
    """
    if job_id not in jobs_status:
        raise HTTPException(
            status_code=404,
            detail=f"任务不存在: {job_id}"
        )
    
    # 删除文件
    job_dir = OUTPUT_DIR / job_id
    if job_dir.exists():
        shutil.rmtree(job_dir)
    
    # 删除状态
    del jobs_status[job_id]
    
    return {"message": f"任务 {job_id} 已删除"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
