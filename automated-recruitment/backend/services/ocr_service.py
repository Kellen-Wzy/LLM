"""OCR 服务 - 火山引擎 API"""

import base64
from openai import OpenAI
from config import OCR_API_KEY, OCR_BASE_URL, OCR_ENDPOINT_ID


class OCRService:
    """OCR 识别服务 - 使用火山引擎端点"""

    def __init__(self):
        self.client = OpenAI(
            api_key=OCR_API_KEY,
            base_url=OCR_BASE_URL,
        )
        # 使用配置的端点 ID
        self.model = OCR_ENDPOINT_ID

    def recognize_text(self, image_data: bytes) -> str:
        """
        识别图片中的文字

        Args:
            image_data: 图片二进制数据

        Returns:
            识别出的文字
        """
        # 将图片转为 base64
        image_base64 = base64.b64encode(image_data).decode()

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "text",
                                "text": "请完整识别这张图片中的所有文字内容，保持原始排版结构，输出为纯文本。"
                            },
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/png;base64,{image_base64}"
                                }
                            }
                        ]
                    }
                ],
                max_tokens=4096
            )
            return response.choices[0].message.content
        except Exception as e:
            raise RuntimeError(f"OCR 识别失败: {str(e)}")

    def recognize_file(self, file_path: str) -> str:
        """
        识别图片文件中的文字

        Args:
            file_path: 图片文件路径

        Returns:
            识别出的文字
        """
        with open(file_path, "rb") as f:
            image_data = f.read()
        return self.recognize_text(image_data)


# 全局 OCR 服务实例
ocr_service = OCRService()
