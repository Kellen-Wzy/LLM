"""文本相似度计算"""

from difflib import SequenceMatcher


def calculate_similarity(text1: str, text2: str) -> float:
    """
    计算两段文本的相似度

    Args:
        text1: 文本1
        text2: 文本2

    Returns:
        相似度分数 (0.0 - 1.0)
    """
    if not text1 or not text2:
        return 0.0

    # 清理文本，移除空白字符
    t1 = text1.strip()
    t2 = text2.strip()

    if t1 == t2:
        return 1.0

    # 使用 SequenceMatcher 计算相似度
    return SequenceMatcher(None, t1, t2).ratio()


def merge_and_deduplicate(text1: str, text2: str) -> str:
    """
    合并两段文本并去重

    Args:
        text1: OCR 结果
        text2: LLM 结果

    Returns:
        合并后的文本
    """
    if not text1:
        return text2
    if not text2:
        return text1

    # 按行分割
    lines1 = text1.strip().split('\n')
    lines2 = text2.strip().split('\n')

    # 合并并去重（保持顺序）
    seen = set()
    merged = []

    for line in lines2:  # 优先保留 LLM 结果（结构化更好）
        line = line.strip()
        if line and line not in seen:
            seen.add(line)
            merged.append(line)

    for line in lines1:  # 补充 OCR 中的独有内容
        line = line.strip()
        if line and line not in seen:
            seen.add(line)
            merged.append(line)

    return '\n'.join(merged)
