"""导出服务 - Excel/CSV 导出"""

import csv
import io
from datetime import datetime
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side

from config import EXPORT_DIR


# 导出字段定义
EXPORT_FIELDS = [
    {"key": "rank", "header": "排名", "width": 8},
    {"key": "name", "header": "姓名", "width": 12},
    {"key": "total_score", "header": "总分", "width": 8},
    {"key": "recommendation", "header": "推荐等级", "width": 12},
    {"key": "aesthetics_score", "header": "简历美观度", "width": 12},
    {"key": "skill_score", "header": "技能匹配度", "width": 12},
    {"key": "project_score", "header": "项目经历", "width": 10},
    {"key": "work_score", "header": "工作经验", "width": 10},
    {"key": "english_score", "header": "英语能力", "width": 10},
    {"key": "eval_score", "header": "个人评价", "width": 10},
    {"key": "edu_score", "header": "最高学历", "width": 10},
    {"key": "school", "header": "学校", "width": 20},
    {"key": "degree", "header": "学历", "width": 10},
    {"key": "major", "header": "专业", "width": 20},
    {"key": "work_years", "header": "工作年限", "width": 10},
    {"key": "phone", "header": "联系电话", "width": 15},
    {"key": "email", "header": "联系邮箱", "width": 25},
    {"key": "location", "header": "所在城市", "width": 12},
    {"key": "expected_salary", "header": "期望薪资", "width": 12},
    {"key": "key_skills", "header": "核心技能", "width": 30},
    {"key": "strengths", "header": "优势", "width": 30},
    {"key": "concerns", "header": "风险点", "width": 30},
    {"key": "overall_comment", "header": "综合评语", "width": 40},
    {"key": "source_file", "header": "原始文件名", "width": 20},
]

# 推荐等级映射
RECOMMENDATION_MAP = {
    "strong_yes": "强烈推荐",
    "yes": "推荐",
    "maybe": "待定",
    "no": "不推荐",
    "strong_no": "强烈不推荐"
}


def extract_export_data(score: dict, resume: dict = None) -> dict:
    """从评分和简历数据中提取导出字段"""
    import json

    # 解析结构化信息
    structured = {}
    if resume and resume.get("structured_json"):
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

    basic_info = structured.get("basic_info", {})
    education = structured.get("education", [{}])
    if education:
        edu = education[0]
    else:
        edu = {}

    skills = structured.get("skills", {})
    work_exp = structured.get("work_experience", [])

    # 计算工作年限
    total_months = sum(exp.get("duration_months", 0) for exp in work_exp)
    work_years = round(total_months / 12, 1) if total_months > 0 else 0

    # 核心技能（前5项）
    all_skills = []
    for skill_list in skills.values():
        if isinstance(skill_list, list):
            all_skills.extend(skill_list)
    key_skills = ", ".join(all_skills[:5])

    # 优势和风险点
    strengths = ", ".join(score.get("strengths", []))
    concerns = ", ".join(score.get("concerns", []))

    return {
        "rank": 0,  # 稍后填充
        "name": basic_info.get("name", "未知"),
        "total_score": score.get("total_score", 0),
        "recommendation": RECOMMENDATION_MAP.get(score.get("recommendation", ""), "未知"),
        "aesthetics_score": score.get("aesthetics_score", 0),
        "skill_score": score.get("skill_score", 0),
        "project_score": score.get("project_score", 0),
        "work_score": score.get("work_score", 0),
        "english_score": score.get("english_score", 0),
        "eval_score": score.get("eval_score", 0),
        "edu_score": score.get("edu_score", 0),
        "school": edu.get("school", ""),
        "degree": edu.get("degree", ""),
        "major": edu.get("major", ""),
        "work_years": work_years,
        "phone": basic_info.get("phone", ""),
        "email": basic_info.get("email", ""),
        "location": basic_info.get("location", ""),
        "expected_salary": structured.get("job_intent", {}).get("expected_salary", ""),
        "key_skills": key_skills,
        "strengths": strengths,
        "concerns": concerns,
        "overall_comment": score.get("overall_comment", ""),
        "source_file": resume.get("source_filename", "") if resume else "",
    }


def export_to_excel(scores: list, resumes: list, task_id: str) -> str:
    """
    导出为 Excel 文件

    Args:
        scores: 评分列表
        resumes: 简历列表
        task_id: 任务 ID

    Returns:
        导出文件路径
    """
    # 创建简历 ID 到简历数据的映射
    resume_map = {r["id"]: r for r in resumes}

    # 提取导出数据
    export_data = []
    for idx, score in enumerate(scores, 1):
        resume = resume_map.get(score["resume_id"], {})
        data = extract_export_data(score, resume)
        data["rank"] = idx
        export_data.append(data)

    # 创建工作簿
    wb = Workbook()
    ws = wb.active
    ws.title = "简历筛选结果"

    # 样式定义
    header_font = Font(name="微软雅黑", bold=True, size=11, color="FFFFFF")
    header_fill = PatternFill(start_color="2B5AED", end_color="2B5AED", fill_type="solid")
    header_alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

    data_font = Font(name="微软雅黑", size=10)
    data_alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)

    thin_border = Border(
        left=Side(style="thin"),
        right=Side(style="thin"),
        top=Side(style="thin"),
        bottom=Side(style="thin")
    )

    # 写入表头
    for col_idx, field in enumerate(EXPORT_FIELDS, 1):
        cell = ws.cell(row=1, column=col_idx, value=field["header"])
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = header_alignment
        cell.border = thin_border
        ws.column_dimensions[cell.column_letter].width = field["width"]

    # 写入数据
    for row_idx, data in enumerate(export_data, 2):
        for col_idx, field in enumerate(EXPORT_FIELDS, 1):
            cell = ws.cell(row=row_idx, column=col_idx, value=data.get(field["key"], ""))
            cell.font = data_font
            cell.alignment = data_alignment
            cell.border = thin_border

    # 冻结首行
    ws.freeze_panes = "A2"

    # 保存文件
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"简历筛选结果_{timestamp}.xlsx"
    file_path = EXPORT_DIR / filename
    wb.save(str(file_path))

    return str(file_path)


def export_to_csv(scores: list, resumes: list, task_id: str) -> str:
    """
    导出为 CSV 文件

    Args:
        scores: 评分列表
        resumes: 简历列表
        task_id: 任务 ID

    Returns:
        导出文件路径
    """
    # 创建简历 ID 到简历数据的映射
    resume_map = {r["id"]: r for r in resumes}

    # 提取导出数据
    export_data = []
    for idx, score in enumerate(scores, 1):
        resume = resume_map.get(score["resume_id"], {})
        data = extract_export_data(score, resume)
        data["rank"] = idx
        export_data.append(data)

    # 保存文件
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"简历筛选结果_{timestamp}.csv"
    file_path = EXPORT_DIR / filename

    with open(file_path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=[field["key"] for field in EXPORT_FIELDS])
        writer.writeheader()

        # 写入中文表头
        header_row = {field["key"]: field["header"] for field in EXPORT_FIELDS}
        writer.writerow(header_row)

        # 写入数据
        for data in export_data:
            writer.writerow(data)

    return str(file_path)
