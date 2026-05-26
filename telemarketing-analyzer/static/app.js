// 全局状态
let currentTaskId = null;

// DOM 元素
const uploadArea = document.getElementById("uploadArea");
const fileInput = document.getElementById("fileInput");
const uploadSection = document.getElementById("uploadSection");
const progressSection = document.getElementById("progressSection");
const progressBar = document.getElementById("progressBar");
const progressMessage = document.getElementById("progressMessage");
const elapsedTimeEl = document.getElementById("elapsedTime");
const remainingTimeEl = document.getElementById("remainingTime");
const resultSection = document.getElementById("resultSection");
const reportText = document.getElementById("reportText");
const chartsGrid = document.getElementById("chartsGrid");
const exportSection = document.getElementById("exportSection");

// 文件上传
uploadArea.addEventListener("click", () => fileInput.click());

uploadArea.addEventListener("dragover", (e) => {
    e.preventDefault();
    uploadArea.classList.add("dragover");
});

uploadArea.addEventListener("dragleave", () => {
    uploadArea.classList.remove("dragover");
});

uploadArea.addEventListener("drop", (e) => {
    e.preventDefault();
    uploadArea.classList.remove("dragover");
    const files = e.dataTransfer.files;
    if (files.length > 0) uploadFile(files[0]);
});

fileInput.addEventListener("change", () => {
    if (fileInput.files.length > 0) uploadFile(fileInput.files[0]);
});

// 上传文件并启动分析
async function uploadFile(file) {
    const formData = new FormData();
    formData.append("file", file);

    // 显示进度区域
    progressSection.style.display = "block";
    resultSection.style.display = "none";
    exportSection.style.display = "none";
    updateProgress(0, "正在上传文件...");
    resetSteps();

    try {
        const resp = await fetch("/api/analyze", {
            method: "POST",
            body: formData,
        });
        const data = await resp.json();

        if (data.error) {
            updateProgress(0, "错误: " + data.error);
            return;
        }

        currentTaskId = data.task_id;
        pollProgress();
    } catch (err) {
        updateProgress(0, "上传失败: " + err.message);
    }
}

// 轮询进度
async function pollProgress() {
    if (!currentTaskId) return;

    try {
        const resp = await fetch(`/api/progress/${currentTaskId}`);
        const data = await resp.json();

        updateProgress(data.progress, data.message);
        updateSteps(data.status);
        updateTime(data);

        if (data.status === "done") {
            loadResult();
        } else if (data.status === "error") {
            // 错误已显示在 message 中
        } else {
            setTimeout(pollProgress, 1000);
        }
    } catch (err) {
        setTimeout(pollProgress, 2000);
    }
}

// 更新进度条
function updateProgress(percent, message) {
    progressBar.style.width = percent + "%";
    progressBar.textContent = percent + "%";
    if (message) progressMessage.textContent = message;
}

// 更新步骤状态
function updateSteps(status) {
    const stepMap = {
        starting: 0,
        parsing: 1,
        analyzing: 2,
        ai_analyzing: 3,
        charting: 4,
        exporting: 5,
        done: 6,
    };
    const current = stepMap[status] || 0;

    for (let i = 1; i <= 5; i++) {
        const el = document.getElementById("step" + i);
        el.classList.remove("active", "done");
        if (i < current) {
            el.classList.add("done");
            el.querySelector(".step-icon").textContent = "✓";
        } else if (i === current) {
            el.classList.add("active");
            el.querySelector(".step-icon").textContent = "◉";
        } else {
            el.querySelector(".step-icon").textContent = "○";
        }
    }
}

function resetSteps() {
    for (let i = 1; i <= 5; i++) {
        const el = document.getElementById("step" + i);
        el.classList.remove("active", "done");
        el.querySelector(".step-icon").textContent = "○";
    }
}

// 更新时间显示
function updateTime(data) {
    if (data.elapsed) {
        elapsedTimeEl.textContent = data.elapsed;
    }
    if (data.status === "done") {
        remainingTimeEl.textContent = "已完成";
        if (data.total_time) {
            elapsedTimeEl.textContent = data.total_time;
        }
    } else if (data.estimated_remaining) {
        remainingTimeEl.textContent = data.estimated_remaining;
    }
}

// 加载分析结果
async function loadResult() {
    try {
        const resp = await fetch(`/api/result/${currentTaskId}`);
        const data = await resp.json();

        // 显示文本报告
        reportText.textContent = data.txt_report || "暂无报告";

        // 显示图表
        chartsGrid.innerHTML = "";
        if (data.charts && data.charts.length > 0) {
            data.charts.forEach((chart) => {
                const div = document.createElement("div");
                div.className = "chart-item";
                const img = document.createElement("img");
                img.src = `/api/chart/${currentTaskId}/${chart}`;
                img.alt = chart;
                div.appendChild(img);
                chartsGrid.appendChild(div);
            });
        } else {
            chartsGrid.innerHTML = "<p>暂无图表</p>";
        }

        // 显示结果和导出区域
        resultSection.style.display = "block";
        exportSection.style.display = "block";
    } catch (err) {
        progressMessage.textContent = "加载结果失败: " + err.message;
    }
}

// Tab 切换
document.querySelectorAll(".tab").forEach((tab) => {
    tab.addEventListener("click", () => {
        document.querySelectorAll(".tab").forEach((t) => t.classList.remove("active"));
        document.querySelectorAll(".tab-content").forEach((c) => c.classList.remove("active"));
        tab.classList.add("active");
        document.getElementById("tab-" + tab.dataset.tab).classList.add("active");
    });
});

// 导出下载
document.getElementById("btnTxt").addEventListener("click", () => downloadReport("txt"));
document.getElementById("btnPdf").addEventListener("click", () => downloadReport("pdf"));
document.getElementById("btnPpt").addEventListener("click", () => downloadReport("ppt"));

function downloadReport(format) {
    if (!currentTaskId) return;
    window.open(`/api/export/${currentTaskId}?format=${format}`, "_blank");
}

// ==================== 商品调研 ====================
let researchTaskId = null;
let researchImageFile = null;

const researchModal = document.getElementById("researchModal");
const btnOpenResearch = document.getElementById("btnOpenResearch");
const btnCloseResearch = document.getElementById("btnCloseResearch");
const researchText = document.getElementById("researchText");
const researchUploadArea = document.getElementById("researchUploadArea");
const researchImageInput = document.getElementById("researchImageInput");
const researchPreview = document.getElementById("researchPreview");
const researchPreviewImg = document.getElementById("researchPreviewImg");
const btnRemoveImage = document.getElementById("btnRemoveImage");
const btnStartResearch = document.getElementById("btnStartResearch");
const researchProgress = document.getElementById("researchProgress");
const researchProgressBar = document.getElementById("researchProgressBar");
const researchElapsed = document.getElementById("researchElapsed");
const researchRemaining = document.getElementById("researchRemaining");
const researchMessage = document.getElementById("researchMessage");
const researchResult = document.getElementById("researchResult");
const researchReportText = document.getElementById("researchReportText");

// 打开/关闭弹窗
btnOpenResearch.addEventListener("click", () => {
    researchModal.style.display = "flex";
});
btnCloseResearch.addEventListener("click", () => {
    researchModal.style.display = "none";
});
researchModal.addEventListener("click", (e) => {
    if (e.target === researchModal) researchModal.style.display = "none";
});

// 图片上传
researchUploadArea.addEventListener("click", () => researchImageInput.click());
researchUploadArea.addEventListener("dragover", (e) => {
    e.preventDefault();
    researchUploadArea.style.borderColor = "#409eff";
});
researchUploadArea.addEventListener("dragleave", () => {
    researchUploadArea.style.borderColor = "";
});
researchUploadArea.addEventListener("drop", (e) => {
    e.preventDefault();
    researchUploadArea.style.borderColor = "";
    if (e.dataTransfer.files.length > 0) setResearchImage(e.dataTransfer.files[0]);
});
researchImageInput.addEventListener("change", () => {
    if (researchImageInput.files.length > 0) setResearchImage(researchImageInput.files[0]);
});

function setResearchImage(file) {
    researchImageFile = file;
    const reader = new FileReader();
    reader.onload = (e) => {
        researchPreviewImg.src = e.target.result;
        researchPreview.style.display = "inline-block";
        researchUploadArea.style.display = "none";
    };
    reader.readAsDataURL(file);
}

btnRemoveImage.addEventListener("click", () => {
    researchImageFile = null;
    researchPreview.style.display = "none";
    researchUploadArea.style.display = "block";
    researchImageInput.value = "";
});

// 开始调研
btnStartResearch.addEventListener("click", async () => {
    const text = researchText.value.trim();
    if (!text && !researchImageFile) {
        alert("请输入品类名称或上传商品图片");
        return;
    }

    const formData = new FormData();
    if (text) formData.append("text", text);
    if (researchImageFile) formData.append("image", researchImageFile);

    // 重置UI
    researchProgress.style.display = "block";
    researchResult.style.display = "none";
    researchProgressBar.style.width = "0%";
    researchProgressBar.textContent = "0%";
    researchElapsed.textContent = "0秒";
    researchRemaining.textContent = "计算中...";
    researchMessage.textContent = "正在提交调研请求...";

    try {
        const resp = await fetch("/api/research", { method: "POST", body: formData });
        const data = await resp.json();
        if (data.error) {
            researchMessage.textContent = "错误: " + data.error;
            return;
        }
        researchTaskId = data.task_id;
        pollResearchProgress();
    } catch (err) {
        researchMessage.textContent = "提交失败: " + err.message;
    }
});

async function pollResearchProgress() {
    if (!researchTaskId) return;
    try {
        const resp = await fetch(`/api/research/progress/${researchTaskId}`);
        const data = await resp.json();

        researchProgressBar.style.width = data.progress + "%";
        researchProgressBar.textContent = data.progress + "%";
        if (data.elapsed) researchElapsed.textContent = data.elapsed;
        if (data.message) researchMessage.textContent = data.message;

        if (data.status === "done") {
            researchRemaining.textContent = "已完成";
            if (data.total_time) researchElapsed.textContent = data.total_time;
            loadResearchResult();
        } else if (data.status === "error") {
            researchRemaining.textContent = "-";
        } else {
            if (data.estimated_remaining) researchRemaining.textContent = data.estimated_remaining;
            setTimeout(pollResearchProgress, 2000);
        }
    } catch (err) {
        setTimeout(pollResearchProgress, 3000);
    }
}

async function loadResearchResult() {
    try {
        const resp = await fetch(`/api/research/result/${researchTaskId}`);
        const data = await resp.json();
        researchReportText.textContent = data.report || "暂无结果";
        researchResult.style.display = "block";
    } catch (err) {
        researchMessage.textContent = "加载结果失败: " + err.message;
    }
}

// 调研报告导出
document.getElementById("btnResearchTxt").addEventListener("click", () => {
    if (researchTaskId) window.open(`/api/research/export/${researchTaskId}?format=txt`, "_blank");
});
document.getElementById("btnResearchPdf").addEventListener("click", () => {
    if (researchTaskId) window.open(`/api/research/export/${researchTaskId}?format=pdf`, "_blank");
});
document.getElementById("btnResearchPpt").addEventListener("click", () => {
    if (researchTaskId) window.open(`/api/research/export/${researchTaskId}?format=ppt`, "_blank");
});
