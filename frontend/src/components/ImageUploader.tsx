import { useCallback, useRef, useState, type ChangeEvent, type DragEvent, type FC } from 'react';

interface ImageUploaderProps {
    onUpload: (file: File) => void;
    previewUrl?: string;
    disabled?: boolean;
}

export const ImageUploader: FC<ImageUploaderProps> = ({
    onUpload,
    previewUrl,
    disabled = false,
}) => {
    const [isDragOver, setIsDragOver] = useState(false);
    const inputRef = useRef<HTMLInputElement>(null);

    const handleDragOver = useCallback((e: DragEvent) => {
        e.preventDefault();
        if (!disabled) {
            setIsDragOver(true);
        }
    }, [disabled]);

    const handleDragLeave = useCallback((e: DragEvent) => {
        e.preventDefault();
        setIsDragOver(false);
    }, []);

    const handleDrop = useCallback((e: DragEvent) => {
        e.preventDefault();
        setIsDragOver(false);

        if (disabled) return;

        const file = e.dataTransfer.files[0];
        if (file && file.type.startsWith('image/')) {
            onUpload(file);
        }
    }, [disabled, onUpload]);

    const handleClick = useCallback(() => {
        if (!disabled) {
            inputRef.current?.click();
        }
    }, [disabled]);

    const handleFileChange = useCallback((e: ChangeEvent<HTMLInputElement>) => {
        const file = e.target.files?.[0];
        if (file) {
            onUpload(file);
        }
    }, [onUpload]);

    return (
        <div
            className={`upload-zone ${isDragOver ? 'dragover' : ''}`}
            onClick={handleClick}
            onDragOver={handleDragOver}
            onDragLeave={handleDragLeave}
            onDrop={handleDrop}
            style={{ opacity: disabled ? 0.6 : 1, cursor: disabled ? 'not-allowed' : 'pointer' }}
        >
            <input
                ref={inputRef}
                type="file"
                accept="image/jpeg,image/png,image/tiff"
                onChange={handleFileChange}
                style={{ display: 'none' }}
                disabled={disabled}
            />

            {previewUrl ? (
                <>
                    <img src={previewUrl} alt="Preview" className="upload-preview" />
                    <p className="upload-hint" style={{ marginTop: '1rem' }}>
                        点击重新上传
                    </p>
                </>
            ) : (
                <>
                    <div className="upload-icon">📷</div>
                    <p className="upload-text">拖拽图像到这里，或点击选择文件</p>
                    <p className="upload-hint">支持 JPEG、PNG、TIFF 格式，最大 50MB</p>
                </>
            )}
        </div>
    );
};

export default ImageUploader;
