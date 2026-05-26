"""上传路由 - 文件上传和任务创建"""

import json
import shutil
import base64
from pathlib import Path
from typing import List

from fastapi import APIRouter, UploadFile, File, Form, BackgroundTasks, HTTPException

from config import UPLOAD_DIR, MAX_FILE_SIZE_MB, MAX_FILES_PER_TASK, SUPPORTED_EXTENSIONS
from database import create_task, update_task, create_resume, update_resume, create_score
from utils.file_utils import generate_id, get_file_extension, is_archive, is_supported_file, get_format_type
from services.file_parser import parse_file, extract_archive
from services.ocr_service import ocr_service
from services.llm_service import llm_service
from prompts.scoring_prompt import JOB_REQUIREMENTS
from utils.text_similarity import calculate_similarity, merge_and_deduplicate

router = APIRouter()


async def process_single_resume(task_id: str, file_path: str, filename: str, file_format: str):
    """处理单个简历文件"""
    resume_id = generate_id()

    try:
        # 创建简历记录
        await create_resume(resume_id, task_id, filename, file_format)

        # Step 1: 解析文件内容
        ocr_func = ocr_service.recognize_text if file_format == "image" else None
        parse_result = parse_file(file_path, ocr_func)

        raw_text = parse_result["text"]
        confidence = "high"

        # Step 2: 图片处理（仅图片格式）
        if file_format == "image" or parse_result.get("needs_ocr"):
            if not raw_text and file_format == "image":
                # 直接使用 LLM 多模态通道识别图片
                with open(file_path, "rb") as f:
                    image_base64 = base64.b64encode(f.read()).decode()

                try:
                    llm_text = await llm_service.call_vision(image_base64)
                    raw_text = llm_text
                    confidence = "high"
                except Exception as e:
                    print(f"LLM 多模态识别失败: {e}")
                    # 如果 LLM 也失败，尝试 OCR（作为备用）
                    try:
                        with open(file_path, "rb") as f:
                            image_data = f.read()
                        raw_text = ocr_service.recognize_text(image_data)
                        confidence = "medium"
                    except Exception as ocr_err:
                        print(f"OCR 也失败: {ocr_err}")
                        raw_text = ""
                        confidence = "low"

        if not raw_text.strip():
            await update_resume(resume_id, status="error", error_message="无法提取文本内容")
            return

        # Step 3: LLM 结构化提取
        await update_resume(resume_id, raw_text=raw_text, parse_confidence=confidence)
        structured_info = await llm_service.extract_resume_info(raw_text)

        await update_resume(
            resume_id,
            structured_json=json.dumps(structured_info, ensure_ascii=False),
            status="parsed"
        )

        # Step 4: 七维评分
        scoring_result = await llm_service.score_resume(structured_info, JOB_REQUIREMENTS)

        # 提取各项分数
        scores_data = {
            "aesthetics_score": scoring_result["scores"]["resume_aesthetics"]["score"],
            "skill_score": scoring_result["scores"]["skill_match"]["score"],
            "project_score": scoring_result["scores"]["project_experience"]["score"],
            "work_score": scoring_result["scores"]["work_experience"]["score"],
            "english_score": scoring_result["scores"]["english_ability"]["score"],
            "eval_score": scoring_result["scores"]["personal_evaluation"]["score"],
            "edu_score": scoring_result["scores"]["education"]["score"],
            "total_score": scoring_result["total_score"],
            "recommendation": scoring_result["recommendation"],
            "overall_comment": scoring_result["overall_comment"],
            "strengths_json": json.dumps(scoring_result["strengths"], ensure_ascii=False),
            "concerns_json": json.dumps(scoring_result["concerns"], ensure_ascii=False)
        }

        # 保存评分
        score_id = generate_id()
        await create_score(score_id, resume_id, scores_data)

        # 更新简历状态
        await update_resume(resume_id, status="scored")

    except Exception as e:
        await update_resume(resume_id, status="error", error_message=str(e))
        raise


async def process_resumes_task(task_id: str, file_paths: list, filenames: list):
    """后台处理简历任务"""
    from database import get_task

    try:
        # 更新任务状态为处理中
        await update_task(task_id, status="processing")

        processed = 0
        errors = 0

        for file_path, filename in zip(file_paths, filenames):
            try:
                ext = get_file_extension(filename)
                file_format = get_format_type(ext)

                await process_single_resume(task_id, file_path, filename, file_format)
                processed += 1

            except Exception as e:
                errors += 1
                print(f"处理文件 {filename} 失败: {str(e)}")

            # 更新进度
            await update_task(task_id, processed_files=processed)

        # 更新任务状态为完成
        await update_task(
            task_id,
            status="completed",
            total_files=len(file_paths),
            processed_files=processed
        )

    except Exception as e:
        await update_task(task_id, status="failed")
        print(f"任务 {task_id} 处理失败: {str(e)}")


@router.post("/upload")
async def upload_files(
    background_tasks: BackgroundTasks,
    files: List[UploadFile] = File(...),
    job_position: str = Form(default="AI开发应用工程师"),
    additional_requirements: str = Form(default="")
):
    """
    上传简历文件，创建筛选任务

    Args:
        files: 上传的文件列表
        job_position: 目标岗位
        additional_requirements: 补充需求

    Returns:
        任务信息
    """
    if len(files) > MAX_FILES_PER_TASK:
        raise HTTPException(400, f"单次最多上传 {MAX_FILES_PER_TASK} 个文件")

    task_id = generate_id()
    all_file_paths = []
    all_filenames = []
    rejected_files = []

    # 处理上传的文件
    for file in files:
        filename = file.filename
        ext = get_file_extension(filename)

        # 检查文件格式
        if not is_supported_file(filename) and not is_archive(filename):
            rejected_files.append({
                "filename": filename,
                "reason": "不支持的文件格式"
            })
            continue

        # 检查文件大小
        file_size = 0
        temp_path = UPLOAD_DIR / f"{task_id}_{filename}"
        file_saved = True

        with open(temp_path, "wb") as f:
            while chunk := await file.read(8192):
                file_size += len(chunk)
                if file_size > MAX_FILE_SIZE_MB * 1024 * 1024:
                    temp_path.unlink(missing_ok=True)
                    rejected_files.append({
                        "filename": filename,
                        "reason": f"文件超过 {MAX_FILE_SIZE_MB}MB 限制"
                    })
                    file_saved = False
                    break
                f.write(chunk)

        # 文件保存成功后处理
        if file_saved:
            if is_archive(filename):
                # 解压压缩包
                try:
                    extracted_files = extract_archive(str(temp_path))
                    for ef in extracted_files:
                        ef_path = Path(ef)
                        all_file_paths.append(ef)
                        all_filenames.append(ef_path.name)
                except Exception as e:
                    rejected_files.append({
                        "filename": filename,
                        "reason": f"解压失败: {str(e)}"
                    })
            else:
                all_file_paths.append(str(temp_path))
                all_filenames.append(filename)

    if not all_file_paths:
        raise HTTPException(400, "未发现有效简历文件")

    # 创建任务
    await create_task(task_id, job_position, len(all_file_paths))

    # 启动后台处理
    background_tasks.add_task(process_resumes_task, task_id, all_file_paths, all_filenames)

    return {
        "task_id": task_id,
        "status": "processing",
        "total_files": len(all_file_paths),
        "accepted_formats": list(SUPPORTED_EXTENSIONS),
        "rejected_files": rejected_files
    }
