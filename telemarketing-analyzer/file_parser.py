import os
import pandas as pd
from PyPDF2 import PdfReader


def parse_file(file_path: str) -> tuple[pd.DataFrame, str]:
    """
    解析文件，返回 (DataFrame, 数据摘要)
    支持格式：CSV, Excel, PDF, TXT
    """
    ext = os.path.splitext(file_path)[1].lower()

    if ext == ".csv":
        df = _parse_csv(file_path)
    elif ext in (".xlsx", ".xls"):
        df = _parse_excel(file_path)
    elif ext == ".pdf":
        df = _parse_pdf(file_path)
    elif ext == ".txt":
        df = _parse_txt(file_path)
    else:
        raise ValueError(f"不支持的文件格式: {ext}")

    summary = _generate_summary(df)
    return df, summary


def _parse_csv(file_path: str) -> pd.DataFrame:
    """解析 CSV 文件，自动检测编码"""
    encodings = ["utf-8", "gbk", "gb2312", "utf-8-sig", "latin1"]
    for enc in encodings:
        try:
            return pd.read_csv(file_path, encoding=enc)
        except (UnicodeDecodeError, pd.errors.ParserError):
            continue
    raise ValueError("无法解析 CSV 文件，编码格式不支持")


def _parse_excel(file_path: str) -> pd.DataFrame:
    """解析 Excel 文件，多 sheet 取第一个"""
    return pd.read_excel(file_path, sheet_name=0)


def _parse_pdf(file_path: str) -> pd.DataFrame:
    """
    解析 PDF 中的表格数据
    仅支持文字型 PDF 中的结构化表格
    """
    reader = PdfReader(file_path)
    all_lines = []
    for page in reader.pages:
        text = page.extract_text()
        if text:
            all_lines.extend(text.strip().split("\n"))

    if not all_lines:
        raise ValueError("PDF 中未提取到文字内容")

    # 尝试用常见分隔符解析
    for sep in ["\t", ",", "|", ";"]:
        parsed_rows = []
        for line in all_lines:
            parts = [p.strip() for p in line.split(sep) if p.strip()]
            if len(parts) > 1:
                parsed_rows.append(parts)
        if len(parsed_rows) > 1:
            header = parsed_rows[0]
            data = parsed_rows[1:]
            # 确保每行列数一致
            max_cols = max(len(row) for row in data)
            data = [row + [""] * (max_cols - len(row)) for row in data]
            header = header + [f"列{i+1}" for i in range(len(header), max_cols)]
            return pd.DataFrame(data, columns=header[:max_cols])

    raise ValueError("无法从 PDF 中解析出结构化表格数据")


def _parse_txt(file_path: str) -> pd.DataFrame:
    """
    解析 TXT 文件，自动识别分隔符
    """
    encodings = ["utf-8", "gbk", "gb2312", "latin1"]
    content = None
    for enc in encodings:
        try:
            with open(file_path, "r", encoding=enc) as f:
                content = f.read()
            break
        except UnicodeDecodeError:
            continue

    if content is None:
        raise ValueError("无法读取 TXT 文件，编码格式不支持")

    lines = content.strip().split("\n")
    if not lines:
        raise ValueError("TXT 文件为空")

    # 尝试不同分隔符
    for sep in ["\t", ",", "|", ";"]:
        parsed_rows = []
        for line in lines:
            parts = [p.strip() for p in line.split(sep) if p.strip()]
            if len(parts) > 1:
                parsed_rows.append(parts)
        if len(parsed_rows) > 1:
            header = parsed_rows[0]
            data = parsed_rows[1:]
            max_cols = max(len(row) for row in data)
            data = [row + [""] * (max_cols - len(row)) for row in data]
            header = header + [f"列{i+1}" for i in range(len(header), max_cols)]
            return pd.DataFrame(data, columns=header[:max_cols])

    # 如果无法用分隔符解析，尝试用空白分隔
    parsed_rows = []
    for line in lines:
        parts = line.split()
        if len(parts) > 1:
            parsed_rows.append(parts)
    if len(parsed_rows) > 1:
        header = parsed_rows[0]
        data = parsed_rows[1:]
        max_cols = max(len(row) for row in data)
        data = [row + [""] * (max_cols - len(row)) for row in data]
        header = header + [f"列{i+1}" for i in range(len(header), max_cols)]
        return pd.DataFrame(data, columns=header[:max_cols])

    raise ValueError("无法从 TXT 文件中解析出结构化数据")


def _generate_summary(df: pd.DataFrame) -> str:
    """生成数据摘要"""
    lines = []
    lines.append(f"数据维度: {df.shape[0]} 行 x {df.shape[1]} 列")
    lines.append(f"列名: {list(df.columns)}")
    lines.append("")
    lines.append("各列数据类型:")
    for col in df.columns:
        dtype = df[col].dtype
        non_null = df[col].notna().sum()
        lines.append(f"  - {col}: {dtype} (非空: {non_null}/{len(df)})")
    lines.append("")
    lines.append("前5行数据预览:")
    lines.append(df.head().to_string())
    return "\n".join(lines)
