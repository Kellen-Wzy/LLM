# 简历智能筛选系统 — 技术开发文档



> **版本：** v1.0 **最后更新：** 2026-05-13 **项目代号：** ResumeAgent



------



## 一、项目概述



### 1.1 项目目标



开发一个**本地部署的 Web 端服务**，集成大语言模型（LLM）和 OCR 能力，实现简历的**自动化批量读取 → 解析 → 提取 → 评分 → 排序 → 导出**全流程，帮助招聘方快速、高效、标准化地筛选 AI 开发应用工程师岗位的候选人。

### 1.2 核心价值

| 维度       | 传统人工筛选         | 本系统                     |
| ---------- | -------------------- | -------------------------- |
| 速度       | 100份简历约 4-6 小时 | < 10 分钟                  |
| 一致性     | 不同面试官标准不一   | 统一七维评分体系           |
| 可追溯性   | 口头印象，难以回溯   | 每份简历生成结构化评分报告 |
| 多模态支持 | 仅阅读文字           | 文字 + 图片简历双重识别    |

### 1.3 技术栈选型

| 层级         | 技术选型                                           | 说明                          |
| ------------ | -------------------------------------------------- | ----------------------------- |
| **前端**     | React 18 + Ant Design 5                            | 本地 Web 界面，上传/查看/导出 |
| **后端**     | Python 3.10+ + FastAPI                             | 异步高并发处理                |
| **文档解析** | PyMuPDF (PDF) + python-docx (DOCX) + Pillow (图片) | 多格式支持                    |
| **OCR 引擎** | 复用原项目（openai调用）                           | 图片简历文字提取              |
| **大模型**   | MiMo API (mimo-v2.5)                               | 结构化信息提取 + 智能评分     |
| **数据存储** | SQLite (轻量本地部署)                              | 存储解析结果和评分记录        |
| **任务队列** | Celery + Redis                                     | 批量简历异步处理              |
| **文件存储** | 本地文件系统 + MinIO (可选)                        | 原始文件和解析缓存            |

------



## 二、系统架构

### 2.1 整体架构图

```
┌─────────────────────────────────────────────────────────────┐
│                        前端 (React)                          │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────────────┐│
│  │ 文件上传  │ │ 任务进度  │ │ 结果列表  │ │ 详情查看 / 导出   ││
│  └────┬─────┘ └────┬─────┘ └────┬─────┘ └────────┬─────────┘│
└───────┼────────────┼────────────┼─────────────────┼──────────┘
        │  REST API  │  WebSocket │    REST API     │
┌───────┴────────────┴────────────┴─────────────────┴──────────┐
│                     后端 (FastAPI)                            │
│  ┌────────────────────────────────────────────────────────┐  │
│  │                    路由层 (Router)                       │  │
│  │  /upload  /tasks  /results  /export  /config           │  │
│  └──────────────────────┬─────────────────────────────────┘  │
│  ┌──────────────────────┴─────────────────────────────────┐  │
│  │                   服务层 (Service)                       │  │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌────────────┐ │  │
│  │  │ 文件解析  │ │ LLM 提取  │ │ 评分引擎  │ │ 导出服务   │ │  │
│  │  └────┬─────┘ └────┬─────┘ └────┬─────┘ └────────────┘ │  │
│  └───────┼────────────┼────────────┼──────────────────────┘  │
│  ┌───────┴────────────┴────────────┴──────────────────────┐  │
│  │                  基础设施层 (Infra)                       │  │
│  │  ┌────────┐ ┌────────┐ ┌────────┐ ┌────────┐           │  │
│  │  │ SQLite │ │ Redis  │ │ 文件系统│ │ MiMo API│           │  │
│  │  └────────┘ └────────┘ └────────┘ └────────┘           │  │
│  └─────────────────────────────────────────────────────────┘  │
└──────────────────────────────────────────────────────────────┘
```



### 2.2 核心处理流水线（Pipeline）

```
用户上传文件
     │
     ▼
┌─────────────┐
│ 1. 文件接收  │  接收压缩包/单文件，解压并统一存储
└──────┬──────┘
       ▼
┌─────────────┐
│ 2. 格式识别  │  判断文件类型：PDF / DOCX / TXT / PNG / JPG
└──────┬──────┘
       ▼
┌─────────────────────────────────────────┐
│ 3. 内容提取                              │
│  ├─ PDF  → PyMuPDF 提取文本              │
│  ├─ DOCX → python-docx 提取文本          │
│  ├─ TXT  → 直接读取                      │
│  └─ 图片 → OCR 提取文字                  │
└──────┬──────────────────────────────────┘
       ▼
┌─────────────────────────────────────────┐
│ 4. 图片简历双重验证（仅图片简历触发）       │
│  ├─ 第一层：OCR 提取文字                  │
│  └─ 第二层：大模型图片识别，交叉验证        │
└──────┬──────────────────────────────────┘
       ▼
┌─────────────┐
│ 5. LLM 提取  │  调用 MiMo API，结构化提取简历关键字段
└──────┬──────┘
       ▼
┌─────────────┐
│ 6. 七维评分  │  基于七项指标逐一打分（每项 0-15 分）
└──────┬──────┘
       ▼
┌─────────────┐
│ 7. 排序入库  │  按总分降序排列，结果存入数据库
└──────┬──────┘
       ▼
┌─────────────┐
│ 8. 结果导出  │  前端展示 + Excel/CSV 导出
└─────────────┘
```

------



## 三、功能模块详细设计

### 3.1 模块一：文件上传与预处理

#### 3.1.1 功能描述

用户通过 Web 界面上传简历文件，系统自动识别格式、解压压缩包、分类存储。

#### 3.1.2 支持的文件格式

| 类型   | 格式                            | 处理方式                              |
| ------ | ------------------------------- | ------------------------------------- |
| 压缩包 | `.zip`、`.rar`、`.7z`           | 自动解压，递归遍历内部文件            |
| 文档   | `.pdf`                          | PyMuPDF (fitz) 提取文本               |
| 文档   | `.docx`、`.doc`                 | python-docx 提取；`.doc` 先转 `.docx` |
| 文档   | `.txt`                          | 直接读取                              |
| 图片   | `.png`、`.jpg`、`.jpeg`、`.bmp` | OCR + 大模型图片识别双重验证          |



#### 3.1.3 接口定义

```
POST /api/upload
Content-Type: multipart/form-data

请求参数：
  - files: File[]                    # 支持多文件上传
  - job_position: string             # 目标岗位，默认 "AI开发应用工程师"
  - additional_requirements: string   # 补充需求（可选）

响应：
{
  "task_id": "uuid-string",
  "status": "processing",
  "total_files": 15,
  "accepted_formats": ["pdf", "docx", "txt", "png"],
  "rejected_files": [
    {"filename": "readme.exe", "reason": "不支持的文件格式"}
  ]
}
```



#### 3.1.4 压缩包处理逻辑

```
# 伪代码
def process_archive(archive_path: str) -> list[str]:
    """
    解压压缩包，返回所有有效简历文件路径列表
    """
    extract_dir = create_temp_dir()

    if archive_path.endswith('.zip'):
        with zipfile.ZipFile(archive_path) as zf:
            zf.extractall(extract_dir)
    elif archive_path.endswith('.rar'):
        unrar.extract(archive_path, extract_dir)
    elif archive_path.endswith('.7z'):
        py7zr.extract(archive_path, extract_dir)

    # 递归遍历，筛选有效文件
    valid_extensions = {'.pdf', '.docx', '.doc', '.txt', '.png', '.jpg', '.jpeg', '.bmp'}
    resume_files = []

    for root, dirs, files in os.walk(extract_dir):
        for f in files:
            if Path(f).suffix.lower() in valid_extensions:
                resume_files.append(os.path.join(root, f))

    return resume_files
```



------



### 3.2 模块二：文档解析引擎

#### 3.2.1 PDF 解析

```
import fitz  # PyMuPDF

def parse_pdf(file_path: str) -> str:
    """
    提取 PDF 中的全部文本内容
    """
    doc = fitz.open(file_path)
    full_text = []

    for page_num, page in enumerate(doc):
        text = page.get_text("text")
        if text.strip():
            full_text.append(text)
        else:
            # PDF 为扫描件/图片型，走 OCR 通道
            pix = page.get_pixmap(dpi=300)
            img_bytes = pix.tobytes("png")
            ocr_text = ocr_engine.recognize(img_bytes)
            full_text.append(ocr_text)

    doc.close()
    return "\n".join(full_text)
```



#### 3.2.2 Word 解析

```
from docx import Document

def parse_docx(file_path: str) -> str:
    """
    提取 DOCX 中的文本和表格内容
    """
    doc = Document(file_path)
    content_parts = []

    # 提取段落
    for para in doc.paragraphs:
        if para.text.strip():
            content_parts.append(para.text)

    # 提取表格（简历中常见表格布局）
    for table in doc.tables:
        for row in table.rows:
            row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
            if row_text:
                content_parts.append(row_text)

    return "\n".join(content_parts)
```



#### 3.2.3 图片解析 — 双重验证机制



> **触发条件：** 文件为 `.png`、`.jpg`、`.jpeg`、`.bmp` 格式 **策略：** OCR 提取 + 大模型图片识别**交叉验证**，取置信度更高的结果

```
输入图片
   │
   ├──→ [通道A] OCR引擎 ──→ OCR文本结果
   │                              │
   ├──→ [通道B] MiMo多模态 ──→ LLM文本结果   ──→ 结果融合 ──→ 最终文本
   │    (图片直接传入大模型)         │
   └──→ 元数据记录                   │
        (分辨率/大小/格式)     ┌─────┘
                              ▼
                      文本相似度对比
                       ├─ 相似度 > 0.85 → 采用LLM结果（结构化更好）
                       ├─ 相似度 0.5~0.85 → 合并去重
                       └─ 相似度 < 0.5 → 人工标记待复核
```

```
def parse_image_with_dual_verification(file_path: str) -> dict:
    """
    图片简历双重验证解析
    """
    # 通道 A：OCR
    ocr_result = ocr_engine.recognize(file_path)

    # 通道 B：大模型图片识别
    with open(file_path, "rb") as f:
        image_base64 = base64.b64encode(f.read()).decode()

    llm_result = call_mimo_vision(image_base64)

    # 结果融合
    similarity = calculate_text_similarity(ocr_result, llm_result)

    if similarity > 0.85:
        final_text = llm_result          # LLM 结构化能力更强
        confidence = "high"
    elif similarity >= 0.5:
        final_text = merge_and_deduplicate(ocr_result, llm_result)
        confidence = "medium"
    else:
        final_text = llm_result          # 仍采用 LLM，但标记待复核
        confidence = "low"

    return {
        "text": final_text,
        "confidence": confidence,
        "ocr_text": ocr_result,         # 保留原始结果用于审核
        "llm_text": llm_result,
        "similarity_score": similarity
    }
```





### 3.3 模块三：LLM 结构化信息提取

#### 3.3.1 提取 Prompt 设计

```
EXTRACTION_PROMPT = """
你是一名专业的简历解析助手。请从以下简历原始文本中，严格按照指定的 JSON 格式提取结构化信息。

## 简历原始文本：
{resume_text}

## 提取要求：
请提取以下字段，若某项信息简历中未提及，请填写 null：

{{
  "basic_info": {{
    "name": "姓名",
    "gender": "性别",
    "phone": "联系电话",
    "email": "联系邮箱",
    "location": "所在城市",
    "birth_date": "出生年月(YYYY-MM)",
    "github": "GitHub链接",
    "personal_site": "个人主页/博客",
    "wechat": "微信号(如有)"
  }},
  "job_intent": {{
    "target_position": "期望岗位",
    "expected_salary": "期望薪资",
    "availability": "到岗时间"
  }},
  "education": [
    {{
      "school": "学校名称",
      "major": "专业",
      "degree": "学历(博士/硕士/本科/大专)",
      "start_date": "YYYY-MM",
      "end_date": "YYYY-MM",
      "gpa": "绩点(如有)",
      "is_985": true/false,
      "is_211": true/false,
      "is_first_class_discipline": true/false
    }}
  ],
  "work_experience": [
    {{
      "company": "公司名称",
      "position": "职位",
      "start_date": "YYYY-MM",
      "end_date": "YYYY-MM 或 至今",
      "duration_months": 数字,
      "responsibilities": ["职责描述1", "职责描述2"],
      "is_ai_related": true/false
    }}
  ],
  "project_experience": [
    {{
      "project_name": "项目名称",
      "tech_stack": ["技术1", "技术2"],
      "role": "角色",
      "description": "项目描述",
      "achievements": ["成果1", "成果2"],
      "is_ai_related": true/false
    }}
  ],
  "skills": {{
    "programming_languages": ["Python", ...],
    "ai_ml_frameworks": ["PyTorch", ...],
    "llm_related": ["LangChain", ...],
    "databases": ["MySQL", ...],
    "tools_and_platforms": ["Docker", ...],
    "skill_level_summary": "技能水平综合概述(一句话)"
  }},
  "english_ability": {{
    "level": "CET-4/CET-6/IELTS/TOEFL/无",
    "score": "具体分数(如有)",
    "description": "英语能力描述"
  }},
  "publications": [
    {{
      "title": "论文/开源项目名称",
      "venue": "发表期刊/会议/平台",
      "year": "年份",
      "role": "作者排名",
      "citations": "引用数(如有)"
    }}
  ],
  "honors": ["荣誉1", "荣誉2"],
  "self_evaluation": "自我评价原文",
  "raw_text_preview": "原文前500字(用于校验)"
}}

## 注意事项：
1. 所有日期统一为 YYYY-MM 格式
2. 工作时长统一换算为月数
3. 学校是否为985/211需要你根据常识判断
4. 技能匹配AI岗位的关键词请尽可能完整提取
5. 仅输出JSON，不要添加任何额外解释文字
"""
```



#### 3.3.2 调用封装

```
import os
import httpx
import json

API_BASE_URL = "https://token-plan-cn.xiaomimimo.com/anthropic"
API_KEY = os.environ.get("LLM_API_KEY", "")
MODEL_NAME = "mimo-v2.5"

async def extract_resume_info(resume_text: str) -> dict:
    """
    调用 MiMo API 结构化提取简历信息
    """
    prompt = EXTRACTION_PROMPT.format(resume_text=resume_text)

    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.post(
            f"{API_BASE_URL}/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {API_KEY}",
                "Content-Type": "application/json"
            },
            json={
                "model": MODEL_NAME,
                "messages": [
                    {"role": "system", "content": "你是专业的简历解析助手，只输出JSON格式。"},
                    {"role": "user", "content": prompt}
                ],
                "temperature": 0.1,     # 低温度保证一致性
                "max_tokens": 4096
            }
        )

    result = response.json()
    content = result["choices"][0]["message"]["content"]

    # 提取 JSON（兼容 markdown 代码块包裹）
    if "```json" in content:
        content = content.split("```json")[1].split("```")[0]
    elif "```" in content:
        content = content.split("```")[1].split("```")[0]

    return json.loads(content.strip())
```



#### 3.3.3 大模型图片识别调用（用于双重验证）

```
async def call_mimo_vision(image_base64: str) -> str:
    """
    调用 MiMo 多模态能力识别图片中的简历内容
    """
    async with httpx.AsyncClient(timeout=90.0) as client:
        response = await client.post(
            f"{API_BASE_URL}/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {API_KEY}",
                "Content-Type": "application/json"
            },
            json={
                "model": MODEL_NAME,
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "text",
                                "text": "请完整识别这张简历图片中的所有文字内容，"
                                        "保持原始排版结构，输出为纯文本。"
                            },
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/png;base64,{image_base64}"
                                }
                            }
                        ]
                    }
                ],
                "max_tokens": 4096
            }
        )

    return response.json()["choices"][0]["message"]["content"]
```

------



### 3.4 模块四：七维评分引擎

#### 3.4.1 评分指标体系

| 序号 | 评分维度      | 分值范围 | 权重建议 | 评分要点                                                 |
| :--: | ------------- | :------: | :------: | -------------------------------------------------------- |
|  1   | 简历美观度    |   0-15   |   10%    | 排版清晰度、结构层次、信息完整性、格式规范性             |
|  2   | 技能匹配度    |   0-15   |   25%    | AI/ML技术栈覆盖度、LLM相关技能、编程语言匹配             |
|  3   | 项目/实习经历 |   0-15   |   20%    | 项目数量与质量、技术深度、AI相关项目占比、实际成果       |
|  4   | 工作经验      |   0-15   |   15%    | 相关工作年限、公司层级、职位层级、职责复杂度             |
|  5   | 英语能力      |   0-15   |   10%    | 证书等级、分数水平、英文工作/论文能力                    |
|  6   | 个人评价      |   0-15   |   10%    | 自我认知准确性、表达逻辑性、与岗位的契合度、有无空洞套话 |
|  7   | 最高学历      |   0-15   |   10%    | 学历层次、学校层级(985/211/双一流)、专业对口度           |



#### 3.4.2 评分 Prompt 设计

```
SCORING_PROMPT = """
你是一名资深的AI技术招聘专家。请根据以下候选人的结构化简历信息，
对"AI开发应用工程师"岗位进行七维评分。

## 候选人信息：
{structured_info}

## 岗位要求：
{job_requirements}

## 评分标准（每项 0-15 分）：

### 1. 简历美观度 (0-15)
- 13-15：排版专业清晰，结构分明，信息层次感强
- 10-12：排版基本清晰，结构合理
- 7-9：排版一般，信息组织较混乱
- 4-6：排版较差，信息缺失或冗余严重
- 0-3：排版极差，几乎无法阅读

### 2. 技能匹配度 (0-15)
- 13-15：精通Python/PyTorch/大模型全链路，掌握LangChain/RAG/Agent等前沿技术
- 10-12：熟练Python和主流ML框架，有LLM应用开发经验
- 7-9：会Python，了解ML基础，但LLM经验不足
- 4-6：有编程基础但AI技术栈覆盖不足
- 0-3：几乎无AI相关技能

### 3. 项目/实习经历 (0-15)
- 13-15：3个以上高质量AI项目，有完整RAG/Agent/模型微调经验
- 10-12：2-3个AI相关项目，有实际落地成果
- 7-9：1-2个相关项目，但深度或成果有限
- 4-6：仅有课程设计或简单demo
- 0-3：无任何AI相关项目经历

### 4. 工作经验 (0-15)
- 13-15：5年以上AI领域工作经验，有知名公司或核心岗位经历
- 10-12：3-5年相关经验，在AI公司或AI岗位任职
- 7-9：1-3年相关经验，或有相关实习
- 4-6：应届生但有丰富的实习/项目弥补
- 0-3：无任何相关工作经验

### 5. 英语能力 (0-15)
- 13-15：雅思7+/托福100+，或有英文论文发表/海外工作经历
- 10-12：CET-6优秀/雅思6.5+，能流畅阅读英文技术文档
- 7-9：CET-6/雅思6.0+，基本能阅读英文资料
- 4-6：CET-4水平
- 0-3：无英语证书，英语能力未知

### 6. 个人评价 (0-15)
- 13-15：自我认知准确，表达具体有深度，与岗位高度契合
- 10-12：评价较客观，有一定针对性
- 7-9：评价中规中矩，略显空泛
- 4-6：评价模板化严重，缺乏具体内容
- 0-3：未填写或内容完全不相关

### 7. 最高学历 (0-15)
- 13-15：博士(985/海外名校)，计算机/AI相关专业
- 10-12：硕士(985/211)，计算机相关专业
- 7-9：本科(985/211)或硕士(普通院校)，相关专业
- 4-6：本科(普通院校)，相关专业
- 0-3：学历较低或专业完全不对口

## 输出格式（严格JSON）：
{{
  "scores": {{
    "resume_aesthetics": {{"score": 数字, "reason": "评分理由(一句话)"}},
    "skill_match": {{"score": 数字, "reason": "评分理由(一句话)"}},
    "project_experience": {{"score": 数字, "reason": "评分理由(一句话)"}},
    "work_experience": {{"score": 数字, "reason": "评分理由(一句话)"}},
    "english_ability": {{"score": 数字, "reason": "评分理由(一句话)"}},
    "personal_evaluation": {{"score": 数字, "reason": "评分理由(一句话)"}},
    "education": {{"score": 数字, "reason": "评分理由(一句话)"}}
  }},
  "total_score": 数字,
  "overall_comment": "综合评价(2-3句话)",
  "strengths": ["优势1", "优势2"],
  "concerns": ["风险点1", "风险点2"],
  "recommendation": "strong_yes / yes / maybe / no / strong_no"
}}

注意：每项评分必须是0-15之间的整数。仅输出JSON，不要添加额外解释。
"""
```



#### 3.4.3 岗位要求配置

```
JOB_REQUIREMENTS = """
【岗位】AI开发应用工程师

【核心要求】
1. 精通Python编程，熟悉至少一种深度学习框架（PyTorch/TensorFlow）
2. 具备大语言模型（LLM）应用开发经验，熟悉RAG、Agent、Prompt Engineering
3. 有NLP项目经验，了解Transformer架构和主流预训练模型
4. 具备工程化能力，能独立完成从模型开发到服务部署的全流程
5. 熟悉向量数据库（FAISS/Milvus等）、模型推理优化（vLLM/TensorRT等）
6. 良好的英语读写能力，能阅读前沿英文论文
7. 计算机/人工智能/软件工程等相关专业本科及以上学历

【加分项】
- 有开源项目贡献或技术博客
- 有顶会论文发表经历
- 有模型微调（LoRA/QLoRA/RLHF）实战经验
- 有团队管理或技术方案设计经验
"""
```



#### 3.4.4 评分流程

```
async def score_resume(structured_info: dict) -> dict:
    """
    对结构化简历信息进行七维评分
    """
    prompt = SCORING_PROMPT.format(
        structured_info=json.dumps(structured_info, ensure_ascii=False, indent=2),
        job_requirements=JOB_REQUIREMENTS
    )

    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.post(
            f"{API_BASE_URL}/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {API_KEY}",
                "Content-Type": "application/json"
            },
            json={
                "model": MODEL_NAME,
                "messages": [
                    {"role": "system", "content": "你是资深AI技术招聘专家，只输出JSON。"},
                    {"role": "user", "content": prompt}
                ],
                "temperature": 0.1,
                "max_tokens": 2048
            }
        )

    content = response.json()["choices"][0]["message"]["content"]

    if "```json" in content:
        content = content.split("```json")[1].split("```")[0]
    elif "```" in content:
        content = content.split("```")[1].split("```")[0]

    scoring_result = json.loads(content.strip())

    # 校验：确保总分 = 七项之和
    score_values = [v["score"] for v in scoring_result["scores"].values()]
    scoring_result["total_score"] = sum(score_values)

    return scoring_result
```

### 3.5 模块五：排序与导出

#### 3.5.1 排序逻辑



python

python

```
def rank_candidates(results: list[dict]) -> list[dict]:
    """
    按总分降序排序，总分相同时依次比较：技能匹配 > 项目经历 > 工作经验 > 学历
    """
    priority_order = [
        "total_score",
        "skill_match_score",
        "project_experience_score",
        "work_experience_score",
        "education_score"
    ]

    return sorted(results, key=lambda x: tuple(-x[k] for k in priority_order), reverse=False)
```

#### 3.5.2 导出字段定义

| 列名       | 字段Key                   | 说明                          |
| ---------- | ------------------------- | ----------------------------- |
| 排名       | rank                      | 按总分排序的名次              |
| 姓名       | name                      |                               |
| 总分       | total_score               | 满分 105                      |
| 推荐等级   | recommendation            | strong_yes / yes / maybe / no |
| 简历美观度 | score_resume_aesthetics   | 0-15                          |
| 技能匹配度 | score_skill_match         | 0-15                          |
| 项目经历   | score_project_experience  | 0-15                          |
| 工作经验   | score_work_experience     | 0-15                          |
| 英语能力   | score_english_ability     | 0-15                          |
| 个人评价   | score_personal_evaluation | 0-15                          |
| 最高学历   | score_education           | 0-15                          |
| 学校       | school                    |                               |
| 学历       | degree                    |                               |
| 专业       | major                     |                               |
| 工作年限   | work_years                |                               |
| 联系电话   | phone                     |                               |
| 联系邮箱   | email                     |                               |
| 所在城市   | location                  |                               |
| 期望薪资   | expected_salary           |                               |
| 核心技能   | key_skills                | 前5项关键技能                 |
| 优势       | strengths                 |                               |
| 风险点     | concerns                  |                               |
| 综合评语   | overall_comment           |                               |
| 原始文件名 | source_file               | 方便定位原始简历              |

#### 3.5.3 导出接口

```
GET /api/export/{task_id}?format=xlsx

响应：
  Content-Type: application/vnd.openxmlformats-officedocument.spreadsheetml.sheet
  Content-Disposition: attachment; filename="简历筛选结果_20260513.xlsx"
```



------



## 四、数据库设计

### 4.1 ER 模型

```
┌──────────────┐       ┌──────────────────┐       ┌──────────────────┐
│    Task      │ 1   N │    Resume        │ 1   1 │   Score          │
│──────────────│───────│──────────────────│───────│──────────────────│
│ id (PK)      │       │ id (PK)          │       │ id (PK)          │
│ created_at   │       │ task_id (FK)     │       │ resume_id (FK)   │
│ job_position │       │ source_filename  │       │ aesthetics_score │
│ total_files  │       │ file_format      │       │ skill_score      │
│ status       │       │ raw_text         │       │ project_score    │
│ config_json  │       │ structured_json  │       │ work_score       │
│ completed_at │       │ parse_confidence │       │ english_score    │
└──────────────┘       │ status           │       │ eval_score       │
                       │ error_message    │       │ edu_score        │
                       │ processed_at     │       │ total_score      │
                       └──────────────────┘       │ recommendation   │
                                                  │ overall_comment  │
                                                  │ strengths_json   │
                                                  │ concerns_json    │
                                                  │ scored_at        │
                                                  └──────────────────┘
```



### 4.2 表结构 SQL



sql

sql

```
CREATE TABLE tasks (
    id              TEXT PRIMARY KEY,           -- UUID
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    job_position    TEXT NOT NULL DEFAULT 'AI开发应用工程师',
    total_files     INTEGER DEFAULT 0,
    status          TEXT DEFAULT 'pending',     -- pending/processing/completed/failed
    config_json     TEXT,                       -- 评分配置等
    completed_at    TIMESTAMP
);

CREATE TABLE resumes (
    id              TEXT PRIMARY KEY,
    task_id         TEXT REFERENCES tasks(id),
    source_filename TEXT NOT NULL,
    file_format     TEXT NOT NULL,              -- pdf/docx/txt/png/jpg
    raw_text        TEXT,
    structured_json TEXT,                       -- LLM提取的结构化JSON
    parse_confidence TEXT,                      -- high/medium/low
    status          TEXT DEFAULT 'pending',     -- pending/parsed/scored/error
    error_message   TEXT,
    processed_at    TIMESTAMP
);

CREATE TABLE scores (
    id              TEXT PRIMARY KEY,
    resume_id       TEXT REFERENCES resumes(id) UNIQUE,
    aesthetics_score    INTEGER CHECK(aesthetics_score BETWEEN 0 AND 15),
    skill_score         INTEGER CHECK(skill_score BETWEEN 0 AND 15),
    project_score       INTEGER CHECK(project_score BETWEEN 0 AND 15),
    work_score          INTEGER CHECK(work_score BETWEEN 0 AND 15),
    english_score       INTEGER CHECK(english_score BETWEEN 0 AND 15),
    eval_score          INTEGER CHECK(eval_score BETWEEN 0 AND 15),
    edu_score           INTEGER CHECK(edu_score BETWEEN 0 AND 15),
    total_score         INTEGER,
    recommendation      TEXT,
    overall_comment     TEXT,
    strengths_json      TEXT,                   -- JSON array
    concerns_json       TEXT,                   -- JSON array
    scored_at           TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```



------



## 五、API 接口总览



| 方法     | 路径                                       | 说明                             |
| -------- | ------------------------------------------ | -------------------------------- |
| `POST`   | `/api/upload`                              | 上传简历文件，创建筛选任务       |
| `GET`    | `/api/tasks`                               | 获取所有任务列表                 |
| `GET`    | `/api/tasks/{task_id}`                     | 获取单个任务详情和进度           |
| `DELETE` | `/api/tasks/{task_id}`                     | 删除任务及关联数据               |
| `GET`    | `/api/tasks/{task_id}/results`             | 获取任务的评分结果列表（已排序） |
| `GET`    | `/api/tasks/{task_id}/results/{resume_id}` | 获取单份简历的详细评分           |
| `GET`    | `/api/tasks/{task_id}/export?format=xlsx`  | 导出 Excel                       |
| `GET`    | `/api/tasks/{task_id}/export?format=csv`   | 导出 CSV                         |
| `GET`    | `/api/config`                              | 获取当前评分配置                 |
| `PUT`    | `/api/config`                              | 更新评分配置（权重/岗位要求等）  |
| `WS`     | `/ws/tasks/{task_id}`                      | WebSocket 推送任务处理进度       |

------



## 六、配置管理

### 6.1 环境变量配置文件 (`config.env`)

```
# ============================================================
#  ResumeAgent 环境配置
# ============================================================

# ---------- MiMo API 配置 ----------
API_BASE_URL=https://token-plan-cn.xiaomimimo.com/anthropic
API_KEY=your-api-key-here
MODEL_NAME=mimo-v2.5

# ---------- OCR 配置 ----------
    """OCR识别服务 - 复用原有逻辑"""
        self.client = OpenAI(
            api_key=os.environ.get("VOLC_API_KEY", ""),
            base_url="https://ark.cn-beijing.volces.com/api/v3",
        )

# ---------- 服务配置 ----------
HOST=0.0.0.0
PORT=8000
DEBUG=true

# ---------- 数据库配置 ----------
DATABASE_URL=sqlite:///./resume_agent.db

# ---------- Redis 配置（任务队列）----------
REDIS_URL=redis://localhost:6379/0

# ---------- 文件存储 ----------
UPLOAD_DIR=./uploads
MAX_FILE_SIZE_MB=50
MAX_FILES_PER_TASK=200

# ---------- 并发控制 ----------
LLM_MAX_CONCURRENCY=5                   # 最大并发LLM调用数
LLM_REQUEST_TIMEOUT=60                  # LLM请求超时(秒)
LLM_MAX_RETRIES=3                       # 失败重试次数
```



### 6.2 评分权重可配置



json

json

```
{
  "scoring_weights": {
    "resume_aesthetics": 0.10,
    "skill_match": 0.25,
    "project_experience": 0.20,
    "work_experience": 0.15,
    "english_ability": 0.10,
    "personal_evaluation": 0.10,
    "education": 0.10
  },
  "score_range": {
    "min": 0,
    "max": 15
  },
  "recommendation_thresholds": {
    "strong_yes": 85,
    "yes": 70,
    "maybe": 50,
    "no": 30,
    "strong_no": 0
  }
}
```



------



## 七、异常处理与边界情况



### 7.1 错误处理策略



| 场景                    | 处理方式                                         |
| ----------------------- | ------------------------------------------------ |
| 文件格式不支持          | 跳过并记录，不中断批量任务                       |
| PDF 为扫描件且 OCR 失败 | 标记为 `parse_failed`，继续处理其他文件          |
| 图片模糊/无法识别       | 双重验证置信度标记为 `low`，在结果中提示人工复核 |
| LLM 返回非法 JSON       | 重试最多3次，仍失败则标记错误                    |
| LLM API 超时/限流       | 指数退避重试 (1s, 2s, 4s)                        |
| 文件过大 (>50MB)        | 拒绝上传，提示压缩或分割                         |
| 压缩包内无有效文件      | 返回提示"未发现有效简历文件"                     |
| 重复上传相同文件        | 根据文件MD5去重，提示已存在                      |



### 7.2 重试机制



python

python

```
import asyncio
from tenacity import retry, stop_after_attempt, wait_exponential

@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=10),
    retry=retry_if_exception_type((httpx.TimeoutException, json.JSONDecodeError))
)
async def call_llm_with_retry(messages: list, **kwargs) -> dict:
    """带重试的LLM调用"""
    return await call_mimo_api(messages, **kwargs)
```



------



## 八、前端界面设计



### 8.1 页面结构



text

text

```
┌─────────────────────────────────────────────────────────┐
│  ResumeAgent 简历智能筛选系统              [设置] [历史]  │
├─────────────────────────────────────────────────────────┤
│                                                         │
│  ┌─ 步骤1 ──┐  ┌─ 步骤2 ──┐  ┌─ 步骤3 ──┐  ┌─ 步骤4 ─┐│
│  │ 上传文件  │→│ 解析处理  │→│ 评分结果  │→│ 导出报表 ││
│  └──────────┘  └──────────┘  └──────────┘  └─────────┘│
│                                                         │
│  ┌─────────────────────────────────────────────────┐   │
│  │                主内容区域                         │   │
│  │                                                   │   │
│  │   [拖拽上传区域]                                   │   │
│  │   支持 .zip .pdf .docx .txt .png .jpg             │   │
│  │                                                   │   │
│  └─────────────────────────────────────────────────┘   │
│                                                         │
└─────────────────────────────────────────────────────────┘
```



### 8.2 核心交互流程



text

text

```
上传页面 ──→ 任务进行中页面（进度条+实时日志）
                │
                ▼
         结果列表页面
         ┌────┬────┬────┬────┬────┬─────┬──────┐
         │排名│姓名│总分│技能│项目│推荐  │ 操作  │
         ├────┼────┼────┼────┼────┼─────┼──────┤
         │ 1  │林XX│ 98 │ 15 │ 15 │★★★★★│[详情] │
         │ 2  │陈XX│ 78 │ 13 │ 12 │★★★★ │[详情] │
         │ 3  │张XX│ 52 │ 9  │ 8  │★★★  │[详情] │
         └────┴────┴────┴────┴────┴─────┴──────┘
         [导出Excel] [导出CSV] [重新评分]
                │
                ▼
         详情页面（展开显示七维雷达图 + 各项评分理由 + 结构化信息）
```



------



## 九、项目目录结构



text

text

```
resume-agent/
├── README.md
├── config.env                          # 环境配置
├── requirements.txt                    # Python 依赖
├── docker-compose.yml                  # 容器编排（可选）
│
├── backend/                            # 后端
│   ├── main.py                         # FastAPI 入口
│   ├── config.py                       # 配置加载
│   ├── database.py                     # 数据库初始化
│   │
│   ├── routers/                        # API 路由
│   │   ├── upload.py
│   │   ├── tasks.py
│   │   ├── results.py
│   │   └── export.py
│   │
│   ├── services/                       # 业务逻辑
│   │   ├── file_parser.py              # 文件解析（PDF/DOCX/TXT）
│   │   ├── ocr_service.py             # OCR 服务
│   │   ├── llm_service.py             # LLM 调用封装
│   │   ├── extraction_service.py      # 结构化提取
│   │   ├── scoring_service.py         # 七维评分
│   │   └── export_service.py          # 导出 Excel/CSV
│   │
│   ├── models/                         # 数据模型
│   │   ├── task.py
│   │   ├── resume.py
│   │   └── score.py
│   │
│   ├── prompts/                        # Prompt 模板
│   │   ├── extraction_prompt.py
│   │   └── scoring_prompt.py
│   │
│   └── utils/                          # 工具函数
│       ├── text_similarity.py
│       ├── file_utils.py
│       └── validators.py
│
├── frontend/                           # 前端
│   ├── package.json
│   ├── src/
│   │   ├── App.tsx
│   │   ├── pages/
│   │   │   ├── UploadPage.tsx
│   │   │   ├── TaskProgressPage.tsx
│   │   │   ├── ResultsPage.tsx
│   │   │   └── DetailPage.tsx
│   │   ├── components/
│   │   │   ├── FileUploader.tsx
│   │   │   ├── ScoreRadarChart.tsx
│   │   │   ├── CandidateCard.tsx
│   │   │   └── ExportButton.tsx
│   │   └── services/
│   │       └── api.ts
│   └── index.html
│
├── uploads/                            # 上传文件存储
├── exports/                            # 导出文件存储
├── data/
│   └── resume_agent.db                 # SQLite 数据库
│
└── tests/                              # 测试
    ├── test_parser.py
    ├── test_extraction.py
    ├── test_scoring.py
    └── sample_resumes/                 # 测试用简历样本
        ├── resume_good.pdf
        ├── resume_mid.docx
        ├── resume_bad.txt
        └── resume_image.png
```