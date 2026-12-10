"""一键初始化 MySQL 数据库、建表（sign & devices）并写入示例设备数据。"""

import os
import pymysql
from dotenv import load_dotenv

load_dotenv()

HOST = os.getenv("MYSQL_HOST", "127.0.0.1")
PORT = int(os.getenv("MYSQL_PORT", "3306"))
USER = os.getenv("MYSQL_USER", "root")
PWD = os.getenv("MYSQL_PASSWORD", "")
DB = os.getenv("MYSQL_DB", "traffic_db")


def init_database():
    # 1. 创建数据库
    conn = pymysql.connect(host=HOST, port=PORT, user=USER, password=PWD, charset="utf8mb4")
    cur = conn.cursor()
    cur.execute(f"CREATE DATABASE IF NOT EXISTS {DB} DEFAULT CHARSET utf8mb4")
    conn.select_db(DB)

    # 2. 创建【交通标志识别记录表 sign】
    cur.execute("""
        CREATE TABLE IF NOT EXISTS sign (
            id INT PRIMARY KEY AUTO_INCREMENT,
            name VARCHAR(50) NOT NULL,
            conf FLOAT NOT NULL,
            device VARCHAR(50) NOT NULL
        )
    """)

    # 3. 创建【树莓派设备档案表 devices】
    cur.execute("""
        CREATE TABLE IF NOT EXISTS devices (
            device_name VARCHAR(50) PRIMARY KEY,
            location VARCHAR(50),
            owner VARCHAR(50)
        )
    """)

    # 4. 写入示例设备（INSERT IGNORE 防止重复执行报错）
    cur.executemany(
        "INSERT IGNORE INTO devices (device_name, location, owner) VALUES (%s, %s, %s)",
        [
            ("树莓派一号", "东门路口", "张三"),
            ("树莓派二号", "图书馆路口", "李四"),
        ]
    )
    conn.commit()
    conn.close()
    print(f"数据库 {DB} 及表 sign、devices 初始化完成！")


if __name__ == "__main__":
    init_database()
