import { useState, useCallback } from 'react';
import {
    uploadImage,
    processImage,
    getStatus,
    ProcessingParams,
    UploadResponse,
    StatusResponse,
} from './api/client';
import ImageUploader from './components/ImageUploader';
import ParamsPanel from './components/ParamsPanel';
import PreviewPanel from './components/PreviewPanel';
import DownloadPanel from './components/DownloadPanel';

// 默认参数
const DEFAULT_PARAMS: Omit<ProcessingParams, 'job_id'> = {
    dpi: 300,
    lpi: 45,
    output_width_cm: 21,
    output_height_cm: 29.7,
    angles: { C: 105, M: 75, Y: 90, K: 45 },
    shape: 'circle',
    gcr: 'medium',
};

type Status = 'idle' | 'uploading' | 'uploaded' | 'processing' | 'completed' | 'error';

function App() {
    // 状态
    const [status, setStatus] = useState<Status>('idle');
    const [jobId, setJobId] = useState<string | undefined>();
    const [uploadInfo, setUploadInfo] = useState<UploadResponse | null>(null);
    const [previewUrl, setPreviewUrl] = useState<string | undefined>();
    const [params, setParams] = useState<Omit<ProcessingParams, 'job_id'>>(DEFAULT_PARAMS);
    const [progress, setProgress] = useState(0);
    const [progressText, setProgressText] = useState('');
    const [error, setError] = useState<string | null>(null);
    const [previewVersion, setPreviewVersion] = useState(0);

    // 处理上传
    const handleUpload = useCallback(async (file: File) => {
        setStatus('uploading');
        setError(null);

        try {
            // 创建本地预览
            const localPreview = URL.createObjectURL(file);
            setPreviewUrl(localPreview);

            // 上传到服务器
            const response = await uploadImage(file);
            setJobId(response.job_id);
            setUploadInfo(response);
            setStatus('uploaded');

            // 根据原图尺寸设置默认输出尺寸（保持宽高比）
            const aspectRatio = response.width / response.height;
            if (aspectRatio > 1) {
                // 横向图片
                setParams((prev) => ({
                    ...prev,
                    output_width_cm: 30,
                    output_height_cm: Math.round(30 / aspectRatio * 10) / 10,
                }));
            } else {
                // 纵向图片
                setParams((prev) => ({
                    ...prev,
                    output_height_cm: 30,
                    output_width_cm: Math.round(30 * aspectRatio * 10) / 10,
                }));
            }
        } catch (err) {
            setError(err instanceof Error ? err.message : '上传失败');
            setStatus('error');
        }
    }, []);

    // 轮询状态
    const pollStatus = useCallback(async (jobId: string) => {
        const poll = async () => {
            try {
                const statusResponse: StatusResponse = await getStatus(jobId);
                setProgress(statusResponse.progress);
                setProgressText(statusResponse.current_step);

                if (statusResponse.status === 'completed') {
                    setStatus('completed');
                    return;
                } else if (statusResponse.status === 'failed') {
                    setError(statusResponse.error || '处理失败');
                    setStatus('error');
                    return;
                }

                // 继续轮询
                setTimeout(poll, 500);
            } catch (err) {
                setError(err instanceof Error ? err.message : '查询状态失败');
                setStatus('error');
            }
        };

        poll();
    }, []);

    // 开始处理
    const handleProcess = useCallback(async () => {
        if (!jobId) return;

        setStatus('processing');
        setProgress(0);
        setError(null);

        try {
            await processImage({
                job_id: jobId,
                ...params,
            });

            setPreviewVersion((prev) => prev + 1);

            // 开始轮询状态
            pollStatus(jobId);
        } catch (err) {
            setError(err instanceof Error ? err.message : '处理失败');
            setStatus('error');
        }
    }, [jobId, params, pollStatus]);

    // 重置
    const handleReset = useCallback(() => {
        setStatus('idle');
        setJobId(undefined);
        setUploadInfo(null);
        setPreviewUrl(undefined);
        setParams(DEFAULT_PARAMS);
        setProgress(0);
        setProgressText('');
        setError(null);
        setPreviewVersion(0);
    }, []);

    // 根据状态获取按钮文本
    const getButtonText = () => {
        switch (status) {
            case 'uploading':
                return '正在上传...';
            case 'processing':
                return '正在处理...';
            case 'completed':
                return '重新生成';
            default:
                return '开始分色处理';
        }
    };

    // 进度文本映射
    const getStepText = (step: string) => {
        const stepMap: Record<string, string> = {
            loading_image: '加载图像',
            processing: 'RGB→CMYK 转换',
            generating_preview: '生成预览',
            done: '完成',
        };
        return stepMap[step] || step;
    };

    return (
        <div className="app-container">
            {/* 头部 */}
            <header className="app-header">
                <h1 className="app-title">CMYK 网印分色工具</h1>
                <p className="app-subtitle">将 RGB 图像转换为 CMYK 半色调分色文件，用于丝网印刷</p>
            </header>

            {/* 主布局 */}
            <main className="main-layout">
                {/* 左侧面板 */}
                <aside>
                    {/* 上传区域 */}
                    <div className="card" style={{ marginBottom: '1.5rem' }}>
                        <h2 className="card-title">上传图像</h2>
                        <ImageUploader
                            onUpload={handleUpload}
                            previewUrl={previewUrl}
                            disabled={status === 'uploading' || status === 'processing'}
                        />
                        {uploadInfo && (
                            <div style={{ marginTop: '1rem', fontSize: '0.85rem', color: 'var(--color-text-secondary)' }}>
                                <p>📏 尺寸: {uploadInfo.width} × {uploadInfo.height} px</p>
                                <p>📁 格式: {uploadInfo.format}</p>
                            </div>
                        )}
                    </div>

                    {/* 参数面板 */}
                        <ParamsPanel
                            params={{ job_id: jobId || '', ...params }}
                            onChange={(newParams) => {
                                const { job_id, ...rest } = newParams;
                                setParams(rest);
                            }}
                            disabled={status === 'processing'}
                        />

                    {/* 处理按钮 */}
                        <button
                            className="btn btn-primary btn-full"
                            onClick={handleProcess}
                            disabled={!jobId || status === 'uploading' || status === 'processing'}
                            style={{ marginTop: '1.5rem' }}
                        >
                            {getButtonText()}
                    </button>

                    {/* 进度条 */}
                    {status === 'processing' && (
                        <div style={{ marginTop: '1rem' }}>
                            <div className="progress-bar">
                                <div className="progress-fill" style={{ width: `${progress}%` }} />
                            </div>
                            <div className="progress-text">
                                <span>{getStepText(progressText)}</span>
                                <span>{progress}%</span>
                            </div>
                        </div>
                    )}

                    {/* 错误提示 */}
                    {error && (
                        <div
                            style={{
                                marginTop: '1rem',
                                padding: '1rem',
                                background: 'rgba(239, 68, 68, 0.1)',
                                border: '1px solid rgba(239, 68, 68, 0.3)',
                                borderRadius: 'var(--radius-md)',
                                color: 'var(--color-error)',
                            }}
                        >
                            ⚠️ {error}
                        </div>
                    )}

                    {/* 重置按钮 */}
                    {status === 'completed' && (
                        <button
                            className="btn btn-outline btn-full"
                            onClick={handleReset}
                            style={{ marginTop: '1rem' }}
                        >
                            🔄 处理新图像
                        </button>
                    )}
                </aside>

                {/* 右侧预览区 */}
                <div>
                    <PreviewPanel
                        jobId={jobId}
                        isCompleted={status === 'completed'}
                        version={previewVersion}
                    />
                    <DownloadPanel
                        jobId={jobId}
                        isCompleted={status === 'completed'}
                    />
                </div>
            </main>

            {/* 页脚 */}
            <footer style={{ textAlign: 'center', marginTop: '3rem', color: 'var(--color-text-muted)', fontSize: '0.85rem' }}>
                <p>💡 提示: 输出的 1-bit TIFF 文件可直接用于出菲林和晒网</p>
                <p style={{ marginTop: '0.5rem' }}>标准CMYK角度: C=105°, M=75°, Y=90°, K=45°</p>
            </footer>
        </div>
    );
}

export default App;
