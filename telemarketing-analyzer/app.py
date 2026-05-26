import os
import uuid
import time
import threading
from flask import Flask, request, jsonify, send_file, render_template
from config import HOST, PORT, DEBUG, UPLOAD_FOLDER, OUTPUT_FOLDER, ALLOWED_EXTENSIONS, MAX_FILE_SIZE
from file_parser import parse_file
from data_analyzer import analyze
from ai_analyst import analyze as ai_analyze
from chart_generator import generate as gen_charts
from report_exporter import export as export_report
from product_researcher import research as do_research
from product_researcher import export_report as export_research

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = MAX_FILE_SIZE

# 任务存储（内存）
tasks = {}

# 各步骤的进度占比
STEP_PROGRESS = {
    "parsing": (0, 20),
    "analyzing": (20, 40),
    "ai_analyzing": (40, 70),
    "charting": (70, 85),
    "exporting": (85, 100),
}


def allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def _format_time(seconds: float) -> str:
    """格式化时间显示"""
    if seconds < 60:
        return f"{seconds:.0f}秒"
    elif seconds < 3600:
        return f"{seconds // 60:.0f}分{seconds % 60:.0f}秒"
    else:
        return f"{seconds // 3600:.0f}时{(seconds % 3600) // 60:.0f}分"


def run_analysis(task_id: str, file_path: str, output_dir: str):
    """后台执行完整分析流程"""
    task = tasks[task_id]
    task["start_time"] = time.time()
    task["step_times"] = {}

    try:
        # 步骤1：文件解析
        task["status"] = "parsing"
        task["message"] = "正在解析文件..."
        step_start = time.time()
        df, data_summary = parse_file(file_path)
        task["step_times"]["parsing"] = time.time() - step_start
        task["data_summary"] = data_summary

        # 步骤2：数据分析
        task["status"] = "analyzing"
        task["message"] = "正在统计数据..."
        step_start = time.time()
        analysis_result = analyze(df)
        task["step_times"]["analyzing"] = time.time() - step_start
        task["analysis_result"] = analysis_result

        # 步骤3：AI 分析
        task["status"] = "ai_analyzing"
        task["message"] = "正在进行 AI 深度分析..."
        step_start = time.time()
        ai_result = ai_analyze(data_summary, analysis_result)
        task["step_times"]["ai_analyzing"] = time.time() - step_start
        task["ai_result"] = ai_result

        # 步骤4：生成图表
        task["status"] = "charting"
        task["message"] = "正在生成图表..."
        step_start = time.time()
        charts_dir = os.path.join(output_dir, "charts")
        chart_files = gen_charts(df, analysis_result, charts_dir)
        task["step_times"]["charting"] = time.time() - step_start
        task["chart_files"] = chart_files

        # 步骤5：生成默认文本报告
        task["status"] = "exporting"
        task["message"] = "正在生成报告..."
        step_start = time.time()
        txt_path = export_report(analysis_result, ai_result, chart_files, output_dir, "txt")
        task["step_times"]["exporting"] = time.time() - step_start
        task["txt_report"] = txt_path

        task["status"] = "done"
        task["message"] = "分析完成"
        task["total_time"] = time.time() - task["start_time"]

    except Exception as e:
        task["status"] = "error"
        task["message"] = f"分析失败: {str(e)}"
        task["progress"] = 0


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/analyze", methods=["POST"])
def api_analyze():
    if "file" not in request.files:
        return jsonify({"error": "未选择文件"}), 400

    file = request.files["file"]
    if file.filename == "":
        return jsonify({"error": "未选择文件"}), 400

    if not allowed_file(file.filename):
        return jsonify({"error": f"不支持的文件格式，仅支持: {', '.join(ALLOWED_EXTENSIONS)}"}), 400

    task_id = str(uuid.uuid4())[:8]
    upload_dir = os.path.join(UPLOAD_FOLDER, task_id)
    output_dir = os.path.join(OUTPUT_FOLDER, task_id)
    os.makedirs(upload_dir, exist_ok=True)
    os.makedirs(output_dir, exist_ok=True)

    ext = file.filename.rsplit(".", 1)[1].lower()
    file_path = os.path.join(upload_dir, f"data.{ext}")
    file.save(file_path)

    tasks[task_id] = {
        "task_id": task_id,
        "status": "starting",
        "progress": 0,
        "message": "正在启动分析...",
        "start_time": time.time(),
        "step_times": {},
        "file_path": file_path,
        "output_dir": output_dir,
        "data_summary": None,
        "analysis_result": None,
        "ai_result": None,
        "chart_files": [],
        "txt_report": None,
    }

    thread = threading.Thread(target=run_analysis, args=(task_id, file_path, output_dir))
    thread.daemon = True
    thread.start()

    return jsonify({"task_id": task_id})


@app.route("/api/progress/<task_id>")
def api_progress(task_id: str):
    task = tasks.get(task_id)
    if not task:
        return jsonify({"error": "任务不存在"}), 404

    status = task["status"]
    elapsed = time.time() - task.get("start_time", time.time())

    # 计算进度百分比
    if status == "done":
        progress = 100
    elif status == "error":
        progress = 0
    elif status in STEP_PROGRESS:
        lo, hi = STEP_PROGRESS[status]
        progress = lo + (hi - lo) * 0.5  # 当前步骤进行中，算一半
    else:
        progress = 5

    # 估算剩余时间
    estimated_remaining = None
    if status == "done":
        estimated_remaining = 0
    elif status not in ("error", "starting") and progress > 5:
        # 根据已完成步骤的平均速度推算
        completed_steps = len(task.get("step_times", {}))
        if completed_steps > 0:
            avg_time_per_step = elapsed / completed_steps
            total_steps = 5
            remaining_steps = total_steps - completed_steps
            estimated_remaining = avg_time_per_step * remaining_steps

    return jsonify({
        "task_id": task_id,
        "status": status,
        "progress": round(progress, 1),
        "message": task["message"],
        "elapsed": _format_time(elapsed),
        "elapsed_seconds": round(elapsed, 1),
        "estimated_remaining": _format_time(estimated_remaining) if estimated_remaining is not None else "计算中...",
        "total_time": _format_time(task.get("total_time", 0)) if status == "done" else None,
    })


@app.route("/api/result/<task_id>")
def api_result(task_id: str):
    task = tasks.get(task_id)
    if not task:
        return jsonify({"error": "任务不存在"}), 404
    if task["status"] != "done":
        return jsonify({"error": "分析尚未完成"}), 400

    txt_content = ""
    if task["txt_report"] and os.path.exists(task["txt_report"]):
        with open(task["txt_report"], "r", encoding="utf-8") as f:
            txt_content = f.read()

    chart_names = [os.path.basename(f) for f in task["chart_files"]]

    return jsonify({
        "task_id": task_id,
        "data_summary": task["data_summary"],
        "analysis": task["ai_result"]["analysis"],
        "suggestions": task["ai_result"]["suggestions"],
        "txt_report": txt_content,
        "charts": chart_names,
        "total_time": _format_time(task.get("total_time", 0)),
    })


@app.route("/api/chart/<task_id>/<filename>")
def api_chart(task_id: str, filename: str):
    chart_path = os.path.join(OUTPUT_FOLDER, task_id, "charts", filename)
    if not os.path.exists(chart_path):
        return jsonify({"error": "图表不存在"}), 404
    return send_file(chart_path, mimetype="image/png")


@app.route("/api/export/<task_id>")
def api_export(task_id: str):
    task = tasks.get(task_id)
    if not task:
        return jsonify({"error": "任务不存在"}), 404
    if task["status"] != "done":
        return jsonify({"error": "分析尚未完成"}), 400

    fmt = request.args.get("format", "txt")
    if fmt not in ("txt", "pdf", "ppt"):
        return jsonify({"error": "不支持的格式"}), 400

    output_dir = task["output_dir"]

    if fmt == "txt" and task["txt_report"]:
        return send_file(task["txt_report"], as_attachment=True,
                         download_name=f"report_{task_id}.txt")

    file_path = export_report(
        task["analysis_result"], task["ai_result"],
        task["chart_files"], output_dir, fmt
    )
    ext_map = {"pdf": "pdf", "ppt": "pptx"}
    return send_file(file_path, as_attachment=True,
                     download_name=f"report_{task_id}.{ext_map[fmt]}")


# ==================== 商品调研 ====================

research_tasks = {}


def run_research(task_id: str, input_text: str, image_base64: str = None, image_media_type: str = None, output_dir: str = ""):
    """后台执行商品调研"""
    task = research_tasks[task_id]
    task["start_time"] = time.time()

    try:
        task["status"] = "researching"
        task["message"] = "正在进行市场调研（12大模块），请稍候..."
        report = do_research(input_text, image_base64, image_media_type)
        task["report"] = report

        task["status"] = "exporting"
        task["message"] = "正在生成报告..."
        txt_path = export_research(report, output_dir, "txt")
        task["txt_report"] = txt_path

        task["status"] = "done"
        task["message"] = "调研完成"
        task["total_time"] = time.time() - task["start_time"]

    except Exception as e:
        task["status"] = "error"
        task["message"] = f"调研失败: {str(e)}"


@app.route("/api/research", methods=["POST"])
def api_research():
    """商品调研接口"""
    input_text = request.form.get("text", "").strip()
    image_base64 = None
    image_media_type = None

    # 处理图片上传
    if "image" in request.files:
        img_file = request.files["image"]
        if img_file.filename:
            import base64
            img_bytes = img_file.read()
            image_base64 = base64.b64encode(img_bytes).decode("utf-8")
            # 判断图片类型
            ext = img_file.filename.rsplit(".", 1)[-1].lower()
            mime_map = {"jpg": "image/jpeg", "jpeg": "image/jpeg", "png": "image/png", "gif": "image/gif", "webp": "image/webp"}
            image_media_type = mime_map.get(ext, "image/jpeg")

    if not input_text and not image_base64:
        return jsonify({"error": "请输入品类名称或上传商品图片"}), 400

    task_id = "r_" + str(uuid.uuid4())[:6]
    output_dir = os.path.join(OUTPUT_FOLDER, task_id)
    os.makedirs(output_dir, exist_ok=True)

    research_tasks[task_id] = {
        "task_id": task_id,
        "status": "starting",
        "message": "正在启动调研...",
        "start_time": time.time(),
        "report": None,
        "txt_report": None,
        "total_time": None,
    }

    thread = threading.Thread(
        target=run_research,
        args=(task_id, input_text, image_base64, image_media_type, output_dir),
    )
    thread.daemon = True
    thread.start()

    return jsonify({"task_id": task_id})


@app.route("/api/research/progress/<task_id>")
def api_research_progress(task_id: str):
    task = research_tasks.get(task_id)
    if not task:
        return jsonify({"error": "任务不存在"}), 404

    elapsed = time.time() - task.get("start_time", time.time())
    status = task["status"]

    if status == "done":
        progress = 100
        remaining = 0
    elif status == "error":
        progress = 0
        remaining = None
    else:
        # 调研是单步任务，根据时间估算
        progress = min(90, int(elapsed / 90 * 100))  # 假设约90秒
        remaining = max(0, 90 - elapsed) if elapsed < 90 else 10

    return jsonify({
        "task_id": task_id,
        "status": status,
        "progress": progress,
        "message": task["message"],
        "elapsed": _format_time(elapsed),
        "estimated_remaining": _format_time(remaining) if remaining is not None else "计算中...",
        "total_time": _format_time(task.get("total_time", 0)) if status == "done" else None,
    })


@app.route("/api/research/result/<task_id>")
def api_research_result(task_id: str):
    task = research_tasks.get(task_id)
    if not task:
        return jsonify({"error": "任务不存在"}), 404
    if task["status"] != "done":
        return jsonify({"error": "调研尚未完成"}), 400

    return jsonify({
        "task_id": task_id,
        "report": task["report"],
        "total_time": _format_time(task.get("total_time", 0)),
    })


@app.route("/api/research/export/<task_id>")
def api_research_export(task_id: str):
    task = research_tasks.get(task_id)
    if not task:
        return jsonify({"error": "任务不存在"}), 404
    if task["status"] != "done":
        return jsonify({"error": "调研尚未完成"}), 400

    fmt = request.args.get("format", "txt")
    if fmt not in ("txt", "pdf", "ppt"):
        return jsonify({"error": "不支持的格式"}), 400

    output_dir = os.path.join(OUTPUT_FOLDER, task_id)

    if fmt == "txt" and task["txt_report"]:
        return send_file(task["txt_report"], as_attachment=True,
                         download_name=f"research_{task_id}.txt")

    file_path = export_research(task["report"], output_dir, fmt)
    ext_map = {"pdf": "pdf", "ppt": "pptx"}
    return send_file(file_path, as_attachment=True,
                     download_name=f"research_{task_id}.{ext_map[fmt]}")


if __name__ == "__main__":
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
    os.makedirs(OUTPUT_FOLDER, exist_ok=True)
    print(f"数据分析专家系统启动中...")
    print(f"访问地址: http://{HOST}:{PORT}")
    app.run(host=HOST, port=PORT, debug=DEBUG)
