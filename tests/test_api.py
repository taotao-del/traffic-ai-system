"""FastAPI + MySQL 接口全链路自动化测试套件（pytest + JSON 数据驱动）。"""

import json
import os
import pytest
import requests

BASE = "http://127.0.0.1:8000"

# 从 JSON 文件加载异常测试用例（数据驱动测试：测试数据与代码分离）
CASES_PATH = os.path.join(os.path.dirname(__file__), "invalid_cases.json")
with open(CASES_PATH, "r", encoding="utf-8") as f:
    INVALID_CASES = json.load(f)


def test_upload_join_and_delete():
    """全链路闭环测试：上传 -> 验证 MySQL LEFT JOIN -> 删除测试数据避免污染数据库。"""
    # 1. 上传测试记录
    res_up = requests.post(
        f"{BASE}/upload",
        json={"sign": "测试限速", "conf": 0.99, "device": "树莓派一号"},
        timeout=5
    )
    assert res_up.status_code == 200

    # 2. 查询最新记录，验证多表 LEFT JOIN 正确关联出设备路口与负责人
    res_list = requests.get(f"{BASE}/records", timeout=5)
    assert res_list.status_code == 200
    latest = res_list.json()["records"][0]
    assert latest["name"] == "测试限速"
    assert latest["location"] == "东门路口"
    assert latest["owner"] == "张三"

    # 3. 清理本次测试写入的记录，保持数据库干净
    res_del = requests.delete(f"{BASE}/records/{latest['id']}", timeout=5)
    assert res_del.status_code == 200


def test_high_conf():
    """高置信度筛选测试：验证返回的每条记录均满足阈值条件。"""
    res = requests.get(f"{BASE}/high", params={"min_conf": 0.92}, timeout=5)
    assert res.status_code == 200
    for row in res.json()["records"]:
        assert row["conf"] >= 0.92


def test_stats():
    """分组统计接口测试：验证响应结构包含 stats 字段。"""
    res = requests.get(f"{BASE}/stats", timeout=5)
    assert res.status_code == 200
    assert "stats" in res.json()


@pytest.mark.parametrize("bad_payload", INVALID_CASES)
def test_upload_invalid_422(bad_payload):
    """异常参数数据驱动测试：验证非法类型或缺字段请求均被拦截返回 422。"""
    res = requests.post(f"{BASE}/upload", json=bad_payload, timeout=5)
    assert res.status_code == 422
