"""文件工具函数"""

import hashlib
import uuid
from pathlib import Path
from config import SUPPORTED_EXTENSIONS, ARCHIVE_EXTENSIONS


def generate_id() -> str:
    """生成 UUID"""
    return str(uuid.uuid4())


def get_file_hash(file_path: str) -> str:
    """计算文件 MD5 哈希"""
    hash_md5 = hashlib.md5()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(4096), b""):
            hash_md5.update(chunk)
    return hash_md5.hexdigest()


def get_file_extension(filename: str) -> str:
    """获取文件扩展名（小写）"""
    return Path(filename).suffix.lower()


def is_supported_file(filename: str) -> bool:
    """检查文件是否为支持的格式"""
    ext = get_file_extension(filename)
    return ext in SUPPORTED_EXTENSIONS


def is_archive(filename: str) -> bool:
    """检查文件是否为压缩包"""
    ext = get_file_extension(filename)
    return ext in ARCHIVE_EXTENSIONS


def get_format_type(extension: str) -> str:
    """根据扩展名获取文件类型"""
    ext = extension.lower()
    if ext == ".pdf":
        return "pdf"
    elif ext in (".docx", ".doc"):
        return "docx"
    elif ext == ".txt":
        return "txt"
    elif ext in (".png", ".jpg", ".jpeg", ".bmp"):
        return "image"
    return "unknown"


def sanitize_filename(filename: str) -> str:
    """清理文件名，移除特殊字符"""
    import re
    # 只保留字母、数字、中文、下划线、连字符、点
    clean = re.sub(r'[^\w一-鿿\-\.]', '_', filename)
    # 移除连续的下划线
    clean = re.sub(r'_+', '_', clean)
    return clean.strip('_')
