import os
import json
import re
import base64
import openai

API_KEY = os.environ.get("LLM_API_KEY", "")
BASE_URL = "https://token-plan-cn.xiaomimimo.com/v1"
MODEL = "mimo-v2.5"

_client = None


def _get_client():
    global _client
    if _client is None:
        _client = openai.OpenAI(api_key=API_KEY, base_url=BASE_URL)
    return _client


def _safe_json_parse(text: str) -> dict:
    """容错解析LLM返回的JSON，尝试从文本中提取JSON对象。"""
    text = text.strip()
    # 直接解析
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    # 尝试从markdown代码块中提取
    match = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
    if match:
        try:
            return json.loads(match.group(1).strip())
        except json.JSONDecodeError:
            pass
    # 尝试找到第一个{...}块
    match = re.search(r"\{[\s\S]*\}", text)
    if match:
        try:
            return json.loads(match.group(0))
        except json.JSONDecodeError:
            pass
    raise ValueError(f"无法解析LLM返回的JSON: {text[:200]}")


def ask_llm(prompt: str) -> str:
    """纯文本推理。"""
    client = _get_client()
    response = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.1,
    )
    return response.choices[0].message.content


def ask_llm_json(prompt: str) -> dict:
    """纯文本推理，返回解析后的JSON。"""
    text = ask_llm(prompt)
    return _safe_json_parse(text)


def multimodal_analysis(image_path: str, prompt: str) -> dict:
    """多模态调用（图片+文字），返回解析后的JSON。"""
    with open(image_path, "rb") as f:
        img_b64 = base64.b64encode(f.read()).decode()

    client = _get_client()
    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {
                "role": "user",
                "content": [
                    {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{img_b64}"}},
                    {"type": "text", "text": prompt},
                ],
            }
        ],
        temperature=0.1,
    )
    text = response.choices[0].message.content
    return _safe_json_parse(text)
