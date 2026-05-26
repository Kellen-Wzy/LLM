import json
import requests
from config import API_BASE_URL, API_KEY, MODEL_NAME


SYSTEM_PROMPT = """你是一位资深数据分析专家，拥有丰富的商业数据分析经验。
你的任务是基于用户提供的数据统计结果，进行深度分析并给出专业见解。
请根据数据的实际内容（可能是电销、电商、销售、运营等任何领域），自动识别业务场景并给出针对性分析。
用专业但易懂的语言撰写分析报告，包含具体数据引用。"""


def analyze(data_summary: str, analysis_result: dict) -> dict:
    """
    调用 MiMo 2.5 API 进行数据分析
    返回 {"analysis": str, "suggestions": str}
    """
    analysis_text = _call_api(_build_analysis_prompt(data_summary, analysis_result))
    suggestions_text = _call_api(_build_suggestions_prompt(analysis_text, analysis_result))
    return {
        "analysis": analysis_text,
        "suggestions": suggestions_text,
    }


def _call_api(user_prompt: str) -> str:
    """调用 MiMo 2.5 API"""
    url = f"{API_BASE_URL}/v1/messages"
    headers = {
        "x-api-key": API_KEY,
        "anthropic-version": "2023-06-01",
        "content-type": "application/json",
    }
    payload = {
        "model": MODEL_NAME,
        "max_tokens": 4000,
        "system": SYSTEM_PROMPT,
        "messages": [
            {"role": "user", "content": user_prompt}
        ],
    }

    try:
        resp = requests.post(url, headers=headers, json=payload, timeout=120)
        resp.raise_for_status()
        data = resp.json()
        if "content" in data and isinstance(data["content"], list):
            for item in data["content"]:
                if item.get("type") == "text":
                    return item.get("text", "分析生成失败")
            for item in data["content"]:
                if item.get("type") != "thinking":
                    return item.get("text", str(item))
            return "分析生成失败"
        return str(data)
    except requests.exceptions.RequestException as e:
        return f"API 调用失败: {str(e)}"


def _build_analysis_prompt(data_summary: str, analysis_result: dict) -> str:
    """构建通用数据分析提示词"""
    overview = analysis_result.get("overview", {})
    basic_stats = analysis_result.get("basic_stats", {})
    categorical_stats = analysis_result.get("categorical_stats", {})
    group_analysis = analysis_result.get("group_analysis", {})
    time_stats = analysis_result.get("time_stats", {})
    correlation = analysis_result.get("correlation", {})
    outliers = analysis_result.get("outliers", {})
    percentage_stats = analysis_result.get("percentage_stats", {})
    col_types = analysis_result.get("column_types", {})

    # 列类型摘要
    type_summary = overview.get("type_summary", {})
    type_desc = ", ".join(f"{t}: {len(cols)}列" for t, cols in type_summary.items())

    prompt = f"""请基于以下数据的统计结果，撰写一份详细的数据分析报告。
请先根据列名和数据特征判断这属于什么业务领域（如电销、电商、销售、财务、运营等），
然后用该领域的专业视角进行分析。

## 一、数据概览
- 数据量: {overview.get('rows', 'N/A')} 行 x {overview.get('cols', 'N/A')} 列
- 列名及类型: {json.dumps(col_types, ensure_ascii=False, indent=2)}
- 列类型分布: {type_desc}
- 缺失率: {overview.get('total_missing_pct', 0)}%

## 二、数值列统计
{json.dumps(basic_stats, ensure_ascii=False, indent=2)}

## 三、分类列统计
{json.dumps(categorical_stats, ensure_ascii=False, indent=2)}

## 四、百分比指标
{json.dumps(percentage_stats, ensure_ascii=False, indent=2)}

## 五、分组分析（分类 x 数值）
{json.dumps(group_analysis, ensure_ascii=False, indent=2)}

## 六、时间维度分析
{json.dumps(time_stats, ensure_ascii=False, indent=2)}

## 七、相关性分析
{json.dumps(correlation, ensure_ascii=False, indent=2)}

## 八、异常值检测
{json.dumps(outliers, ensure_ascii=False, indent=2)}

请从以下角度进行分析：
1. 业务场景判断：根据列名和数据特征，判断这是什么类型的数据
2. 核心指标评估：找出最重要的指标，评估其表现
3. 数据中发现的问题和异常
4. 维度对比洞察（不同分类、不同时间段的差异）
5. 变量间的关联性和趋势
6. 关键发现总结

请用中文撰写，语言专业但易懂，引用具体数据。"""

    return prompt


def _build_suggestions_prompt(analysis_text: str, analysis_result: dict) -> str:
    """构建优化建议提示词"""
    overview = analysis_result.get("overview", {})
    basic_stats = analysis_result.get("basic_stats", {})
    outliers = analysis_result.get("outliers", {})

    prompt = f"""基于以下数据分析结果，请给出具体的业务优化建议。

## 数据分析结论
{analysis_text}

## 数据概览
{json.dumps(overview, ensure_ascii=False, indent=2)}

## 关键统计
{json.dumps(basic_stats, ensure_ascii=False, indent=2)}

请给出：
1. 3-5条具体的、可执行的优化建议
2. 每条建议说明：问题是什么、建议怎么做、预期效果
3. 优先级排序（从最紧急/最重要开始）

请用中文撰写，建议要具体、可落地。"""

    return prompt
