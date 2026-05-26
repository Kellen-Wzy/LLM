# 海关报关分析Agent 开发文档 V1.0

## 一、项目概述

本Agent旨在替代人工完成报关单的识别、理解、编码匹配与数据导出工作。用户上传报关单图片，系统自动输出结构化报关数据（品名、HS编码、申报要素等），支持Excel导出，错误修正后数据可回写知识库。

**核心能力：**

- 火山引擎 OCR 识别图片中文字（含手写体）
- 多模态大模型（Mimo-2.5）理解商品简称、上下文
- 基于RAG知识库（历史报关数据、HS编码库）自动匹配HS编码
- LLM交叉验证输出标准化结果
- 提供可编辑看板，支持人工修正并反馈至知识库

## 二、技术栈与环境变量

| 模块       | 技术/服务                                                    | 说明                                                         |
| :--------- | :----------------------------------------------------------- | :----------------------------------------------------------- |
| OCR        | 火山引擎（视觉智能）                                         | AK/SK 已提供                                                 |
| LLM        | 小米 Mimo-2.5                                                | 兼容 OpenAI / Anthropic 协议                                 |
| 向量数据库 | Chroma / Milvus（可选）                                      | 存储报关历史记录 Embedding                                   |
| 后端框架   | Python FastAPI                                               | 提供 REST API                                                |
| 前端       | React (可选)                                                 | 看板展示与修正                                               |
| API Key    | `LLM_API_KEY`（环境变量） | 兼容 OpenAI 协议 base_url: `https://token-plan-cn.xiaomimimo.com/v1` |

**火山引擎凭证（AK/SK）：**

- 通过环境变量配置：`VOLC_AK`、`VOLC_SK`

## 三、系统架构

text

```
用户 → 前端看板 → FastAPI → 
    ├── OCR 服务（火山引擎）
    ├── LLM 多模态理解（Mimo-2.5）
    ├── RAG 检索（Embedding + Chroma）
    └── 数据导出模块（Excel/Pandas）
```



## 四、详细开发流程

### 4.1 火山引擎 OCR 集成

**功能**：识别报关单图片，返回文字块及坐标，支持手写体。

**代码示例（Python）**：

python

```
import os
from volcengine.visual.VisualService import VisualService
import base64

visual_service = VisualService()
visual_service.set_ak(os.environ.get("VOLC_AK", ""))
visual_service.set_sk(os.environ.get("VOLC_SK", ""))

def ocr_image(image_path):
    with open(image_path, "rb") as f:
        img_data = base64.b64encode(f.read()).decode()
    form = {
        "image_base64": img_data,
        "mode": "auto"
    }
    resp = visual_service.ocr(form)
    return resp["data"]["texts"]  # 返回文本行列表
```



### 4.2 Mimo-2.5 大模型调用

#### 4.2.1 纯文本推理（编码查询、交叉验证）

**配置**：

python

```
import os
import openai
client = openai.OpenAI(
    api_key=os.environ.get("LLM_API_KEY", ""),
    base_url="https://token-plan-cn.xiaomimimo.com/v1"
)

def ask_llm(prompt, model="mimo-2.5"):
    response = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.1
    )
    return response.choices[0].message.content
```



#### 4.2.2 多模态理解（图片+文字）

Mimo-2.5 支持视觉输入，可直接传入图片 Base64 识别简称并解释上下文。

**示例**：

python

```
import os
import requests, base64

def multimodal_analysis(image_path, prompt):
    with open(image_path, "rb") as f:
        img_b64 = base64.b64encode(f.read()).decode()

    headers = {
        "Authorization": f"Bearer {os.environ.get('LLM_API_KEY', '')}",
        "Content-Type": "application/json"
    }
    data = {
        "model": "mimo-2.5",
        "messages": [
            {"role": "user", "content": [
                {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{img_b64}"}},
                {"type": "text", "text": prompt}
            ]}
        ]
    }
    resp = requests.post("https://token-plan-cn.xiaomimimo.com/v1/chat/completions",
                         headers=headers, json=data)
    return resp.json()["choices"][0]["message"]["content"]
```



### 4.3 RAG 知识库构建

**数据来源**：历史报关记录（Excel/数据库导出）、HS编码标准库、术语黑话映射表。

**步骤**：

1. **数据结构化**：将每条历史记录转为文档 `品名 | HS编码 | 申报要素 | 税率 | 通过率...`
2. **向量化**：使用 `text-embedding-3-small`（或本地 Embedding 模型）生成向量，存入 Chroma。
3. **检索**：用户品名“电热壶”经 embedding 后检索 top_k 相似历史记录。

**核心代码**：

python

```
import os
import chromadb
from chromadb.utils import embedding_functions

# 初始化
client = chromadb.Client()
collection = client.create_collection(
    name="customs_history",
    embedding_function=embedding_functions.OpenAIEmbeddingFunction(
        api_key=os.environ.get("LLM_API_KEY", ""),
        model_name="text-embedding-3-small",
        api_base="https://token-plan-cn.xiaomimimo.com/v1"
    )
)

def add_record(doc_id, text, metadata):
    collection.add(documents=[text], metadatas=[metadata], ids=[doc_id])

def search_similar(query_text, top_k=3):
    results = collection.query(query_texts=[query_text], n_results=top_k)
    return results["documents"], results["metadatas"]
```



### 4.4 报关分析Agent核心逻辑

**流程**：

1. 用户上传报关单图片 → OCR提取文本块
2. 多模态理解：识别出商品原始描述、简称、数量、日期、备注等，输出标准商品名
3. RAG检索：用标准商品名向量搜索历史库，返回最匹配HS编码、申报要素、税率
4. LLM综合判断：结合OCR原文、标准名、检索结果，生成最终结构化数据（JSON格式）
5. 前端展示可编辑表格，人工修改后回写知识库（更新 embedding）

**主函数实现参考**：

python

```
def customs_agent(image_path):
    # 1. OCR
    ocr_texts = ocr_image(image_path)
    ocr_full = "\n".join([t["content"] for t in ocr_texts])

    # 2. 多模态理解 + 简称标准化
    prompt = f"""
    你是资深报关员，从以下报关单图片文本中提取商品相关信息。
    将行业简称转为标准品名（如"电壶"→"电热壶"），并输出JSON：
    {{"original_desc": "...", "standard_name": "...", "quantity": ..., "unit": "...", "remarks": "..."}}
    文本如下：{ocr_full}
    """
    mm_resp = multimodal_analysis(image_path, prompt)
    goods_info = json.loads(mm_resp)  # 需确保返回合法JSON

    # 3. RAG检索
    query = f"{goods_info['standard_name']} {goods_info.get('spec','')}"
    docs, metas = search_similar(query)

    # 4. LLM综合判断
    final_prompt = f"""
    根据原始描述"{goods_info['original_desc']}"、标准品名"{goods_info['standard_name']}"、历史记录：{docs}，
    输出最终报关数据JSON，格式包括：hs_code、tariff_rate、declared_value、elements（申报要素列表）。
    """
    final_data = ask_llm(final_prompt)
    return json.loads(final_data)
```



## 五、前端看板设计（概要）

- 采用 React + Ant Design 表格组件
- 左侧上传区，右侧展示Agent处理结果（可编辑单元格）
- 提供“导出Excel”按钮（后端使用 pandas 生成）
- 修正后点击“确认提交”，调用API回写至知识库

## 六、部署与优化

1. **API并发**：火山OCR与Mimo-2.5均有QPM限制，建议用异步队列+缓存。
2. **知识库更新**：每次人工修正后，触发 Embedding 更新，定期重建索引。
3. **安全**：敏感凭证存入环境变量，不硬编码。

## 七、附录：测试用例

| 输入（图片内容）     | 预期输出HS编码 | 税率 |
| :------------------- | :------------- | :--- |
| 电壶×50              | 8516.10.00     | 6.5% |
| 塑花（塑料花束）     | 6702.10.00     | 8%   |
| 不锈钢螺丝（五金件） | 7318.15.90     | 4%   |

------

**开发负责人备注：** 请严格保管提供的 API Key 和火山 AK/SK，不要上传公开仓库。下一步可开发钉钉/飞书机器人端，让一线报关员直接在群里拍照查询。