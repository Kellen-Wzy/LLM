import os
import uuid
import shutil
import zipfile
import tempfile
import logging
from contextlib import asynccontextmanager
from typing import List

import pandas as pd
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from backend.agent import customs_agent
from backend.rag_service import add_record, search_similar

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

UPLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)


class ExportRequest(BaseModel):
    items: list[dict]


class FeedbackRequest(BaseModel):
    original_desc: str
    standard_name: str
    hs_code: str
    tariff_rate: str | None = None
    elements: list[str] = []
    quantity: float | None = None
    unit: str | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    # 启动时预加载模型
    logger.info("正在加载Embedding模型...")
    from backend.rag_service import _get_model, _get_collection
    _get_model()
    _get_collection()
    logger.info("模型加载完成")
    yield


app = FastAPI(title="海关报关分析Agent", version="1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.post("/upload")
async def upload_image(file: UploadFile = File(...)):
    """上传报关单图片，返回分析结果。"""
    # 保存上传文件
    ext = os.path.splitext(file.filename)[1] if file.filename else ".jpg"
    filename = f"{uuid.uuid4().hex}{ext}"
    filepath = os.path.join(UPLOAD_DIR, filename)

    with open(filepath, "wb") as f:
        content = await file.read()
        f.write(content)

    logger.info("收到上传文件: %s (%d bytes)", file.filename, len(content))

    try:
        result = customs_agent(filepath)
        return {"success": True, "data": result, "image_path": filename}
    except Exception as e:
        logger.exception("分析失败")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/export")
async def export_excel(req: ExportRequest):
    """将分析结果导出为Excel文件。"""
    df = pd.DataFrame(req.items)

    # 展开 elements 列表为字符串
    if "elements" in df.columns:
        df["elements"] = df["elements"].apply(
            lambda x: "、".join(x) if isinstance(x, list) else str(x)
        )

    filename = f"报关数据_{uuid.uuid4().hex[:8]}.xlsx"
    filepath = os.path.join(UPLOAD_DIR, filename)
    df.to_excel(filepath, index=False, engine="openpyxl")

    logger.info("导出Excel: %s (%d 条记录)", filename, len(req.items))
    return FileResponse(filepath, filename=filename, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")


@app.post("/feedback")
async def submit_feedback(req: FeedbackRequest):
    """人工修正后回写知识库。"""
    doc_text = f"{req.standard_name} {req.hs_code}"
    doc_id = f"feedback_{uuid.uuid4().hex[:12]}"
    elements_str = ",".join(req.elements) if isinstance(req.elements, list) else str(req.elements)
    metadata = {
        "standard_name": req.standard_name,
        "hs_code": req.hs_code,
        "tariff_rate": req.tariff_rate or "",
        "elements": elements_str,
        "source": "feedback",
    }

    try:
        add_record(doc_id, doc_text, metadata)
        logger.info("回写知识库成功: %s -> %s", req.standard_name, req.hs_code)
        return {"success": True, "message": "已更新知识库"}
    except Exception as e:
        logger.exception("回写知识库失败")
        raise HTTPException(status_code=500, detail=str(e))


FRONTEND_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend")


@app.get("/")
async def serve_index():
    """返回前端页面。"""
    with open(os.path.join(FRONTEND_DIR, "index.html"), encoding="utf-8") as f:
        return HTMLResponse(f.read())


@app.get("/demo")
async def serve_demo():
    """返回商品录入演示页面。"""
    with open(os.path.join(FRONTEND_DIR, "demo-entry.html"), encoding="utf-8") as f:
        return HTMLResponse(f.read())


@app.get("/app.js")
async def serve_app_js():
    """返回前端JS。"""
    return FileResponse(os.path.join(FRONTEND_DIR, "app.js"), media_type="application/javascript")


@app.get("/uploads/{filename}")
async def serve_upload(filename: str):
    """返回已上传的图片文件。"""
    safe = os.path.basename(filename)
    full = os.path.join(UPLOAD_DIR, safe)
    if not os.path.isfile(full):
        raise HTTPException(404, "文件不存在")
    return FileResponse(full)


IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".gif", ".webp"}
ARCHIVE_EXTS = {".zip", ".rar", ".7z"}


def _extract_archive(archive_path: str, dest_dir: str) -> List[str]:
    """解压压缩包，返回提取出的图片文件路径列表。"""
    ext = os.path.splitext(archive_path)[1].lower()
    images = []

    if ext == ".zip":
        with zipfile.ZipFile(archive_path, "r") as zf:
            for member in zf.namelist():
                if os.path.splitext(member)[1].lower() in IMAGE_EXTS:
                    zf.extract(member, dest_dir)
                    images.append(os.path.join(dest_dir, member))
    elif ext == ".rar":
        try:
            import rarfile
            with rarfile.RarFile(archive_path) as rf:
                for member in rf.namelist():
                    if os.path.splitext(member)[1].lower() in IMAGE_EXTS:
                        rf.extract(member, dest_dir)
                        images.append(os.path.join(dest_dir, member))
        except ImportError:
            logger.warning("rarfile 未安装，跳过 rar 解压")
    elif ext == ".7z":
        try:
            import py7zr
            with py7zr.SevenZipFile(archive_path, mode="r") as sz:
                sz.extractall(dest_dir)
            for root, _, files in os.walk(dest_dir):
                for f in files:
                    if os.path.splitext(f)[1].lower() in IMAGE_EXTS:
                        images.append(os.path.join(root, f))
        except ImportError:
            logger.warning("py7zr 未安装，跳过 7z 解压")

    return images


@app.post("/upload-batch")
async def upload_batch(files: List[UploadFile] = File(...)):
    """批量上传：接收图片和压缩包，保存并解压，返回图片文件列表。"""
    saved_images = []

    for upload_file in files:
        ext = os.path.splitext(upload_file.filename or "")[1].lower()
        content = await upload_file.read()

        if ext in ARCHIVE_EXTS:
            # 保存压缩包到临时文件，解压
            tmp_path = os.path.join(UPLOAD_DIR, f"archive_{uuid.uuid4().hex}{ext}")
            with open(tmp_path, "wb") as f:
                f.write(content)
            extract_dir = os.path.join(UPLOAD_DIR, f"extract_{uuid.uuid4().hex}")
            os.makedirs(extract_dir, exist_ok=True)
            extracted = _extract_archive(tmp_path, extract_dir)
            for img_path in extracted:
                new_name = f"{uuid.uuid4().hex}{os.path.splitext(img_path)[1].lower()}"
                new_path = os.path.join(UPLOAD_DIR, new_name)
                shutil.move(img_path, new_path)
                saved_images.append({
                    "filename": new_name,
                    "original_name": os.path.basename(img_path),
                })
            # 清理临时文件
            os.remove(tmp_path)
            shutil.rmtree(extract_dir, ignore_errors=True)
        elif ext in IMAGE_EXTS:
            new_name = f"{uuid.uuid4().hex}{ext}"
            filepath = os.path.join(UPLOAD_DIR, new_name)
            with open(filepath, "wb") as f:
                f.write(content)
            saved_images.append({
                "filename": new_name,
                "original_name": upload_file.filename,
            })
        else:
            logger.warning("跳过不支持的文件: %s", upload_file.filename)

    logger.info("批量上传完成，共 %d 张图片", len(saved_images))
    return {"success": True, "images": saved_images}
