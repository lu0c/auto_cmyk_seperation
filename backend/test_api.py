"""
API 端到端测试
"""
import pytest
from fastapi.testclient import TestClient
from PIL import Image
import io
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from main import app


@pytest.fixture
def client():
    """创建测试客户端"""
    return TestClient(app)


@pytest.fixture
def sample_image():
    """创建测试图像"""
    # 创建一个彩色渐变测试图像
    import numpy as np
    
    width, height = 200, 200
    image = np.zeros((height, width, 3), dtype=np.uint8)
    
    # 创建彩色渐变
    for y in range(height):
        for x in range(width):
            image[y, x, 0] = int(255 * x / width)  # R
            image[y, x, 1] = int(255 * y / height)  # G
            image[y, x, 2] = 128  # B
    
    pil_image = Image.fromarray(image, mode='RGB')
    
    # 保存到内存
    img_bytes = io.BytesIO()
    pil_image.save(img_bytes, format='JPEG', quality=95)
    img_bytes.seek(0)
    
    return img_bytes


class TestRootEndpoint:
    """根端点测试"""
    
    def test_root(self, client):
        """测试根路径"""
        response = client.get("/")
        
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "CMYK Screen Printing API"
        assert data["version"] == "1.0.0"
        assert "endpoints" in data


class TestUploadEndpoint:
    """上传端点测试"""
    
    def test_upload_success(self, client, sample_image):
        """测试成功上传"""
        response = client.post(
            "/api/upload",
            files={"file": ("test.jpg", sample_image, "image/jpeg")}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "job_id" in data
        assert data["filename"] == "test.jpg"
        assert data["width"] == 200
        assert data["height"] == 200
        assert data["format"] == "JPEG"
    
    def test_upload_invalid_type(self, client):
        """测试无效文件类型"""
        response = client.post(
            "/api/upload",
            files={"file": ("test.txt", b"hello world", "text/plain")}
        )
        
        assert response.status_code == 400
        assert "不支持的文件类型" in response.json()["detail"]


class TestProcessEndpoint:
    """处理端点测试"""
    
    def test_process_success(self, client, sample_image):
        """测试成功处理"""
        # 先上传
        upload_response = client.post(
            "/api/upload",
            files={"file": ("test.jpg", sample_image, "image/jpeg")}
        )
        job_id = upload_response.json()["job_id"]
        
        # 处理
        process_response = client.post(
            "/api/process",
            json={
                "job_id": job_id,
                "dpi": 300,
                "lpi": 45,
                "output_width_cm": 10,
                "output_height_cm": 10,
                "angles": {"C": 105, "M": 75, "Y": 90, "K": 45},
                "shape": "circle",
                "gcr": "medium"
            }
        )
        
        assert process_response.status_code == 200
        data = process_response.json()
        assert data["job_id"] == job_id
        assert data["status"] == "completed"
    
    def test_process_invalid_job(self, client):
        """测试无效任务ID"""
        response = client.post(
            "/api/process",
            json={
                "job_id": "invalid-job-id",
                "dpi": 300,
                "lpi": 45,
                "output_width_cm": 10,
                "output_height_cm": 10,
                "angles": {"C": 105, "M": 75, "Y": 90, "K": 45},
                "shape": "circle",
                "gcr": "medium"
            }
        )
        
        assert response.status_code == 404

    def test_process_can_rerun_completed_job(self, client, sample_image):
        """测试已完成任务允许修改参数后重新处理"""
        upload_response = client.post(
            "/api/upload",
            files={"file": ("test.jpg", sample_image, "image/jpeg")}
        )
        job_id = upload_response.json()["job_id"]

        first_response = client.post(
            "/api/process",
            json={
                "job_id": job_id,
                "dpi": 300,
                "lpi": 45,
                "output_width_cm": 10,
                "output_height_cm": 10,
                "angles": {"C": 105, "M": 75, "Y": 90, "K": 45},
                "shape": "circle",
                "gcr": "medium"
            }
        )
        assert first_response.status_code == 200

        second_response = client.post(
            "/api/process",
            json={
                "job_id": job_id,
                "dpi": 300,
                "lpi": 55,
                "output_width_cm": 12,
                "output_height_cm": 8,
                "angles": {"C": 100, "M": 70, "Y": 85, "K": 40},
                "shape": "ellipse",
                "gcr": "heavy"
            }
        )

        assert second_response.status_code == 200
        data = second_response.json()
        assert data["job_id"] == job_id
        assert data["status"] == "completed"


class TestStatusEndpoint:
    """状态端点测试"""
    
    def test_status_after_process(self, client, sample_image):
        """测试处理后的状态"""
        # 上传
        upload_response = client.post(
            "/api/upload",
            files={"file": ("test.jpg", sample_image, "image/jpeg")}
        )
        job_id = upload_response.json()["job_id"]
        
        # 处理
        client.post(
            "/api/process",
            json={
                "job_id": job_id,
                "dpi": 300,
                "lpi": 45,
                "output_width_cm": 10,
                "output_height_cm": 10,
                "angles": {"C": 105, "M": 75, "Y": 90, "K": 45},
                "shape": "circle",
                "gcr": "medium"
            }
        )
        
        # 查询状态
        status_response = client.get(f"/api/status/{job_id}")
        
        assert status_response.status_code == 200
        data = status_response.json()
        assert data["status"] == "completed"
        assert data["progress"] == 100
        assert "channels" in data
    
    def test_status_invalid_job(self, client):
        """测试无效任务状态"""
        response = client.get("/api/status/invalid-job-id")
        
        assert response.status_code == 404


class TestPreviewEndpoint:
    """预览端点测试"""
    
    def test_preview_combined(self, client, sample_image):
        """测试合成预览"""
        # 上传并处理
        upload_response = client.post(
            "/api/upload",
            files={"file": ("test.jpg", sample_image, "image/jpeg")}
        )
        job_id = upload_response.json()["job_id"]
        
        client.post(
            "/api/process",
            json={
                "job_id": job_id,
                "dpi": 300,
                "lpi": 45,
                "output_width_cm": 10,
                "output_height_cm": 10,
                "angles": {"C": 105, "M": 75, "Y": 90, "K": 45},
                "shape": "circle",
                "gcr": "medium"
            }
        )
        
        # 获取预览
        preview_response = client.get(f"/api/preview/{job_id}?type=combined")
        
        assert preview_response.status_code == 200
        assert preview_response.headers["content-type"] == "image/png"
    
    def test_preview_channel(self, client, sample_image):
        """测试单通道预览"""
        # 上传并处理
        upload_response = client.post(
            "/api/upload",
            files={"file": ("test.jpg", sample_image, "image/jpeg")}
        )
        job_id = upload_response.json()["job_id"]
        
        client.post(
            "/api/process",
            json={
                "job_id": job_id,
                "dpi": 300,
                "lpi": 45,
                "output_width_cm": 10,
                "output_height_cm": 10,
                "angles": {"C": 105, "M": 75, "Y": 90, "K": 45},
                "shape": "circle",
                "gcr": "medium"
            }
        )
        
        # 获取C通道预览
        preview_response = client.get(f"/api/preview/{job_id}?type=C")
        
        assert preview_response.status_code == 200


class TestDownloadEndpoint:
    """下载端点测试"""
    
    def test_download_tiff(self, client, sample_image):
        """测试TIFF下载"""
        # 上传并处理
        upload_response = client.post(
            "/api/upload",
            files={"file": ("test.jpg", sample_image, "image/jpeg")}
        )
        job_id = upload_response.json()["job_id"]
        
        client.post(
            "/api/process",
            json={
                "job_id": job_id,
                "dpi": 300,
                "lpi": 45,
                "output_width_cm": 10,
                "output_height_cm": 10,
                "angles": {"C": 105, "M": 75, "Y": 90, "K": 45},
                "shape": "circle",
                "gcr": "medium"
            }
        )
        
        # 下载C通道TIFF
        download_response = client.get(f"/api/download/{job_id}/C")
        
        assert download_response.status_code == 200
        assert download_response.headers["content-type"] == "image/tiff"
        
        # 验证是1-bit TIFF
        tiff_data = io.BytesIO(download_response.content)
        tiff_image = Image.open(tiff_data)
        assert tiff_image.mode == '1'
    
    def test_download_all_channels(self, client, sample_image):
        """测试下载所有通道"""
        # 上传并处理
        upload_response = client.post(
            "/api/upload",
            files={"file": ("test.jpg", sample_image, "image/jpeg")}
        )
        job_id = upload_response.json()["job_id"]
        
        client.post(
            "/api/process",
            json={
                "job_id": job_id,
                "dpi": 300,
                "lpi": 45,
                "output_width_cm": 10,
                "output_height_cm": 10,
                "angles": {"C": 105, "M": 75, "Y": 90, "K": 45},
                "shape": "circle",
                "gcr": "medium"
            }
        )
        
        # 下载所有通道
        for channel in ['C', 'M', 'Y', 'K']:
            download_response = client.get(f"/api/download/{job_id}/{channel}")
            assert download_response.status_code == 200


class TestE2EWorkflow:
    """完整端到端工作流测试"""
    
    def test_complete_workflow(self, client, sample_image):
        """测试完整工作流程"""
        # 1. 上传图像
        upload_response = client.post(
            "/api/upload",
            files={"file": ("test.jpg", sample_image, "image/jpeg")}
        )
        assert upload_response.status_code == 200
        job_id = upload_response.json()["job_id"]
        
        # 2. 开始处理
        process_response = client.post(
            "/api/process",
            json={
                "job_id": job_id,
                "dpi": 300,
                "lpi": 45,
                "output_width_cm": 10,
                "output_height_cm": 10,
                "angles": {"C": 105, "M": 75, "Y": 90, "K": 45},
                "shape": "circle",
                "gcr": "medium"
            }
        )
        assert process_response.status_code == 200
        
        # 3. 查询状态
        status_response = client.get(f"/api/status/{job_id}")
        assert status_response.status_code == 200
        assert status_response.json()["status"] == "completed"
        
        # 4. 获取预览
        preview_response = client.get(f"/api/preview/{job_id}?type=combined")
        assert preview_response.status_code == 200
        
        # 5. 下载TIFF
        for channel in ['C', 'M', 'Y', 'K']:
            download_response = client.get(f"/api/download/{job_id}/{channel}")
            assert download_response.status_code == 200
            
            # 验证TIFF是1-bit
            tiff_data = io.BytesIO(download_response.content)
            tiff_image = Image.open(tiff_data)
            assert tiff_image.mode == '1'
        
        # 6. 删除任务
        delete_response = client.delete(f"/api/job/{job_id}")
        assert delete_response.status_code == 200


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
