"""导出路由 - Excel/CSV 导出"""

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pathlib import Path

from database import get_task, get_task_scores, get_task_resumes
from services.export_service import export_to_excel, export_to_csv

router = APIRouter()


@router.get("/tasks/{task_id}/export")
async def export_results(task_id: str, format: str = "xlsx"):
    """
    导出评分结果

    Args:
        task_id: 任务 ID
        format: 导出格式 (xlsx 或 csv)

    Returns:
        文件下载响应
    """
    task = await get_task(task_id)
    if not task:
        raise HTTPException(404, "任务不存在")

    if task["status"] != "completed":
        raise HTTPException(400, "任务尚未完成，无法导出")

    # 获取评分和简历数据
    scores = await get_task_scores(task_id)
    resumes = await get_task_resumes(task_id)

    if not scores:
        raise HTTPException(400, "没有可导出的评分结果")

    # 根据格式导出
    if format == "xlsx":
        file_path = export_to_excel(scores, resumes, task_id)
        media_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    elif format == "csv":
        file_path = export_to_csv(scores, resumes, task_id)
        media_type = "text/csv"
    else:
        raise HTTPException(400, "不支持的导出格式，请使用 xlsx 或 csv")

    # 返回文件
    filename = Path(file_path).name
    return FileResponse(
        path=file_path,
        filename=filename,
        media_type=media_type
    )
