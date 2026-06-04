import { useEffect, useState, useMemo, type CSSProperties, type FC } from 'react';

interface PreviewPanelProps {
    jobId?: string;
    isCompleted: boolean;
    version: number;
}

type Channel = 'C' | 'M' | 'Y' | 'K';

const CHANNELS: { id: Channel; label: string; color: string; className: string }[] = [
    { id: 'C', label: 'Cyan', color: '#00adef', className: 'cyan' },
    { id: 'M', label: 'Magenta', color: '#ec008c', className: 'magenta' },
    { id: 'Y', label: 'Yellow', color: '#fff200', className: 'yellow' },
    { id: 'K', label: 'Black', color: '#231f20', className: 'black' },
];

export const PreviewPanel: FC<PreviewPanelProps> = ({
    jobId,
    isCompleted,
    version,
}) => {
    // 选中的通道（多选）
    const [selectedChannels, setSelectedChannels] = useState<Set<Channel>>(
        new Set(['C', 'M', 'Y', 'K'])
    );
    const [imageError, setImageError] = useState(false);
    const [imageKey, setImageKey] = useState(0); // 用于强制刷新图片

    useEffect(() => {
        if (isCompleted) {
            setImageError(false);
            setImageKey((prev) => prev + 1);
        }
    }, [isCompleted, jobId, version]);

    // 切换通道选择
    const toggleChannel = (channel: Channel) => {
        const newSelection = new Set(selectedChannels);
        if (newSelection.has(channel)) {
            // 至少保留一个通道
            if (newSelection.size > 1) {
                newSelection.delete(channel);
            }
        } else {
            newSelection.add(channel);
        }
        setSelectedChannels(newSelection);
        setImageError(false);
        setImageKey(prev => prev + 1);
    };

    // 全选/取消全选
    const selectAll = () => {
        setSelectedChannels(new Set(['C', 'M', 'Y', 'K']));
        setImageError(false);
        setImageKey(prev => prev + 1);
    };

    // 生成预览URL（带通道参数）
    const previewUrl = useMemo(() => {
        if (!jobId) return '';
        const channels = Array.from(selectedChannels).sort().join('');
        return `/api/preview/${jobId}?channels=${channels}&_t=${imageKey}`;
    }, [jobId, selectedChannels, imageKey]);

    // 判断是否全选
    const isAllSelected = selectedChannels.size === 4;

    // 获取当前选择的描述
    const selectionLabel = useMemo(() => {
        if (selectedChannels.size === 4) return '全部通道';
        if (selectedChannels.size === 1) {
            const ch = Array.from(selectedChannels)[0];
            return CHANNELS.find(c => c.id === ch)?.label || ch;
        }
        return Array.from(selectedChannels).sort().join(' + ');
    }, [selectedChannels]);

    return (
        <div className="preview-container">
            <h2 className="card-title">预览 - 模拟打印效果</h2>

            {/* 通道选择器 */}
            <div className="channel-selector">
                {/* 全选按钮 */}
                <button
                    className={`channel-btn all ${isAllSelected ? 'active' : ''}`}
                    onClick={selectAll}
                    disabled={!isCompleted}
                    title="显示所有通道"
                >
                    全部
                </button>

                {/* 各通道按钮 */}
                {CHANNELS.map((channel) => (
                    <button
                        key={channel.id}
                        className={`channel-btn ${channel.className} ${selectedChannels.has(channel.id) ? 'active' : ''}`}
                        onClick={() => toggleChannel(channel.id)}
                        disabled={!isCompleted}
                        title={`${selectedChannels.has(channel.id) ? '隐藏' : '显示'} ${channel.label}`}
                        style={{
                            '--channel-color': channel.color
                        } as CSSProperties}
                    >
                        {channel.id}
                    </button>
                ))}
            </div>

            {/* 当前选择提示 */}
            {isCompleted && (
                <div className="selection-indicator">
                    当前显示: <strong>{selectionLabel}</strong>
                </div>
            )}

            {/* 预览图片 */}
            <div className="preview-image-container">
                {isCompleted && jobId && !imageError ? (
                    <img
                        key={imageKey}
                        src={previewUrl}
                        alt={`${selectionLabel} preview`}
                        className="preview-image"
                        onError={() => setImageError(true)}
                    />
                ) : (
                    <div className="preview-placeholder">
                        <div className="preview-placeholder-icon">🖼️</div>
                        <p>
                            {isCompleted && imageError
                                ? '预览加载失败'
                                : '处理完成后将显示预览'}
                        </p>
                    </div>
                )}
            </div>

            {isCompleted && (
                <p style={{
                    fontSize: '0.85rem',
                    color: 'var(--color-text-muted)',
                    marginTop: '1rem',
                    textAlign: 'center'
                }}>
                    💡 点击通道按钮切换显示/隐藏，支持任意组合预览
                </p>
            )}
        </div>
    );
};

export default PreviewPanel;
