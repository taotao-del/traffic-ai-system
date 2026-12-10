# 🚦 树莓派交通标志智能监测与 AI 交规助手系统

基于 **FastAPI + MySQL 8.4 + DeepSeek 大模型（RAG） + pytest 自动化测试** 打造的交通标志识别后台与智能分析系统，支持树莓派端识别结果上报、多表联查设备位置、AI 自动生成道路安全日报、本地私有交规知识库 RAG 问答及全链路接口自动化测试。

## 📸 系统运行效果

![系统可视化大屏效果](docs/dashboard.jpg)

---

## 🏗️ 系统架构

```text
树莓派端 / 浏览器可视化大屏 (index.html)
        │  HTTP REST API (GET / POST / DELETE)
        ▼
FastAPI 后端服务 (main.py · 8000 端口)
   ├── 增删查/分组统计/多表 LEFT JOIN ──▶ MySQL 8.4 (traffic_db · 3306 端口)
   │                                       ├── sign    (识别记录表)
   │                                       └── devices (设备档案表)
   ├── 本地私有知识库切块检索 (RAG)    ──▶ rules.txt
   └── 安全建议 / 监测日报 / RAG 生成  ──▶ DeepSeek API (.env 安全管理密钥)

pytest + JSON 数据驱动测试 (tests/test_api.py) ──▶ 自动校验全链路并输出 HTML 报告
```

---

## ✨ 核心亮点

- **RESTful 后端与参数校验**：基于 FastAPI + Pydantic，自动校验上报数据结构（类型错误/缺字段拦截返回 `422`）并自带 Swagger 接口文档（`/docs`）。
- **MySQL 8.4 多表联查（`LEFT JOIN`）**：采用 `sign`（识别记录）与 `devices`（设备档案）双表分离设计，查询时通过 `LEFT JOIN` 动态关联安装路口与负责人，未登记设备自动保留记录并标注 `NULL`。
- **大模型应用与轻量级 RAG**：集成 DeepSeek API，支持单标志安全驾驶提醒、结合 MySQL 实时统计自动撰写安全日报，以及基于本地交规手册 `rules.txt` 的 RAG 问答（有效防止 AI 幻觉）。
- **全链路自动化测试**：基于 `pytest + requests + JSON` 实现数据驱动接口测试，覆盖「上传 → 验证 `LEFT JOIN` → 清理测试数据」、阈值筛选、分组统计与 `422` 异常校验，支持通过 `pytest-html` 一键输出可视化测试报告。

---

## 🛠️ 技术栈

| 模块 | 技术选型 |
| :--- | :--- |
| 后端框架 | Python 3 / FastAPI / Uvicorn / Pydantic |
| 数据库 | MySQL 8.4 / PyMySQL (`DictCursor`) |
| AI 与 RAG | DeepSeek API / 文本切块检索增强生成 |
| 前端展示 | 原生 HTML / CSS / Fetch API（含实时 API 透视日志窗） |
| 自动化测试 | pytest / requests / JSON 数据驱动 / pytest-html |

---

## 📡 核心 API 接口一览

| 方法 | 路径 | 功能说明 |
| :--- | :--- | :--- |
| `GET` | `/` | 打开可视化监测大屏 |
| `POST` | `/upload` | 接收树莓派识别结果并写入 MySQL |
| `GET` | `/records` | 多表 `LEFT JOIN` 查询历史记录、安装路口与负责人 |
| `GET` | `/high?min_conf=0.92` | 按置信度阈值筛选高置信度记录 |
| `GET` | `/stats` | 按交通标志类型分组统计识别次数（`GROUP BY`） |
| `DELETE` | `/records/{record_id}` | 按 ID 删除指定记录 |
| `GET` | `/ai-advice?sign=...` | 调用 DeepSeek 生成单条安全驾驶建议 |
| `GET` | `/ai-summary` | 读取 MySQL 统计并生成《今日道路安全监测日报》 |
| `GET` | `/ai-rag?question=...` | 检索本地 `rules.txt` 知识库并进行 RAG 问答 |

---

## 🚀 快速启动指南

### 1. 克隆项目并安装依赖
```bash
git clone https://github.com/taotao-del/traffic-ai-system.git
cd traffic-ai-system
pip install -r requirements.txt
```

### 2. 配置环境变量
复制 `.env.example` 为 `.env`，填入你本机的 MySQL 密码和 DeepSeek API Key：
```env
MYSQL_HOST=127.0.0.1
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=你的MySQL密码
MYSQL_DB=traffic_db
DEEPSEEK_API_KEY=你的DeepSeek_API_Key
```

### 3. 初始化 MySQL 数据库与示例设备
确保本机 MySQL 8.4 服务运行在 `3306` 端口后执行：
```bash
python init_db.py
```

### 4. 启动后端服务
```bash
uvicorn main:app
```
打开浏览器访问：
- 可视化监测大屏：`http://127.0.0.1:8000`
- Swagger 交互式接口文档：`http://127.0.0.1:8000/docs`

---

## 🧪 运行接口自动化测试并生成报告

保持服务运行，新开终端执行：
```bash
pytest tests/test_api.py -vv --html=report.html --self-contained-html
```
运行完成后用浏览器打开生成的 `report.html` 即可查看详细耗时与通过情况。
