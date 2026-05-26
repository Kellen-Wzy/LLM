"""文件解析服务 - 支持 PDF/DOCX/TXT/图片"""

import zipfile
import tempfile
import shutil
from pathlib import Path

import fitz  # PyMuPDF
from docx import Document
from PIL import Image

from config import SUPPORTED_EXTENSIONS
from utils.file_utils import get_file_extension, get_format_type


def parse_pdf(file_path: str, ocr_func=None) -> dict:
    """
    提取 PDF 中的全部文本内容

    Args:
        file_path: PDF 文件路径
        ocr_func: OCR 函数（用于扫描件）

    Returns:
        {"text": str, "needs_ocr": bool}
    """
    doc = fitz.open(file_path)
    full_text = []
    needs_ocr = False

    for page_num, page in enumerate(doc):
        text = page.get_text("text")
        if text.strip():
            full_text.append(text)
        else:
            # PDF 为扫描件/图片型，标记需要 OCR
            needs_ocr = True
            if ocr_func:
                pix = page.get_pixmap(dpi=300)
                img_bytes = pix.tobytes("png")
                ocr_text = ocr_func(img_bytes)
                full_text.append(ocr_text)

    doc.close()
    return {
        "text": "\n".join(full_text),
        "needs_ocr": needs_ocr
    }


def parse_docx(file_path: str) -> str:
    """
    提取 DOCX 中的文本和表格内容

    Args:
        file_path: DOCX 文件路径

    Returns:
        提取的文本内容
    """
    doc = Document(file_path)
    content_parts = []

    # 提取段落
    for para in doc.paragraphs:
        text = para.text.strip()
        if text:
            content_parts.append(text)

    # 提取表格（简历中常见表格布局）
    for table in doc.tables:
        for row in table.rows:
            row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
            if row_text:
                content_parts.append(row_text)

    result = "\n".join(content_parts)
    print(f"[DOCX Parser] Extracted {len(content_parts)} parts, total {len(result)} chars")
    if len(result) < 100:
        print(f"[DOCX Parser] Warning: Very short content: {result[:200]}")

    return result


def parse_doc(file_path: str) -> str:
    """
    提取旧版 .doc 文件的文本内容

    Args:
        file_path: DOC 文件路径

    Returns:
        提取的文本内容
    """
    import subprocess
    import tempfile

    # 尝试使用 antiword（如果安装了的话）
    try:
        result = subprocess.run(
            ["antiword", file_path],
            capture_output=True,
            text=True,
            timeout=30
        )
        if result.returncode == 0 and result.stdout.strip():
            return result.stdout
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass

    # 尝试使用 textract（如果安装了的话）
    try:
        import textract
        text = textract.process(file_path).decode('utf-8')
        if text.strip():
            return text
    except ImportError:
        pass

    # 如果都失败，尝试用 python-docx 打开（有时 .doc 文件实际上是 .docx 格式）
    try:
        return parse_docx(file_path)
    except Exception as e:
        print(f"[DOC Parser] Failed to parse .doc file: {e}")
        raise ValueError(f"无法解析 .doc 文件，请将其转换为 .docx 格式后重新上传。错误: {str(e)}")


def parse_txt(file_path: str) -> str:
    """
    读取 TXT 文件内容

    Args:
        file_path: TXT 文件路径

    Returns:
        文件内容
    """
    encodings = ["utf-8", "gbk", "gb2312", "latin-1"]

    for encoding in encodings:
        try:
            with open(file_path, "r", encoding=encoding) as f:
                return f.read()
        except (UnicodeDecodeError, UnicodeError):
            continue

    # 如果所有编码都失败，使用二进制读取并忽略错误
    with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
        return f.read()


def parse_image(file_path: str) -> dict:
    """
    解析图片文件，返回元数据

    Args:
        file_path: 图片文件路径

    Returns:
        图片元数据
    """
    with Image.open(file_path) as img:
        return {
            "width": img.width,
            "height": img.height,
            "format": img.format,
            "mode": img.mode,
            "size_kb": Path(file_path).stat().st_size / 1024
        }


def extract_archive(archive_path: str, extract_dir: str = None) -> list:
    """
    解压压缩包，返回所有有效简历文件路径列表

    Args:
        archive_path: 压缩包路径
        extract_dir: 解压目录（可选）

    Returns:
        有效文件路径列表
    """
    if extract_dir is None:
        extract_dir = tempfile.mkdtemp(prefix="resume_agent_")

    file_path = Path(archive_path)
    suffix = file_path.suffix.lower()

    try:
        if suffix == ".zip":
            with zipfile.ZipFile(archive_path) as zf:
                zf.extractall(extract_dir)
        elif suffix == ".rar":
            try:
                import rarfile
                with rarfile.RarFile(archive_path) as rf:
                    rf.extractall(extract_dir)
            except ImportError:
                raise ValueError("需要安装 rarfile 库才能解压 RAR 文件: pip install rarfile")
        elif suffix == ".7z":
            try:
                import py7zr
                with py7zr.SevenZipFile(archive_path, mode='r') as sz:
                    sz.extractall(extract_dir)
            except ImportError:
                raise ValueError("需要安装 py7zr 库才能解压 7Z 文件: pip install py7zr")
        else:
            raise ValueError(f"不支持的压缩格式: {suffix}")
    except Exception as e:
        raise ValueError(f"解压失败: {str(e)}")

    # 递归遍历，筛选有效文件
    valid_files = []
    for root, dirs, files in Path(extract_dir).walk():
        for f in files:
            if get_file_extension(f) in SUPPORTED_EXTENSIONS:
                valid_files.append(str(root / f))

    return valid_files


def parse_file(file_path: str, ocr_func=None) -> dict:
    """
    统一文件解析入口

    Args:
        file_path: 文件路径
        ocr_func: OCR 函数（可选）

    Returns:
        解析结果 {"text": str, "format": str, "metadata": dict}
    """
    ext = get_file_extension(file_path)
    format_type = get_format_type(ext)

    result = {
        "text": "",
        "format": format_type,
        "metadata": {}
    }

    if format_type == "pdf":
        pdf_result = parse_pdf(file_path, ocr_func)
        result["text"] = pdf_result["text"]
        result["needs_ocr"] = pdf_result["needs_ocr"]

    elif format_type == "docx":
        # 区分 .doc 和 .docx
        if ext == ".doc":
            result["text"] = parse_doc(file_path)
        else:
            result["text"] = parse_docx(file_path)

    elif format_type == "txt":
        result["text"] = parse_txt(file_path)

    elif format_type == "image":
        result["metadata"] = parse_image(file_path)
        result["needs_ocr"] = True

    return result
