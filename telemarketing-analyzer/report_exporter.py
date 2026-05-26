import os
from datetime import datetime
from pptx import Presentation
from pptx.util import Inches


def export(analysis_result: dict, ai_result: dict, chart_files: list[str],
           output_dir: str, fmt: str = "txt") -> str:
    os.makedirs(output_dir, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    if fmt == "txt":
        return _export_txt(analysis_result, ai_result, chart_files, output_dir, timestamp)
    elif fmt == "pdf":
        return _export_pdf(analysis_result, ai_result, chart_files, output_dir, timestamp)
    elif fmt == "ppt":
        return _export_ppt(analysis_result, ai_result, chart_files, output_dir, timestamp)
    else:
        raise ValueError(f"不支持的导出格式: {fmt}")


def _export_txt(analysis_result: dict, ai_result: dict, chart_files: list[str],
                output_dir: str, timestamp: str) -> str:
    overview = analysis_result.get("overview", {})
    basic_stats = analysis_result.get("basic_stats", {})
    categorical_stats = analysis_result.get("categorical_stats", {})
    percentage_stats = analysis_result.get("percentage_stats", {})
    outliers = analysis_result.get("outliers", {})
    col_types = analysis_result.get("column_types", {})

    lines = []
    lines.append("=" * 50)
    lines.append("数据分析报告")
    lines.append(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append("=" * 50)
    lines.append("")

    lines.append("一、数据概览")
    lines.append(f"  数据量: {overview.get('rows', 'N/A')} 行 x {overview.get('cols', 'N/A')} 列")
    lines.append(f"  缺失率: {overview.get('total_missing_pct', 0)}%")
    type_summary = overview.get("type_summary", {})
    for t, cols in type_summary.items():
        lines.append(f"  {t}列: {', '.join(cols)}")
    lines.append("")

    if isinstance(basic_stats, dict) and "message" not in basic_stats:
        lines.append("二、数值列统计")
        for col, stats in basic_stats.items():
            lines.append(f"  [{col}]")
            lines.append(f"    均值: {stats['mean']}, 中位数: {stats['median']}, 标准差: {stats['std']}")
            lines.append(f"    范围: {stats['min']} ~ {stats['max']}")
        lines.append("")

    if isinstance(categorical_stats, dict) and "message" not in categorical_stats:
        lines.append("三、分类列统计")
        for col, info in categorical_stats.items():
            lines.append(f"  [{col}] 类别数: {info['unique_count']}")
            for val, cnt in info["top_values"].items():
                lines.append(f"    {val}: {cnt}")
        lines.append("")

    if isinstance(percentage_stats, dict) and "message" not in percentage_stats:
        lines.append("四、百分比指标")
        for col, stats in percentage_stats.items():
            lines.append(f"  [{col}] 均值: {stats['mean']}%, 范围: {stats['min']}% ~ {stats['max']}%")
        lines.append("")

    if isinstance(outliers, dict) and "message" not in outliers:
        lines.append("五、异常值检测")
        for col, info in outliers.items():
            lines.append(f"  [{col}] 异常值: {info['count']}个 ({info['percentage']}%)")
            lines.append(f"    正常范围: {info['lower_bound']} ~ {info['upper_bound']}")
        lines.append("")

    lines.append("六、AI 分析解读")
    lines.append(ai_result.get("analysis", "暂无"))
    lines.append("")

    lines.append("七、优化建议")
    lines.append(ai_result.get("suggestions", "暂无"))
    lines.append("")

    if chart_files:
        lines.append("八、分析图表")
        for f in chart_files:
            lines.append(f"  - {os.path.basename(f)}")
        lines.append("")

    lines.append("=" * 50)
    lines.append("报告结束")
    lines.append("=" * 50)

    path = os.path.join(output_dir, f"report_{timestamp}.txt")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    return path


def _export_pdf(analysis_result: dict, ai_result: dict, chart_files: list[str],
                output_dir: str, timestamp: str) -> str:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import cm
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib import colors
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

    path = os.path.join(output_dir, f"report_{timestamp}.pdf")
    doc = SimpleDocTemplate(path, pagesize=A4, topMargin=2 * cm, bottomMargin=2 * cm)

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("CNTitle", parent=styles["Title"], fontName=cn_font, fontSize=20)
    heading_style = ParagraphStyle("CNHeading", parent=styles["Heading2"], fontName=cn_font, fontSize=14)
    body_style = ParagraphStyle("CNBody", parent=styles["Normal"], fontName=cn_font, fontSize=10, leading=16)

    story = []
    overview = analysis_result.get("overview", {})
    basic_stats = analysis_result.get("basic_stats", {})
    percentage_stats = analysis_result.get("percentage_stats", {})

    story.append(Paragraph("数据分析报告", title_style))
    story.append(Spacer(1, 0.5 * cm))
    story.append(Paragraph(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", body_style))
    story.append(Spacer(1, 1 * cm))

    story.append(Paragraph("一、数据概览", heading_style))
    overview_data = [
        ["指标", "值"],
        ["数据量", f"{overview.get('rows', 'N/A')} 行 x {overview.get('cols', 'N/A')} 列"],
        ["缺失率", f"{overview.get('total_missing_pct', 0)}%"],
    ]
    t = Table(overview_data, colWidths=[4 * cm, 10 * cm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.grey),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
        ("FONTNAME", (0, 0), (-1, -1), cn_font),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
    ]))
    story.append(t)
    story.append(Spacer(1, 0.5 * cm))

    if isinstance(basic_stats, dict) and "message" not in basic_stats:
        story.append(Paragraph("二、数值列统计", heading_style))
        for col, stats in basic_stats.items():
            story.append(Paragraph(f"<b>{col}</b>: 均值={stats['mean']}, 中位数={stats['median']}, 范围={stats['min']}~{stats['max']}", body_style))
        story.append(Spacer(1, 0.3 * cm))

    if chart_files:
        story.append(Paragraph("三、分析图表", heading_style))
        for cf in chart_files:
            if os.path.exists(cf):
                img = Image(cf, width=15 * cm, height=10 * cm)
                story.append(img)
                story.append(Spacer(1, 0.3 * cm))

    story.append(Paragraph("四、AI 分析解读", heading_style))
    for para in ai_result.get("analysis", "").split("\n"):
        if para.strip():
            story.append(Paragraph(para.strip(), body_style))
    story.append(Spacer(1, 0.3 * cm))

    story.append(Paragraph("五、优化建议", heading_style))
    for para in ai_result.get("suggestions", "").split("\n"):
        if para.strip():
            story.append(Paragraph(para.strip(), body_style))

    doc.build(story)
    return path


def _export_ppt(analysis_result: dict, ai_result: dict, chart_files: list[str],
                output_dir: str, timestamp: str) -> str:
    prs = Presentation()
    overview = analysis_result.get("overview", {})
    basic_stats = analysis_result.get("basic_stats", {})
    percentage_stats = analysis_result.get("percentage_stats", {})

    # 封面
    slide = prs.slides.add_slide(prs.slide_layouts[0])
    slide.shapes.title.text = "数据分析报告"
    slide.placeholders[1].text = f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"

    # 数据概览
    slide = prs.slides.add_slide(prs.slide_layouts[1])
    slide.shapes.title.text = "数据概览"
    body = slide.placeholders[1]
    lines = [
        f"数据量: {overview.get('rows', 'N/A')} 行 x {overview.get('cols', 'N/A')} 列",
        f"缺失率: {overview.get('total_missing_pct', 0)}%",
        f"列名: {', '.join(overview.get('columns', []))}",
    ]
    body.text = "\n".join(lines)

    # 数值统计
    if isinstance(basic_stats, dict) and "message" not in basic_stats:
        slide = prs.slides.add_slide(prs.slide_layouts[1])
        slide.shapes.title.text = "数值列统计"
        body = slide.placeholders[1]
        stat_lines = []
        for col, stats in basic_stats.items():
            stat_lines.append(f"{col}: 均值={stats['mean']}, 中位数={stats['median']}, 范围={stats['min']}~{stats['max']}")
        body.text = "\n".join(stat_lines)

    # 百分比指标
    if isinstance(percentage_stats, dict) and "message" not in percentage_stats:
        slide = prs.slides.add_slide(prs.slide_layouts[1])
        slide.shapes.title.text = "百分比指标"
        body = slide.placeholders[1]
        pct_lines = []
        for col, stats in percentage_stats.items():
            pct_lines.append(f"{col}: 均值={stats['mean']}%, 范围={stats['min']}%~{stats['max']}%")
        body.text = "\n".join(pct_lines)

    # 图表页
    for cf in chart_files:
        if os.path.exists(cf):
            slide = prs.slides.add_slide(prs.slide_layouts[5])
            txBox = slide.shapes.add_textbox(Inches(0.5), Inches(0.3), Inches(9), Inches(0.5))
            txBox.text_frame.text = os.path.basename(cf).replace(".png", "").replace("chart_", "图表 ")
            slide.shapes.add_picture(cf, Inches(0.5), Inches(1.2), Inches(9), Inches(5.5))

    # AI 分析
    slide = prs.slides.add_slide(prs.slide_layouts[1])
    slide.shapes.title.text = "AI 分析解读"
    body = slide.placeholders[1]
    analysis_text = ai_result.get("analysis", "暂无")
    body.text = analysis_text[:2000] + ("..." if len(analysis_text) > 2000 else "")

    # 优化建议
    slide = prs.slides.add_slide(prs.slide_layouts[1])
    slide.shapes.title.text = "优化建议"
    body = slide.placeholders[1]
    suggestions_text = ai_result.get("suggestions", "暂无")
    body.text = suggestions_text[:2000] + ("..." if len(suggestions_text) > 2000 else "")

    # 结尾
    slide = prs.slides.add_slide(prs.slide_layouts[0])
    slide.shapes.title.text = "感谢阅读"
    slide.placeholders[1].text = "报告由数据分析专家系统自动生成"

    path = os.path.join(output_dir, f"report_{timestamp}.pptx")
    prs.save(path)
    return path
