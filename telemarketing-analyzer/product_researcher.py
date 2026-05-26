import os
import base64
import requests
from config import API_BASE_URL, API_KEY, MODEL_NAME


SYSTEM_PROMPT = """你是一位资深海外电商代运营专家，拥有10年以上跨境电商运营经验，精通Amazon、Shopify、TikTok Shop等平台运营。
请根据用户提供的品类信息，按照以下12个维度进行全面的市场调研分析，输出一份结构化的调研报告。

每个模块需要：给出具体可执行的建议、引用行业数据或经验数据、标注优先级（高/中/低）。
如果用户提供了商品图片，请先识别商品品类和特征，再进行分析。"""


def research(input_text: str, image_base64: str = None, image_media_type: str = None) -> str:
    """
    执行商品调研
    input_text: 品类名称或描述
    image_base64: 商品图片的 base64 编码（可选）
    image_media_type: 图片MIME类型（可选）
    返回: 完整调研报告文本
    """
    user_prompt = _build_research_prompt(input_text)
    return _call_api(user_prompt, image_base64, image_media_type)


def _call_api(user_prompt: str, image_base64: str = None, image_media_type: str = None) -> str:
    url = f"{API_BASE_URL}/v1/messages"
    headers = {
        "x-api-key": API_KEY,
        "anthropic-version": "2023-06-01",
        "content-type": "application/json",
    }

    # 构建消息内容
    if image_base64 and image_media_type:
        content = [
            {
                "type": "image",
                "source": {
                    "type": "base64",
                    "media_type": image_media_type,
                    "data": image_base64,
                },
            },
            {"type": "text", "text": user_prompt},
        ]
    else:
        content = user_prompt

    payload = {
        "model": MODEL_NAME,
        "max_tokens": 8000,
        "system": SYSTEM_PROMPT,
        "messages": [{"role": "user", "content": content}],
    }

    try:
        resp = requests.post(url, headers=headers, json=payload, timeout=180)
        resp.raise_for_status()
        data = resp.json()
        if "content" in data and isinstance(data["content"], list):
            for item in data["content"]:
                if item.get("type") == "text":
                    return item.get("text", "调研生成失败")
            for item in data["content"]:
                if item.get("type") != "thinking":
                    return item.get("text", str(item))
            return "调研生成失败"
        return str(data)
    except requests.exceptions.RequestException as e:
        return f"API 调用失败: {str(e)}"


def _build_research_prompt(input_text: str) -> str:
    return f"""请对"{input_text}"这个品类进行完整的海外电商市场调研，按以下12个模块输出报告：

## 模块1：市场调研与选品分析
- 品类市场规模估算（全球/美国/欧洲）
- 目标市场需求分析
- 竞争程度评估（红海/蓝海）
- 差异化选品建议

## 模块2：Listing优化与SEO建议
- 标题结构建议
- 核心关键词和长尾词推荐（至少10个）
- Bullet Points卖点框架（5条）
- A+页面内容建议

## 模块3：定价策略
- 建议价格区间
- 竞品定价参考
- 新品期/成长期/成熟期定价策略
- 促销方案建议

## 模块4：库存与供应链建议
- 备货量建议
- 供应商渠道推荐
- 物流方案（FBA/FBM、海运/空运）
- 安全库存计算

## 模块5：评价管理策略
- 评价获取计划
- 差评应对预案
- 竞品评价分析方向

## 模块6：竞品监控方案
- 监控维度
- 推荐监控工具
- 响应机制

## 模块7：广告投放策略
- 广告类型选择
- 关键词策略
- 预算分配建议
- 分阶段广告计划

## 模块8：品牌建设建议
- 品牌注册路径
- 品牌旗舰店规划
- 社交媒体运营建议

## 模块9：客户关系管理
- 邮件营销策略
- 客户分层方案
- 复购提升策略

## 模块10：利润核算与合规风控
- 利润核算公式和示例（假设售价$29.99）
- 常见利润陷阱
- 合规认证要求
- 知识产权风险提示

## 模块11：爆款分析
- 爆款文案拆解：标题结构、卖点提炼、情感触发词、CTA设计
- 设计图风格分析：主图构图、配色方案、场景风格
- 带货视频特征：视频时长、开头hook、展示节奏、BGM风格
- 引流渠道分析：主要流量来源、内容形式、达人合作策略

## 模块12：AI创作提示词
请生成以下提示词（可直接复制使用）：

### 商品设计图提示词
1. 主图提示词（白底产品图，适配Midjourney/DALL-E）
2. 场景图提示词（使用场景展示）
3. 社交媒体素材提示词（Instagram/TikTok风格）

### 带货视频提示词（适配Seedance 2.0）
1. 产品展示视频提示词（包含：镜头运动、画面描述、时长节奏）
2. 使用场景视频提示词
3. 开箱/评测风格视频提示词

请用中文撰写，内容要具体、可执行。"""

## 报告导出（复用 report_exporter 的导出逻辑）
def export_report(report_text: str, output_dir: str, fmt: str = "txt") -> str:
    """导出调研报告"""
    from datetime import datetime

    os.makedirs(output_dir, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    if fmt == "txt":
        path = os.path.join(output_dir, f"research_{timestamp}.txt")
        with open(path, "w", encoding="utf-8") as f:
            f.write(report_text)
        return path

    elif fmt == "pdf":
        return _export_pdf(report_text, output_dir, timestamp)

    elif fmt == "ppt":
        return _export_ppt(report_text, output_dir, timestamp)

    raise ValueError(f"不支持的格式: {fmt}")


def _export_pdf(report_text: str, output_dir: str, timestamp: str) -> str:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import cm
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    font_paths = [
        ("SimHei", "C:/Windows/Fonts/simhei.ttf"),
        ("MicrosoftYaHei", "C:/Windows/Fonts/msyh.ttc"),
    ]
    cn_font = "Helvetica"
    for name, fpath in font_paths:
        if os.path.exists(fpath):
            try:
                pdfmetrics.registerFont(TTFont(name, fpath))
                cn_font = name
                break
            except Exception:
                continue

    path = os.path.join(output_dir, f"research_{timestamp}.pdf")
    doc = SimpleDocTemplate(path, pagesize=A4, topMargin=2 * cm, bottomMargin=2 * cm)

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("CNTitle", parent=styles["Title"], fontName=cn_font, fontSize=18)
    heading_style = ParagraphStyle("CNHeading", parent=styles["Heading2"], fontName=cn_font, fontSize=13)
    body_style = ParagraphStyle("CNBody", parent=styles["Normal"], fontName=cn_font, fontSize=10, leading=16)

    story = []
    story.append(Paragraph("商品市场调研报告", title_style))
    story.append(Spacer(1, 0.5 * cm))

    for line in report_text.split("\n"):
        line = line.strip()
        if not line:
            story.append(Spacer(1, 0.2 * cm))
        elif line.startswith("##"):
            story.append(Paragraph(line.replace("##", "").strip(), heading_style))
        elif line.startswith("#"):
            story.append(Paragraph(line.replace("#", "").strip(), heading_style))
        else:
            story.append(Paragraph(line, body_style))

    doc.build(story)
    return path


def _export_ppt(report_text: str, output_dir: str, timestamp: str) -> str:
    from pptx import Presentation
    from pptx.util import Inches

    prs = Presentation()

    # 封面
    slide = prs.slides.add_slide(prs.slide_layouts[0])
    slide.shapes.title.text = "商品市场调研报告"
    from datetime import datetime
    slide.placeholders[1].text = f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"

    # 按 ## 分段生成页面
    sections = []
    current_title = ""
    current_body = []

    for line in report_text.split("\n"):
        line = line.strip()
        if line.startswith("##") or line.startswith("# "):
            if current_title:
                sections.append((current_title, "\n".join(current_body)))
            current_title = line.replace("##", "").replace("#", "").strip()
            current_body = []
        elif line:
            current_body.append(line)

    if current_title:
        sections.append((current_title, "\n".join(current_body)))

    for title, body in sections:
        slide = prs.slides.add_slide(prs.slide_layouts[1])
        slide.shapes.title.text = title[:50]
        slide.placeholders[1].text = body[:2000] + ("..." if len(body) > 2000 else "")

    # 结尾
    slide = prs.slides.add_slide(prs.slide_layouts[0])
    slide.shapes.title.text = "调研完成"
    slide.placeholders[1].text = "报告由数据分析专家系统自动生成"

    path = os.path.join(output_dir, f"research_{timestamp}.pptx")
    prs.save(path)
    return path
