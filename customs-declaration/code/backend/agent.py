import json
import logging

from backend.ocr_service import ocr_image
from backend.llm_service import multimodal_analysis, ask_llm_json
from backend.rag_service import search_similar

logger = logging.getLogger(__name__)


def customs_agent(image_path: str) -> list[dict]:
    """报关单分析核心流程：OCR → 多模态理解 → RAG检索 → LLM综合判断。
    返回商品列表，每张报关单可能包含多个商品。"""

    # 1. OCR识别
    line_texts = ocr_image(image_path)
    ocr_full = "\n".join(line_texts)
    logger.info("OCR完成，识别到 %d 行文本", len(line_texts))

    # 2. 多模态理解：提取标准品名、数量等（可能多个商品）
    mm_prompt = f"""你是资深报关员。请从以下报关单图片中提取所有商品信息。
一张报关单上可能有多个商品，请逐行提取全部商品，将行业简称转为标准品名（如"电壶"→"电热壶"）。
严格返回JSON数组格式（不要其他文字）：

[
  {{
    "original_desc": "原文描述",
    "standard_name": "标准品名",
    "quantity": 数量（数字）,
    "unit": "单位",
    "spec": "规格型号",
    "remarks": "备注"
  }}
]

OCR识别文本如下：
{ocr_full}"""

    goods_list = multimodal_analysis(image_path, mm_prompt)
    # 兼容：LLM 可能返回单个对象而非数组
    if isinstance(goods_list, dict):
        goods_list = [goods_list]
    logger.info("多模态分析完成，共 %d 个商品", len(goods_list))

    # 3. 逐个商品做 RAG 检索 + LLM 综合判断
    results = []
    for idx, goods_info in enumerate(goods_list):
        query = f"{goods_info.get('standard_name', '')} {goods_info.get('spec', '')}"
        docs, metas = search_similar(query, top_k=3)
        history_text = "\n".join(
            [f"- {meta.get('standard_name', '')}: HS编码={meta.get('hs_code', '')}, 税率={meta.get('tariff_rate', '')}, 申报要素={meta.get('elements', [])}"
             for meta in metas]
        )
        logger.info("商品%d RAG检索完成，找到 %d 条相似记录", idx + 1, len(metas))

        final_prompt = f"""你是资深报关员。请根据以下信息，生成最终报关数据。

原始描述：{goods_info.get('original_desc', '')}
标准品名：{goods_info.get('standard_name', '')}
数量：{goods_info.get('quantity', '')}
单位：{goods_info.get('unit', '')}

历史相似记录：
{history_text}

请严格返回JSON格式（不要其他文字），包含以下字段：
{{
  "hs_code": "HS编码",
  "tariff_rate": "税率（如6.5%）",
  "elements": ["申报要素1", "申报要素2", ...],
  "confidence": 0.95
}}"""

        final_data = ask_llm_json(final_prompt)
        logger.info("商品%d LLM综合判断完成: %s", idx + 1, final_data)

        result = {
            "original_desc": goods_info.get("original_desc", ""),
            "standard_name": goods_info.get("standard_name", ""),
            "quantity": goods_info.get("quantity"),
            "unit": goods_info.get("unit", ""),
            "hs_code": final_data.get("hs_code", ""),
            "tariff_rate": final_data.get("tariff_rate", ""),
            "elements": final_data.get("elements", []),
            "confidence": final_data.get("confidence"),
        }
        results.append(result)

    return results
