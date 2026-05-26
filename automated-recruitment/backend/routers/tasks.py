"""任务路由 - 任务管理"""

from fastapi import APIRouter, HTTPException

from database import get_task, get_all_tasks, delete_task, get_task_resumes

router = APIRouter()


@router.get("/tasks")
async def list_tasks():
    """获取所有任务列表"""
    tasks = await get_all_tasks()

    # 为每个任务添加统计信息
    result = []
    for task in tasks:
        resumes = await get_task_resumes(task["id"])
        scored_count = sum(1 for r in resumes if r["status"] == "scored")
        error_count = sum(1 for r in resumes if r["status"] == "error")

        result.append({
            **task,
            "scored_count": scored_count,
            "error_count": error_count
        })

    return result


@router.get("/tasks/{task_id}")
async def get_task_detail(task_id: str):
    """获取单个任务详情和进度"""
    task = await get_task(task_id)
    if not task:
        raise HTTPException(404, "任务不存在")

    resumes = await get_task_resumes(task_id)

    # 统计各状态数量
    status_counts = {
        "pending": 0,
        "parsed": 0,
        "scored": 0,
        "error": 0
    }
    for resume in resumes:
        status = resume.get("status", "pending")
        if status in status_counts:
            status_counts[status] += 1

    # 计算进度百分比
    total = task.get("total_files", 0)
    processed = status_counts["scored"] + status_counts["error"]
    progress = (processed / total * 100) if total > 0 else 0

    return {
        **task,
        "progress": round(progress, 1),
        "status_counts": status_counts,
        "resumes": resumes
    }


@router.delete("/tasks/{task_id}")
async def remove_task(task_id: str):
    """删除任务及关联数据"""
    task = await get_task(task_id)
    if not task:
        raise HTTPException(404, "任务不存在")

    await delete_task(task_id)

    return {"message": "任务已删除", "task_id": task_id}
