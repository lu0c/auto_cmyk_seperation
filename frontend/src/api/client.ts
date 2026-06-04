/**
 * API 客户端
 */

const API_BASE = '/api';

export interface UploadResponse {
    job_id: string;
    filename: string;
    width: number;
    height: number;
    format: string;
}

export interface ProcessingParams {
    job_id: string;
    dpi: 300 | 400 | 600 | 800;
    lpi: 35 | 45 | 55 | 65;
    output_width_cm: number;
    output_height_cm: number;
    angles: {
        C: number;
        M: number;
        Y: number;
        K: number;
    };
    shape: 'circle' | 'ellipse' | 'square';
    gcr: 'light' | 'medium' | 'heavy';
}

export interface StatusResponse {
    job_id: string;
    status: 'pending' | 'processing' | 'completed' | 'failed';
    progress: number;
    current_step: string;
    error?: string;
    channels?: {
        [key: string]: {
            status: string;
            file?: string;
        };
    };
}

/**
 * 上传图像
 */
export async function uploadImage(file: File): Promise<UploadResponse> {
    const formData = new FormData();
    formData.append('file', file);

    const response = await fetch(`${API_BASE}/upload`, {
        method: 'POST',
        body: formData,
    });

    if (!response.ok) {
        const error = await response.json();
        throw new Error(error.detail || '上传失败');
    }

    return response.json();
}

/**
 * 开始处理
 */
export async function processImage(params: ProcessingParams): Promise<{ job_id: string; status: string }> {
    const response = await fetch(`${API_BASE}/process`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify(params),
    });

    if (!response.ok) {
        const error = await response.json();
        throw new Error(error.detail || '处理失败');
    }

    return response.json();
}

/**
 * 查询状态
 */
export async function getStatus(jobId: string): Promise<StatusResponse> {
    const response = await fetch(`${API_BASE}/status/${jobId}`);

    if (!response.ok) {
        const error = await response.json();
        throw new Error(error.detail || '查询失败');
    }

    return response.json();
}

/**
 * 获取预览图URL
 */
export function getPreviewUrl(jobId: string, type: 'combined' | 'C' | 'M' | 'Y' | 'K'): string {
    return `${API_BASE}/preview/${jobId}?type=${type}`;
}

/**
 * 获取下载URL
 */
export function getDownloadUrl(jobId: string, channel: 'C' | 'M' | 'Y' | 'K'): string {
    return `${API_BASE}/download/${jobId}/${channel}`;
}

/**
 * 下载文件
 */
export async function downloadFile(jobId: string, channel: 'C' | 'M' | 'Y' | 'K'): Promise<void> {
    const url = getDownloadUrl(jobId, channel);
    const link = document.createElement('a');
    link.href = url;
    link.download = `${channel}_halftone.tif`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
}
