"""
数据模型定义
"""
from pydantic import BaseModel, Field
from typing import Literal, Optional
from enum import Enum


class HalftoneShape(str, Enum):
    CIRCLE = "circle"
    ELLIPSE = "ellipse"
    SQUARE = "square"


class GCRStrength(str, Enum):
    LIGHT = "light"
    MEDIUM = "medium"
    HEAVY = "heavy"


class JobStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class CMYKAngles(BaseModel):
    """CMYK 通道角度配置"""
    C: float = Field(default=105.0, ge=0, le=360, description="青色通道角度")
    M: float = Field(default=75.0, ge=0, le=360, description="洋红通道角度")
    Y: float = Field(default=90.0, ge=0, le=360, description="黄色通道角度")
    K: float = Field(default=45.0, ge=0, le=360, description="黑色通道角度")


class ProcessingParams(BaseModel):
    """处理参数"""
    job_id: str
    dpi: Literal[300, 400, 600, 800] = 300
    lpi: Literal[35, 45, 55, 65] = 45
    output_width_cm: float = Field(ge=1, le=200, description="输出宽度(厘米)")
    output_height_cm: float = Field(ge=1, le=200, description="输出高度(厘米)")
    angles: CMYKAngles = Field(default_factory=CMYKAngles)
    shape: HalftoneShape = HalftoneShape.CIRCLE
    gcr: GCRStrength = GCRStrength.MEDIUM


class UploadResponse(BaseModel):
    """上传响应"""
    job_id: str
    filename: str
    width: int
    height: int
    format: str


class ChannelStatus(BaseModel):
    """通道处理状态"""
    status: JobStatus
    file: Optional[str] = None


class StatusResponse(BaseModel):
    """状态查询响应"""
    job_id: str
    status: JobStatus
    progress: int = 0
    current_step: str = ""
    error: Optional[str] = None
    channels: Optional[dict[str, ChannelStatus]] = None


class ProcessResponse(BaseModel):
    """处理响应"""
    job_id: str
    status: JobStatus
