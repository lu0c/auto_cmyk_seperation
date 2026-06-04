/**
 * API 客户端
 */

const API_BASE = '/api';

async function parseApiResponse<T>(response: Response, fallbackMessage: string): Promise<T> {
    const raw = await response.text();
    const data = raw ? JSON.parse(raw) : null;

    if (!response.ok) {
        const detail =
            data &&
            typeof data === 'object' &&
            'detail' in data &&
            typeof data.detail === 'string'
                ? data.detail
                : `${fallbackMessage} (HTTP ${response.status})`;
        throw new Error(detail);
    }

    if (!raw) {
        throw new Error(`${fallbackMessage}：服务器返回了空响应`);
    }

    return data as T;
}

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
    try {
        const response = await fetch(`${API_BASE}/upload`, {
            method: 'POST',
            body: formData,
        });
        return await parseApiResponse<UploadResponse>(response, '上传失败');
    } catch (error) {
        if (error instanceof Error) {
            if (error.name === 'SyntaxError') {
                throw new Error('上传失败：服务器返回了无法解析的数据');
            }
            throw error;
        }
        throw new Error('上传失败');
    }
}

/**
 * 开始处理
 */
export async function processImage(params: ProcessingParams): Promise<{ job_id: string; status: string }> {
    try {
        const response = await fetch(`${API_BASE}/process`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(params),
        });
        return await parseApiResponse<{ job_id: string; status: string }>(response, '处理失败');
    } catch (error) {
        if (error instanceof Error) {
            if (error.name === 'SyntaxError') {
                throw new Error('处理失败：服务器返回了无法解析的数据');
            }
            throw error;
        }
        throw new Error('处理失败');
    }
}

/**
 * 查询状态
 */
export async function getStatus(jobId: string): Promise<StatusResponse> {
    try {
        const response = await fetch(`${API_BASE}/status/${jobId}`);
        return await parseApiResponse<StatusResponse>(response, '查询失败');
    } catch (error) {
        if (error instanceof Error) {
            if (error.name === 'SyntaxError') {
                throw new Error('查询失败：服务器返回了无法解析的数据');
            }
            throw error;
        }
        throw new Error('查询失败');
    }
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
