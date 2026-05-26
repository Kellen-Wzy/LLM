"""邮件发送路由"""

import json
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional

from database import get_task, get_resume, get_task_scores, get_task_resumes
from services.email_service import email_service

router = APIRouter()


class SingleEmailRequest(BaseModel):
    to_email: str
    candidate_name: str
    job_position: str = "AI开发应用工程师"


class BatchEmailRequest(BaseModel):
    emails: List[SingleEmailRequest]


@router.post("/tasks/{task_id}/send-email/{resume_id}")
async def send_single_email(task_id: str, resume_id: str, request: SingleEmailRequest):
    """发送单封面试邀请邮件"""
    print(f"[Email] 收到单封发送请求: task_id={task_id}, resume_id={resume_id}")

    task = await get_task(task_id)
    if not task:
        raise HTTPException(404, "任务不存在")

    resume = await get_resume(resume_id)
    if not resume:
        raise HTTPException(404, "简历不存在")

    # 如果没有提供邮箱，从简历中提取
    to_email = request.to_email
    candidate_name = request.candidate_name
    job_position = request.job_position

    print(f"[Email] 请求参数: to_email={to_email}, candidate_name={candidate_name}")

    if not to_email:
        # 从简历结构化信息中提取邮箱
        if resume.get("structured_json"):
            try:
                parsed = json.loads(resume["structured_json"])
                structured = {}
                if isinstance(parsed, dict):
                    structured = parsed
                elif isinstance(parsed, list) and len(parsed) > 0:
                    structured = parsed[0] if isinstance(parsed[0], dict) else {}

                basic_info = structured.get("basic_info", {})
                to_email = basic_info.get("email", "")
                if not candidate_name or candidate_name == "候选人":
                    candidate_name = basic_info.get("name", "候选人")
                print(f"[Email] 从简历提取: to_email={to_email}, candidate_name={candidate_name}")
            except Exception as e:
                print(f"[Email] 解析简历失败: {e}")

    # 测试模式下，如果没有邮箱也使用测试邮箱
    if not to_email:
        from services.email_service import TEST_MODE, TEST_EMAIL
        if TEST_MODE:
            to_email = TEST_EMAIL
            print(f"[Email] 使用测试邮箱: {to_email}")
        else:
            raise HTTPException(400, "未找到候选人邮箱地址")

    try:
        result = email_service.send_interview_email(
            to_email=to_email,
            candidate_name=candidate_name,
            job_position=job_position
        )
        print(f"[Email] 发送结果: {result}")

        if result["success"]:
            return {"message": "邮件发送成功", "resume_id": resume_id, "email": result.get("email", to_email)}
        else:
            raise HTTPException(500, result["message"])
    except HTTPException:
        raise
    except Exception as e:
        print(f"[Email] 发送异常: {e}")
        raise HTTPException(500, f"邮件发送失败: {str(e)}")


@router.post("/tasks/{task_id}/send-email-batch")
async def send_batch_email(task_id: str, request: BatchEmailRequest):
    """批量发送面试邀请邮件"""
    task = await get_task(task_id)
    if not task:
        raise HTTPException(404, "任务不存在")

    email_list = [item.model_dump() for item in request.emails]
    result = email_service.send_batch_emails(email_list)

    return {
        "message": f"批量发送完成: 成功 {result['success']}, 失败 {result['failed']}",
        "result": result
    }


@router.post("/tasks/{task_id}/send-email-all")
async def send_email_to_all(task_id: str, job_position: str = "AI开发应用工程师"):
    """给任务中所有候选人发送邮件"""
    task = await get_task(task_id)
    if not task:
        raise HTTPException(404, "任务不存在")

    # 获取所有评分结果
    scores = await get_task_scores(task_id)
    resumes = await get_task_resumes(task_id)

    # 创建简历 ID 到简历数据的映射
    resume_map = {r["id"]: r for r in resumes}

    # 构建邮件列表
    email_list = []
    for score in scores:
        resume = resume_map.get(score["resume_id"], {})

        # 解析结构化信息获取邮箱和姓名
        structured = {}
        if resume.get("structured_json"):
            try:
                parsed = json.loads(resume["structured_json"])
                if isinstance(parsed, dict):
                    structured = parsed
                elif isinstance(parsed, list) and len(parsed) > 0:
                    structured = parsed[0] if isinstance(parsed[0], dict) else {}
            except:
                pass

        basic_info = structured.get("basic_info", {})
        email = basic_info.get("email", "")
        name = basic_info.get("name", "候选人")

        if email:
            email_list.append({
                "to_email": email,
                "candidate_name": name,
                "job_position": job_position
            })

    if not email_list:
        raise HTTPException(400, "没有找到有效的邮箱地址")

    result = email_service.send_batch_emails(email_list)

    return {
        "message": f"批量发送完成: 成功 {result['success']}, 失败 {result['failed']}",
        "result": result
    }
