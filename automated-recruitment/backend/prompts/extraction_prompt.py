"""简历结构化提取 Prompt 模板"""

EXTRACTION_PROMPT = """
你是一名专业的简历解析助手。请从以下简历原始文本中，严格按照指定的 JSON 格式提取结构化信息。

## 简历原始文本：
{resume_text}

## 提取要求：
请提取以下字段，若某项信息简历中未提及，请填写 null：

{{
    "name": "姓名",
    "gender": "性别",
    "phone": "联系电话",
    "email": "联系邮箱",
    "location": "所在城市",
  "basic_info": {{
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
