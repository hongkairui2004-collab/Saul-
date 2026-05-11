"""
商品文案生成系统 - 简化版
只保存到本地数据库，不依赖第三方草稿箱

运行方法：
python app.py
"""

from fastapi import FastAPI, Form
from fastapi.responses import HTMLResponse
import sqlite3
import os
from datetime import datetime

app = FastAPI()

DB_FILE = "drafts.db"


def get_db():
    """获取数据库连接"""
    return sqlite3.connect(DB_FILE)


def init_db():
    """初始化数据库"""
    if not os.path.exists(DB_FILE):
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE drafts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_name TEXT NOT NULL,
                selling_points TEXT,
                generated_copy TEXT,
                status TEXT DEFAULT 'DRAFT',
                result_link TEXT,
                fail_reason TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.commit()
        conn.close()
        print("数据库初始化完成")


def generate_ad_copies(product_name: str, usp: str) -> str:
    """生成12段结构化种草文案"""
    copies = [
        f"挖到宝了！最近被问了无数次的{product_name}，终于舍得来给你们种草了！",
        f"这波真的赢麻了！{product_name}，懂的都懂，属于是闭眼入都不会错的款！",
        f"先说说版型！{product_name}的剪裁非常利落，上头效果一绝，不软塌不变形。",
        f"修饰脸型这块拿捏得死死的！无论圆脸方脸都能驾驭，戴上秒变精致小脸。",
        f"日常通勤、逛街约会、运动健身随便搭！一件{product_name}搞定所有场合，省心又好看。",
        f"颜色方面必须夸！黑白色经典百搭，卡其色温柔气质，颜色都很正不踩雷。",
        f"材质这块有讲究！面料摸起来很有质感，不是那种廉价的薄款，穿起来挺括有型。",
        f"佩戴感必须打满分！{usp}，佩戴一整天也没有负担，舒适度直接拉满。",
        f"细节做工也很到位！走线工整平整，没有多余的线头，品质感肉眼可见。",
        f"实用性更不用说了！{product_name}，经久耐穿不易起球，好打理不易变形。",
        f"总之，{usp}，品质和颜值都在线！这个价格能买到真的太值了，姐妹们冲！",
        f"好啦不说啦，点击下方链接就能入手同款，早买早美，错过等明年！",
    ]
    return "\n".join(copies)


# ==================== 页面 ====================

@app.get("/", response_class=HTMLResponse)
async def home():
    """首页"""
    with open("templates/index.html", "r", encoding="utf-8") as f:
        return f.read()


# ==================== API ====================

@app.post("/api/generate")
async def generate(product_name: str = Form(...), usp: str = Form(...)):
    """生成文案并保存为草稿（状态为DRAFT，不自动发布）"""

    # 1. 生成文案
    copy = generate_ad_copies(product_name, usp)

    # 2. 保存到数据库（状态设为 DRAFT，不自动发布）
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO drafts (product_name, selling_points, generated_copy, status)
        VALUES (?, ?, ?, 'DRAFT')
    """, (product_name, usp, copy))
    draft_id = cursor.lastrowid
    conn.commit()
    conn.close()

    return {
        "success": True,
        "draft_id": draft_id,
        "copy": copy,
        "message": "已提交自动发布"
    }


@app.post("/api/publish-direct")
async def publish_direct(final_copy: str = Form(...)):
    """
    直接接收用户输入的文案内容，自动发布群接龙
    用户输入自己的文案，直接触发自动发布
    """
    import subprocess
    import sys

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO drafts (product_name, selling_points, generated_copy, status)
        VALUES (?, ?, ?, 'WAITING')
    """, ('用户自定义文案', '', final_copy))
    draft_id = cursor.lastrowid
    conn.commit()
    conn.close()

    # 启动 auto_publish.py 子进程
    python_path = sys.executable
    subprocess.Popen(
        [python_path, "auto_publish.py", str(draft_id)],
        cwd=os.path.dirname(os.path.abspath(__file__)) or ".",
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL
    )

    return {
        "success": True,
        "draft_id": draft_id,
        "message": "自动发布已启动，请等待完成"
    }


@app.get("/api/drafts")
async def get_drafts():
    """获取所有草稿"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, product_name, selling_points, generated_copy, status,
               result_link, fail_reason, created_at
        FROM drafts
        ORDER BY created_at DESC
    """)
    rows = cursor.fetchall()
    conn.close()

    drafts = []
    for row in rows:
        drafts.append({
            "id": row[0],
            "product_name": row[1],
            "selling_points": row[2],
            "generated_copy": row[3],
            "status": row[4],
            "result_link": row[5] or "",
            "fail_reason": row[6] or "",
            "created_at": row[7]
        })

    return {"drafts": drafts}


# ==================== 调试接口 ====================

@app.get("/debug/drafts")
async def debug_drafts():
    """调试接口 - 返回所有草稿的关键字段"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, product_name, status, result_link, fail_reason
        FROM drafts
        ORDER BY id DESC
    """)
    rows = cursor.fetchall()
    conn.close()

    drafts = []
    for row in rows:
        drafts.append({
            "id": row[0],
            "product_name": row[1],
            "status": row[2],
            "result_link": row[3] or "",
            "fail_reason": row[4] or ""
        })

    return {"drafts": drafts, "total": len(drafts)}


@app.get("/debug/draft/{draft_id}")
async def debug_draft(draft_id: int):
    """调试接口 - 返回单个草稿的详细信息"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, product_name, selling_points, generated_copy, status,
               result_link, fail_reason, created_at, updated_at
        FROM drafts
        WHERE id = ?
    """, (draft_id,))
    row = cursor.fetchone()
    conn.close()

    if not row:
        return {"error": "草稿不存在"}

    return {
        "id": row[0],
        "product_name": row[1],
        "selling_points": row[2],
        "generated_copy": row[3],
        "status": row[4],
        "result_link": row[5] or "",
        "fail_reason": row[6] or "",
        "created_at": row[7],
        "updated_at": row[8]
    }


# ==================== 发布相关 API ====================

@app.post("/api/publish/{draft_id}")
async def publish(draft_id: int):
    """将草稿设为待发布"""
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("SELECT id, status FROM drafts WHERE id = ?", (draft_id,))
    row = cursor.fetchone()

    if not row:
        conn.close()
        return {"success": False, "error": "草稿不存在"}

    if row[1] not in ('DRAFT', 'FAILED'):
        conn.close()
        return {"success": False, "error": f"草稿状态为 {row[1]}，不能发布"}

    cursor.execute("""
        UPDATE drafts
        SET status = 'WAITING', updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
    """, (draft_id,))
    conn.commit()
    conn.close()

    return {"success": True, "message": "已提交发布"}


@app.post("/api/auto-publish/{draft_id}")
async def auto_publish(draft_id: int):
    """触发自动发布（启动 auto_publish.py 子进程）"""
    import subprocess
    import sys

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, status FROM drafts WHERE id = ?", (draft_id,))
    row = cursor.fetchone()

    if not row:
        conn.close()
        return {"success": False, "error": "草稿不存在"}

    if row[1] not in ('DRAFT', 'FAILED'):
        conn.close()
        return {"success": False, "error": f"草稿状态为 {row[1]}，不能发布"}

    # 更新状态为 WAITING
    cursor.execute("""
        UPDATE drafts
        SET status = 'WAITING', updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
    """, (draft_id,))
    conn.commit()
    conn.close()

    # 启动 auto_publish.py 子进程
    try:
        # 在后台启动发布脚本
        python_path = sys.executable
        subprocess.Popen(
            [python_path, "auto_publish.py", str(draft_id)],
            cwd=os.path.dirname(os.path.abspath(__file__)) or ".",
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )
        return {"success": True, "message": "自动发布已启动"}
    except Exception as e:
        return {"success": False, "error": str(e)}


@app.get("/api/next")
async def get_next():
    """获取下一个待发布草稿（供 Playwright 使用）"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, product_name, selling_points, generated_copy
        FROM drafts
        WHERE status = 'WAITING'
        ORDER BY created_at ASC
        LIMIT 1
    """)
    row = cursor.fetchone()
    conn.close()

    if not row:
        return {"draft": None}

    return {
        "draft": {
            "id": row[0],
            "product_name": row[1],
            "selling_points": row[2],
            "generated_copy": row[3]
        }
    }


@app.post("/api/done/{draft_id}")
async def mark_done(draft_id: int, url: str = ""):
    """标记为发布成功"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE drafts
        SET status = 'SUCCESS', result_link = ?, updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
    """, (url, draft_id))
    conn.commit()
    conn.close()
    return {"success": True}


@app.post("/api/failed/{draft_id}")
async def mark_failed(draft_id: int, reason: str = ""):
    """标记为发布失败"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE drafts
        SET status = 'FAILED', fail_reason = ?, updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
    """, (reason, draft_id))
    conn.commit()
    conn.close()
    return {"success": True}


@app.delete("/api/draft/{draft_id}")
async def delete_draft(draft_id: int):
    """删除草稿"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM drafts WHERE id = ?", (draft_id,))
    conn.commit()
    conn.close()
    return {"success": True, "deleted_id": draft_id}


# ==================== 启动 ====================

if __name__ == "__main__":
    import uvicorn
    init_db()
    uvicorn.run(app, host="127.0.0.1", port=8000)
