"""LLM 服务 - MiMo API 调用封装"""

import json
import httpx
from openai import OpenAI
from typing import Optional
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from config import MIMO_API_KEY, MIMO_BASE_URL, MIMO_MODEL, LLM_REQUEST_TIMEOUT, LLM_MAX_RETRIES


class LLMService:
    """LLM 服务封装"""

    def __init__(self):
        self.api_key = MIMO_API_KEY
        self.base_url = MIMO_BASE_URL.rstrip('/')
        self.model = MIMO_MODEL
        self.timeout = LLM_REQUEST_TIMEOUT
        # 使用 OpenAI SDK
        self.client = OpenAI(
            api_key=self.api_key,
            base_url=self.base_url,
        )

    def _call_api_sync(self, messages: list, temperature: float = 0.1, max_tokens: int = 4096) -> str:
        """同步调用 MiMo API"""
        response = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens
        )
        return response.choices[0].message.content

    async def _call_api(self, messages: list, temperature: float = 0.1, max_tokens: int = 4096) -> str:
        """调用 MiMo API（使用同步客户端在异步环境中运行）"""
        import asyncio
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, self._call_api_sync, messages, temperature, max_tokens)

    def _extract_json(self, content: str) -> dict:
        """从响应中提取 JSON，支持多种格式"""
        import re

        # 1. 尝试直接解析
        try:
            return json.loads(content.strip())
        except json.JSONDecodeError:
            pass

        # 2. 尝试提取 ```json ... ``` 代码块
        json_match = re.search(r'```json\s*([\s\S]*?)\s*```', content)
        if json_match:
            try:
                return json.loads(json_match.group(1).strip())
            except json.JSONDecodeError:
                pass

        # 3. 尝试提取 ``` ... ``` 代码块
        code_match = re.search(r'```\s*([\s\S]*?)\s*```', content)
        if code_match:
            try:
                return json.loads(code_match.group(1).strip())
            except json.JSONDecodeError:
                pass

        # 4. 尝试找到第一个 { 和最后一个 } 之间的内容
        first_brace = content.find('{')
        last_brace = content.rfind('}')
        if first_brace != -1 and last_brace != -1 and last_brace > first_brace:
            json_str = content[first_brace:last_brace + 1]
            try:
                return json.loads(json_str)
            except json.JSONDecodeError:
                pass

        # 5. 尝试找到第一个 [ 和最后一个 ] 之间的内容（数组格式）
        first_bracket = content.find('[')
        last_bracket = content.rfind(']')
        if first_bracket != -1 and last_bracket != -1 and last_bracket > first_bracket:
            json_str = content[first_bracket:last_bracket + 1]
            try:
                return json.loads(json_str)
            except json.JSONDecodeError:
                pass

        raise ValueError(f"无法从响应中提取 JSON: {content[:200]}...")

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
        retry=retry_if_exception_type((httpx.TimeoutException, json.JSONDecodeError, ValueError))
    )
    async def extract_resume_info(self, resume_text: str) -> dict:
        """
        结构化提取简历信息

        Args:
            resume_text: 简历原始文本

        Returns:
            结构化的简历信息
        """
        from prompts.extraction_prompt import EXTRACTION_PROMPT

        prompt = EXTRACTION_PROMPT.format(resume_text=resume_text)

        messages = [
            {"role": "system", "content": "你是专业的简历解析助手，只输出JSON格式。"},
            {"role": "user", "content": prompt}
        ]

        content = await self._call_api(messages, temperature=0.1, max_tokens=4096)
        print(f"[LLM Extract] Response length: {len(content)}, Preview: {content[:300]}...")
        return self._extract_json(content)

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
        retry=retry_if_exception_type((httpx.TimeoutException, json.JSONDecodeError, ValueError))
    )
    async def score_resume(self, structured_info: dict, job_requirements: str) -> dict:
        """
        对简历进行七维评分

        Args:
            structured_info: 结构化简历信息
            job_requirements: 岗位要求

        Returns:
            评分结果
        """
        from prompts.scoring_prompt import SCORING_PROMPT

        prompt = SCORING_PROMPT.format(
            structured_info=json.dumps(structured_info, ensure_ascii=False, indent=2),
            job_requirements=job_requirements
        )

        messages = [
            {"role": "system", "content": "你是资深AI技术招聘专家，只输出JSON。"},
            {"role": "user", "content": prompt}
        ]

        content = await self._call_api(messages, temperature=0.1, max_tokens=2048)
        print(f"[LLM Score] Response length: {len(content)}, Preview: {content[:300]}...")
        scoring_result = self._extract_json(content)

        # 校验：确保总分 = 七项之和
        score_values = [v["score"] for v in scoring_result["scores"].values()]
        scoring_result["total_score"] = sum(score_values)

        return scoring_result

    async def call_vision(self, image_base64: str) -> str:
        """
        调用多模态能力识别图片内容

        Args:
            image_base64: 图片 base64 编码

        Returns:
            识别出的文字
        """
        messages = [
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": "请完整识别这张简历图片中的所有文字内容，保持原始排版结构，输出为纯文本。"
                    },
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/png;base64,{image_base64}"
                        }
                    }
                ]
            }
        ]

        return await self._call_api(messages, max_tokens=4096)


# 全局 LLM 服务实例
llm_service = LLMService()
