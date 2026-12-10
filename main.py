"""树莓派交通标志智能监测与 AI 交规助手后端服务（FastAPI + MySQL 8.4 + DeepSeek + RAG）。"""

import os
import pymysql
import requests
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.responses import FileResponse
from pydantic import BaseModel

load_dotenv()

MYSQL_HOST = os.getenv("MYSQL_HOST", "127.0.0.1")
MYSQL_PORT = int(os.getenv("MYSQL_PORT", "3306"))
MYSQL_USER = os.getenv("MYSQL_USER", "root")
MYSQL_PWD = os.getenv("MYSQL_PASSWORD", "")
MYSQL_DB = os.getenv("MYSQL_DB", "traffic_db")
API_KEY = os.getenv("DEEPSEEK_API_KEY", "")

app = FastAPI(title="树莓派交通标志智能监测与 AI 交规助手系统")


def get_conn():
    """创建并返回 MySQL 数据库连接（开启 DictCursor 直接返回字典列表）。"""
    return pymysql.connect(
        host=MYSQL_HOST,
        port=MYSQL_PORT,
        user=MYSQL_USER,
        password=MYSQL_PWD,
        database=MYSQL_DB,
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor
    )


class SignItem(BaseModel):
    """树莓派上传识别结果的请求体校验模型。"""
    sign: str
    conf: float
    device: str


@app.get("/")
def home():
    """返回可视化监测大屏首页。"""
    return FileResponse("index.html")


@app.post("/upload")
def upload_sign(item: SignItem):
    """接收树莓派识别到的交通标志并写入 MySQL。"""
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO sign (name, conf, device) VALUES (%s, %s, %s)",
        (item.sign, item.conf, item.device)
    )
    conn.commit()
    conn.close()
    return {"msg": "成功存入 MySQL！", "data": item}


@app.get("/records")
def get_records():
    """通过 LEFT JOIN 联表查询识别记录及设备安装路口、负责人。"""
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        SELECT s.id, s.name, s.conf, s.device, d.location, d.owner
        FROM sign s
        LEFT JOIN devices d ON s.device = d.device_name
        ORDER BY s.id DESC
    """)
    rows = cur.fetchall()
    conn.close()
    return {"count": len(rows), "records": rows}


@app.get("/high")
def get_high(min_conf: float):
    """按最低置信度阈值筛选高置信度识别记录（含 LEFT JOIN 设备信息）。"""
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        SELECT s.id, s.name, s.conf, s.device, d.location, d.owner
        FROM sign s
        LEFT JOIN devices d ON s.device = d.device_name
        WHERE s.conf >= %s
        ORDER BY s.id DESC
    """, (min_conf,))
    rows = cur.fetchall()
    conn.close()
    return {"min_conf": min_conf, "count": len(rows), "records": rows}


@app.get("/stats")
def get_stats():
    """按标志类型分组统计识别次数。"""
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT name, COUNT(*) AS cnt FROM sign GROUP BY name")
    rows = cur.fetchall()
    conn.close()
    return {"stats": rows}


@app.delete("/records/{record_id}")
def delete_record(record_id: int):
    """按记录 ID 删除指定识别记录。"""
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("DELETE FROM sign WHERE id = %s", (record_id,))
    conn.commit()
    conn.close()
    return {"msg": f"已删除第 {record_id} 条记录"}


@app.get("/ai-advice")
def get_ai_advice(sign: str):
    """调用 DeepSeek 大模型生成单条交通标志安全驾驶建议。"""
    url = "https://api.deepseek.com/chat/completions"
    headers = {"Authorization": f"Bearer {API_KEY}"}
    payload = {
        "model": "deepseek-chat",
        "messages": [
            {"role": "system", "content": "你是一个简短专业的交通安全助手"},
            {"role": "user", "content": f"前方出现{sign}标志，请用一句话给出简短的安全驾驶提醒"}
        ]
    }
    res = requests.post(url, headers=headers, json=payload, timeout=30)
    answer = res.json()["choices"][0]["message"]["content"]
    return {"sign": sign, "advice": answer}


@app.get("/ai-summary")
def get_ai_summary():
    """读取 MySQL 统计数据，调用 DeepSeek 自动生成《今日道路安全监测日报》。"""
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT name, COUNT(*) AS cnt FROM sign GROUP BY name")
    rows = cur.fetchall()
    conn.close()
    if not rows:
        return {"stats": [], "report": "当前 MySQL 数据库暂无记录，无法生成日报。"}
    url = "https://api.deepseek.com/chat/completions"
    headers = {"Authorization": f"Bearer {API_KEY}"}
    payload = {
        "model": "deepseek-chat",
        "messages": [
            {"role": "system", "content": "你是一个道路安全监测日报助手"},
            {"role": "user", "content": f"以下是今日树莓派识别到的交通标志统计：{rows}。请根据这些真实数据，写一份100字以内的简明《今日道路安全监测日报》和驾驶提醒。"}
        ]
    }
    res = requests.post(url, headers=headers, json=payload, timeout=30)
    answer = res.json()["choices"][0]["message"]["content"]
    return {"stats": rows, "report": answer}


@app.get("/ai-rag")
def get_ai_rag(question: str):
    """基于本地 rules.txt 知识库的轻量级 RAG 问答（切块 -> 检索 -> 增强生成）。"""
    with open("rules.txt", "r", encoding="utf-8") as f:
        text = f.read()
    chunks = text.split("\n\n")
    matched = []
    for chunk in chunks:
        hit = 0
        for ch in set(question):
            if ch in chunk:
                hit += 1
        if hit >= 2:
            matched.append(chunk)
    context = "\n".join(matched)
    prompt = f"""请严格根据下面【参考资料】回答用户问题。如果【参考资料】为空没有提到答案，请直接回答：“知识库未找到相关规定”，绝不能自己编造！
【参考资料】
{context}
【用户问题】
{question}
"""
    url = "https://api.deepseek.com/chat/completions"
    headers = {"Authorization": f"Bearer {API_KEY}"}
    payload = {
        "model": "deepseek-chat",
        "messages": [
            {"role": "system", "content": "你是一个严谨的交通法规知识助手"},
            {"role": "user", "content": prompt}
        ]
    }
    res = requests.post(url, headers=headers, json=payload, timeout=30)
    answer = res.json()["choices"][0]["message"]["content"]
    return {"question": question, "matched_count": len(matched), "answer": answer}
