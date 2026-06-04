import type { FC } from 'react';
import { downloadFile } from '../api/client';

interface DownloadPanelProps {
    jobId?: string;
    isCompleted: boolean;
}

const CHANNELS = [
    { name: 'C', label: 'Cyan (青色)', className: 'cyan' },
    { name: 'M', label: 'Magenta (洋红)', className: 'magenta' },
    { name: 'Y', label: 'Yellow (黄色)', className: 'yellow' },
    { name: 'K', label: 'Black (黑色)', className: 'black' },
] as const;

export const DownloadPanel: FC<DownloadPanelProps> = ({
    jobId,
    isCompleted,
}) => {
    const handleDownload = (channel: 'C' | 'M' | 'Y' | 'K') => {
        if (jobId) {
            downloadFile(jobId, channel);
        }
    };

    const handleDownloadAll = () => {
        if (jobId) {
            CHANNELS.forEach((ch) => {
                setTimeout(() => downloadFile(jobId, ch.name), 100 * CHANNELS.indexOf(ch as typeof CHANNELS[number]));
            });
        }
    };

    if (!isCompleted) {
        return null;
    }

    return (
        <div className="card" style={{ marginTop: '1.5rem' }}>
            <h2 className="card-title">下载 TIFF 文件</h2>

            <div className="download-grid">
                {CHANNELS.map((channel) => (
                    <div key={channel.name} className="download-item">
                        <div className={`download-color ${channel.className}`}>
                            {channel.name}
                        </div>
                        <div className="download-info">
                            <div className="download-name">{channel.label}</div>
                            <div className="download-size">1-bit TIFF</div>
                        </div>
                        <button
                            className="download-btn"
                            onClick={() => handleDownload(channel.name)}
                            title={`下载 ${channel.label}`}
                        >
                            ⬇️
                        </button>
                    </div>
                ))}
            </div>

            <button
                className="btn btn-primary btn-full"
                onClick={handleDownloadAll}
                style={{ marginTop: '1rem' }}
            >
                📦 下载全部 (4个文件)
            </button>

            <p style={{
                fontSize: '0.8rem',
                color: 'var(--color-text-muted)',
                marginTop: '1rem',
                textAlign: 'center'
            }}>
                文件格式：1-bit TIFF (LZW压缩)，可直接用于出菲林
            </p>
        </div>
    );
};

export default DownloadPanel;
