"""数据库模块 - SQLite 异步操作"""

import aiosqlite
from pathlib import Path
from config import DATABASE_PATH

# 数据库连接
_db: aiosqlite.Connection = None


async def get_db() -> aiosqlite.Connection:
    """获取数据库连接"""
    global _db
    if _db is None:
        _db = await aiosqlite.connect(str(DATABASE_PATH))
        _db.row_factory = aiosqlite.Row
        await _db.execute("PRAGMA journal_mode=WAL")
        await _db.execute("PRAGMA foreign_keys=ON")
    return _db


async def close_db():
    """关闭数据库连接"""
    global _db
    if _db:
        await _db.close()
        _db = None


async def init_db():
    """初始化数据库表结构"""
    db = await get_db()

    await db.executescript("""
        CREATE TABLE IF NOT EXISTS tasks (
            id              TEXT PRIMARY KEY,
            created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            job_position    TEXT NOT NULL DEFAULT 'AI开发应用工程师',
            total_files     INTEGER DEFAULT 0,
            processed_files INTEGER DEFAULT 0,
            status          TEXT DEFAULT 'pending',
            config_json     TEXT,
            completed_at    TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS resumes (
            id              TEXT PRIMARY KEY,
            task_id         TEXT REFERENCES tasks(id) ON DELETE CASCADE,
            source_filename TEXT NOT NULL,
            file_format     TEXT NOT NULL,
            raw_text        TEXT,
            structured_json TEXT,
            parse_confidence TEXT,
            status          TEXT DEFAULT 'pending',
            error_message   TEXT,
            processed_at    TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS scores (
            id              TEXT PRIMARY KEY,
            resume_id       TEXT REFERENCES resumes(id) ON DELETE CASCADE UNIQUE,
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
            strengths_json      TEXT,
            concerns_json       TEXT,
            scored_at           TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE INDEX IF NOT EXISTS idx_resumes_task_id ON resumes(task_id);
        CREATE INDEX IF NOT EXISTS idx_scores_resume_id ON scores(resume_id);
    """)

    await db.commit()


async def create_task(task_id: str, job_position: str, total_files: int) -> dict:
    """创建新任务"""
    db = await get_db()
    await db.execute(
        "INSERT INTO tasks (id, job_position, total_files) VALUES (?, ?, ?)",
        (task_id, job_position, total_files)
    )
    await db.commit()
    return {"id": task_id, "status": "pending", "total_files": total_files}


async def update_task(task_id: str, **kwargs) -> None:
    """更新任务状态"""
    db = await get_db()
    set_clause = ", ".join(f"{k} = ?" for k in kwargs.keys())
    values = list(kwargs.values()) + [task_id]
    await db.execute(f"UPDATE tasks SET {set_clause} WHERE id = ?", values)
    await db.commit()


async def get_task(task_id: str) -> dict:
    """获取任务详情"""
    db = await get_db()
    cursor = await db.execute("SELECT * FROM tasks WHERE id = ?", (task_id,))
    row = await cursor.fetchone()
    return dict(row) if row else None


async def get_all_tasks() -> list:
    """获取所有任务"""
    db = await get_db()
    cursor = await db.execute("SELECT * FROM tasks ORDER BY created_at DESC")
    rows = await cursor.fetchall()
    return [dict(row) for row in rows]


async def delete_task(task_id: str) -> bool:
    """删除任务及关联数据"""
    db = await get_db()
    await db.execute("DELETE FROM scores WHERE resume_id IN (SELECT id FROM resumes WHERE task_id = ?)", (task_id,))
    await db.execute("DELETE FROM resumes WHERE task_id = ?", (task_id,))
    await db.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
    await db.commit()
    return True


async def create_resume(resume_id: str, task_id: str, filename: str, file_format: str) -> dict:
    """创建简历记录"""
    db = await get_db()
    await db.execute(
        "INSERT INTO resumes (id, task_id, source_filename, file_format) VALUES (?, ?, ?, ?)",
        (resume_id, task_id, filename, file_format)
    )
    await db.commit()
    return {"id": resume_id, "task_id": task_id, "filename": filename}


async def update_resume(resume_id: str, **kwargs) -> None:
    """更新简历记录"""
    db = await get_db()
    set_clause = ", ".join(f"{k} = ?" for k in kwargs.keys())
    values = list(kwargs.values()) + [resume_id]
    await db.execute(f"UPDATE resumes SET {set_clause} WHERE id = ?", values)
    await db.commit()


async def get_resume(resume_id: str) -> dict:
    """获取简历详情"""
    db = await get_db()
    cursor = await db.execute("SELECT * FROM resumes WHERE id = ?", (resume_id,))
    row = await cursor.fetchone()
    return dict(row) if row else None


async def get_task_resumes(task_id: str) -> list:
    """获取任务下所有简历"""
    db = await get_db()
    cursor = await db.execute("SELECT * FROM resumes WHERE task_id = ? ORDER BY processed_at", (task_id,))
    rows = await cursor.fetchall()
    return [dict(row) for row in rows]


async def create_score(score_id: str, resume_id: str, scores: dict) -> dict:
    """创建评分记录"""
    db = await get_db()
    await db.execute("""
        INSERT INTO scores (id, resume_id, aesthetics_score, skill_score, project_score,
                          work_score, english_score, eval_score, edu_score, total_score,
                          recommendation, overall_comment, strengths_json, concerns_json)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        score_id, resume_id,
        scores["aesthetics_score"],
        scores["skill_score"],
        scores["project_score"],
        scores["work_score"],
        scores["english_score"],
        scores["eval_score"],
        scores["edu_score"],
        scores["total_score"],
        scores["recommendation"],
        scores["overall_comment"],
        scores["strengths_json"],
        scores["concerns_json"]
    ))
    await db.commit()
    return {"id": score_id, "resume_id": resume_id}


async def get_task_scores(task_id: str) -> list:
    """获取任务下所有评分（带简历信息）"""
    db = await get_db()
    cursor = await db.execute("""
        SELECT s.*, r.source_filename, r.file_format, r.structured_json, r.parse_confidence
        FROM scores s
        JOIN resumes r ON s.resume_id = r.id
        WHERE r.task_id = ?
        ORDER BY s.total_score DESC
    """, (task_id,))
    rows = await cursor.fetchall()
    return [dict(row) for row in rows]


async def get_score_by_resume(resume_id: str) -> dict:
    """获取简历的评分"""
    db = await get_db()
    cursor = await db.execute("SELECT * FROM scores WHERE resume_id = ?", (resume_id,))
    row = await cursor.fetchone()
    return dict(row) if row else None
