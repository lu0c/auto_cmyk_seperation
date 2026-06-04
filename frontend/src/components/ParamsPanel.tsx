import React from 'react';
import { ProcessingParams } from '../api/client';

interface ParamsPanelProps {
    params: ProcessingParams;
    onChange: (params: ProcessingParams) => void;
    disabled?: boolean;
}

const DPI_OPTIONS = [300, 400, 600, 800] as const;
const LPI_OPTIONS = [35, 45, 55, 65] as const;
const SHAPE_OPTIONS = [
    { value: 'circle', label: '圆形' },
    { value: 'ellipse', label: '椭圆形' },
    { value: 'square', label: '方形' },
] as const;
const GCR_OPTIONS = [
    { value: 'light', label: '轻度 (20-30%)' },
    { value: 'medium', label: '中度 (40-60%)' },
    { value: 'heavy', label: '重度 (70-100%)' },
] as const;

// LPI 对应的推荐网版目数
const MESH_RECOMMENDATIONS: Record<number, string> = {
    35: '120-150 目',
    45: '150-200 目',
    55: '200-250 目',
    65: '250-300 目',
};

export const ParamsPanel: React.FC<ParamsPanelProps> = ({
    params,
    onChange,
    disabled = false,
}) => {
    const updateParam = <K extends keyof ProcessingParams>(
        key: K,
        value: ProcessingParams[K]
    ) => {
        onChange({ ...params, [key]: value });
    };

    const updateAngle = (channel: 'C' | 'M' | 'Y' | 'K', value: number) => {
        onChange({
            ...params,
            angles: { ...params.angles, [channel]: value },
        });
    };

    return (
        <div className="card">
            <h2 className="card-title">参数配置</h2>

            {/* DPI 和 LPI */}
            <div className="form-row">
                <div className="form-group">
                    <label className="form-label">分辨率 (DPI)</label>
                    <select
                        className="form-select"
                        value={params.dpi}
                        onChange={(e) => updateParam('dpi', Number(e.target.value) as typeof params.dpi)}
                        disabled={disabled}
                    >
                        {DPI_OPTIONS.map((dpi) => (
                            <option key={dpi} value={dpi}>
                                {dpi} DPI
                            </option>
                        ))}
                    </select>
                </div>

                <div className="form-group">
                    <label className="form-label">网线数 (LPI)</label>
                    <select
                        className="form-select"
                        value={params.lpi}
                        onChange={(e) => updateParam('lpi', Number(e.target.value) as typeof params.lpi)}
                        disabled={disabled}
                    >
                        {LPI_OPTIONS.map((lpi) => (
                            <option key={lpi} value={lpi}>
                                {lpi} LPI
                            </option>
                        ))}
                    </select>
                    <small style={{ color: 'var(--color-text-muted)', fontSize: '0.8rem' }}>
                        推荐网版：{MESH_RECOMMENDATIONS[params.lpi]}
                    </small>
                </div>
            </div>

            {/* 输出尺寸 */}
            <div className="form-row">
                <div className="form-group">
                    <label className="form-label">宽度 (cm)</label>
                    <input
                        type="number"
                        className="form-input"
                        value={params.output_width_cm}
                        onChange={(e) => updateParam('output_width_cm', Number(e.target.value))}
                        min={1}
                        max={200}
                        step={0.1}
                        disabled={disabled}
                    />
                </div>

                <div className="form-group">
                    <label className="form-label">高度 (cm)</label>
                    <input
                        type="number"
                        className="form-input"
                        value={params.output_height_cm}
                        onChange={(e) => updateParam('output_height_cm', Number(e.target.value))}
                        min={1}
                        max={200}
                        step={0.1}
                        disabled={disabled}
                    />
                </div>
            </div>

            {/* 网点形状和 GCR */}
            <div className="form-row">
                <div className="form-group">
                    <label className="form-label">网点形状</label>
                    <select
                        className="form-select"
                        value={params.shape}
                        onChange={(e) => updateParam('shape', e.target.value as typeof params.shape)}
                        disabled={disabled}
                    >
                        {SHAPE_OPTIONS.map((opt) => (
                            <option key={opt.value} value={opt.value}>
                                {opt.label}
                            </option>
                        ))}
                    </select>
                </div>

                <div className="form-group">
                    <label className="form-label">GCR 强度</label>
                    <select
                        className="form-select"
                        value={params.gcr}
                        onChange={(e) => updateParam('gcr', e.target.value as typeof params.gcr)}
                        disabled={disabled}
                    >
                        {GCR_OPTIONS.map((opt) => (
                            <option key={opt.value} value={opt.value}>
                                {opt.label}
                            </option>
                        ))}
                    </select>
                </div>
            </div>

            {/* CMYK 角度 */}
            <div className="form-group">
                <label className="form-label">CMYK 网点角度</label>
                <div className="angle-inputs">
                    {(['C', 'M', 'Y', 'K'] as const).map((channel) => (
                        <div key={channel} className="angle-input-group">
                            <span
                                className={`angle-label ${channel === 'C' ? 'cyan' :
                                        channel === 'M' ? 'magenta' :
                                            channel === 'Y' ? 'yellow' : 'black'
                                    }`}
                            >
                                {channel}
                            </span>
                            <input
                                type="number"
                                className="angle-input"
                                value={params.angles[channel]}
                                onChange={(e) => updateAngle(channel, Number(e.target.value))}
                                min={0}
                                max={360}
                                step={1}
                                disabled={disabled}
                            />
                        </div>
                    ))}
                </div>
                <small style={{ color: 'var(--color-text-muted)', fontSize: '0.75rem', marginTop: '0.5rem', display: 'block' }}>
                    标准角度：C=105°, M=75°, Y=90°, K=45° (避免摩尔纹)
                </small>
            </div>
        </div>
    );
};

export default ParamsPanel;
