import os
import base64
from volcengine.visual.VisualService import VisualService

AK = os.environ.get("VOLC_AK", "")
SK = os.environ.get("VOLC_SK", "")

_visual_service = None


def _get_service():
    global _visual_service
    if _visual_service is None:
        _visual_service = VisualService()
        _visual_service.set_ak(AK)
        _visual_service.set_sk(SK)
    return _visual_service


def ocr_image(image_path: str) -> list[str]:
    """调用火山引擎OCR识别图片，返回文本行列表。"""
    with open(image_path, "rb") as f:
        img_data = base64.b64encode(f.read()).decode()

    form = {
        "image_base64": img_data,
        "mode": "default",
    }
    service = _get_service()
    resp = service.ocr_normal(form)

    if resp.get("code") != 10000:
        raise RuntimeError(f"OCR失败: {resp.get('message', '未知错误')}")

    return resp["data"]["line_texts"]
