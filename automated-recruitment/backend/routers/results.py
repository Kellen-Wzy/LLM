"""结果路由 - 评分结果查询"""

import json
from fastapi import APIRouter, HTTPException

from database import get_task, get_task_scores, get_resume, get_score_by_resume

router = APIRouter()


@router.get("/tasks/{task_id}/results")
async def get_task_results(task_id: str):
    """获取任务的评分结果列表（已排序）"""
    task = await get_task(task_id)
    if not task:
        raise HTTPException(404, "任务不存在")

    scores = await get_task_scores(task_id)

    # 解析 JSON 字段并格式化结果
    results = []
    for idx, score in enumerate(scores, 1):
        # 解析结构化信息
        structured = {}
        if score.get("structured_json"):
            try:
                parsed = json.loads(score["structured_json"])
                # 确保是字典类型
                if isinstance(parsed, dict):
                    structured = parsed
                elif isinstance(parsed, list) and len(parsed) > 0:
                    # 如果是列表，取第一个元素
                    structured = parsed[0] if isinstance(parsed[0], dict) else {}
            except:
                pass

        # 解析优势和风险点
        strengths = []
        concerns = []
        try:
            if score.get("strengths_json"):
                strengths = json.loads(score["strengths_json"])
            if score.get("concerns_json"):
                concerns = json.loads(score["concerns_json"])
        except:
            pass

        # 提取基本信息
        basic_info = structured.get("basic_info", {})
        education = structured.get("education", [{}])
        edu = education[0] if education else {}

        results.append({
            "rank": idx,
            "resume_id": score["resume_id"],
            "name": basic_info.get("name", "未知"),
            "email": basic_info.get("email", ""),
            "total_score": score["total_score"],
            "recommendation": score["recommendation"],
            "scores": {
                "aesthetics": score["aesthetics_score"],
                "skill": score["skill_score"],
                "project": score["project_score"],
                "work": score["work_score"],
                "english": score["english_score"],
                "eval": score["eval_score"],
                "edu": score["edu_score"]
            },
            "school": edu.get("school", ""),
            "degree": edu.get("degree", ""),
            "major": edu.get("major", ""),
            "strengths": strengths,
            "concerns": concerns,
            "overall_comment": score["overall_comment"],
            "source_file": score["source_filename"],
            "parse_confidence": score.get("parse_confidence", "high")
        })

    return {
        "task_id": task_id,
        "total": len(results),
        "results": results
    }


@router.get("/tasks/{task_id}/results/{resume_id}")
async def get_resume_detail(task_id: str, resume_id: str):
    """获取单份简历的详细评分"""
    task = await get_task(task_id)
    if not task:
        raise HTTPException(404, "任务不存在")

    resume = await get_resume(resume_id)
    if not resume:
        raise HTTPException(404, "简历不存在")

    score = await get_score_by_resume(resume_id)
    if not score:
        raise HTTPException(404, "评分不存在")

    # 解析结构化信息
    structured = {}
    if resume.get("structured_json"):
        try:
            parsed = json.loads(resume["structured_json"])
            # 确保是字典类型
            if isinstance(parsed, dict):
                structured = parsed
            elif isinstance(parsed, list) and len(parsed) > 0:
                # 如果是列表，取第一个元素
                structured = parsed[0] if isinstance(parsed[0], dict) else {}
        except:
            pass

    # 解析优势和风险点
    strengths = []
    concerns = []
    try:
        if score.get("strengths_json"):
            strengths = json.loads(score["strengths_json"])
        if score.get("concerns_json"):
            concerns = json.loads(score["concerns_json"])
    except:
        pass

    # 构建评分详情
    scoring_details = {
        "resume_aesthetics": {
            "score": score["aesthetics_score"],
            "reason": ""  # 可从评分结果中获取
        },
        "skill_match": {
            "score": score["skill_score"],
            "reason": ""
        },
        "project_experience": {
            "score": score["project_score"],
            "reason": ""
        },
        "work_experience": {
            "score": score["work_score"],
            "reason": ""
        },
        "english_ability": {
            "score": score["english_score"],
            "reason": ""
        },
        "personal_evaluation": {
            "score": score["eval_score"],
            "reason": ""
        },
        "education": {
            "score": score["edu_score"],
            "reason": ""
        }
    }

    return {
        "resume_id": resume_id,
        "source_file": resume["source_filename"],
        "file_format": resume["file_format"],
        "parse_confidence": resume.get("parse_confidence", "high"),
        "structured_info": structured,
        "scoring": {
            "total_score": score["total_score"],
            "recommendation": score["recommendation"],
            "details": scoring_details,
            "overall_comment": score["overall_comment"],
            "strengths": strengths,
            "concerns": concerns
        },
        "raw_text_preview": resume.get("raw_text", "")[:500] if resume.get("raw_text") else ""
    }
