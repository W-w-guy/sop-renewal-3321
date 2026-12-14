"""续约预警 SOP 的内容与产物测试。"""
from __future__ import annotations
import json
import os
import re
import sys

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(_HERE)
sys.path.insert(0, ROOT)

from pkg.render import offboard_rows, measure_rows, load  # noqa: E402


def _txt(name):
    return open(os.path.join(ROOT, "docs", name), encoding="utf-8").read()


# ---------- AC1 三类顾虑各 2 条 ----------
def test_ac1_three_types():
    assert [c["type"] for c in load()["concerns"]] == ["价格", "空间", "服务"]


@pytest.mark.parametrize("idx,ctype", [(0, "价格"), (1, "空间"), (2, "服务")])
def test_ac1_two_items_each(idx, ctype):
    c = load()["concerns"][idx]
    assert c["type"] == ctype
    assert len(c["items"]) == 2


def test_ac1_six_ids_unique():
    ids = [it["id"] for c in load()["concerns"] for it in c["items"]]
    assert len(ids) == 6 and len(set(ids)) == 6


@pytest.mark.parametrize("cid", ["P1", "P2", "S1", "S2", "V1", "V2"])
def test_ac1_item_complete(cid):
    it = [x for c in load()["concerns"] for x in c["items"] if x["id"] == cid][0]
    for k in ("waive", "reply", "evidence"):
        assert str(it[k]).strip(), (cid, k)
    assert len(it["forbidden"]) >= 1


@pytest.mark.parametrize("cid", ["P1", "P2", "S1", "S2", "V1", "V2"])
def test_ac1_rendered_in_scripts(cid):
    sc = _txt("scripts_3321.md")
    assert ("#### %s" % cid) in sc


# ---------- AC2 措施只写类型、无价格 ----------
def test_ac2_seven_measure_types():
    kinds = [m["kind"] for m in load()["retention_measures"]]
    assert len(kinds) == 7 and len(set(kinds)) == 7


def test_ac2_measure_csv_matches():
    rows = measure_rows(load())
    assert [r["措施类型"] for r in rows] == [m["kind"] for m in load()["retention_measures"]]


@pytest.mark.parametrize("pat", [r"¥\s*\d", r"￥\s*\d", r"\d+\s*元",
                                 r"\d+\s*万元", r"\d+\s*/\s*月", r"\d+\s*/\s*天",
                                 r"单价\s*[:：]\s*\d", r"价格\s*[:：]\s*\d"])
def test_ac2_no_price(pat):
    for name in ("scripts_3321.md", "sop_3321.md", "sop_3321.html",
                 "offboarding_3321.md", "retention_measures.csv", "offboarding_steps.csv"):
        found = re.findall(pat, _txt(name))
        assert not found, (name, pat, found[:3])


def test_ac2_no_price_column():
    """措施表的列名里不得出现价/金额/费用（防止换列名藏价格）。"""
    import csv
    with open(os.path.join(ROOT, "docs", "retention_measures.csv"),
              encoding="utf-8") as f:
        hdr = next(csv.reader(f))
    for h in hdr:
        assert ("价" not in h) and ("金额" not in h) and ("费" not in h), h


# ---------- AC3 离场步骤 ----------
def test_ac3_at_least_five_steps():
    assert len(load()["offboarding"]) >= 5


@pytest.mark.parametrize("kw", ["交还门禁", "资料导出", "保持联系"])
def test_ac3_work_order_three_items(kw):
    names = " ".join(s["name"] for s in load()["offboarding"])
    assert kw in names, kw


def test_ac3_steps_complete():
    for s in load()["offboarding"]:
        assert str(s["owner"]).strip()
        assert str(s["when"]).strip()
        assert str(s["record"]).strip()
        assert len(s["actions"]) >= 1


def test_ac3_step_numbers_sequential():
    steps = [s["step"] for s in load()["offboarding"]]
    assert steps == list(range(1, len(steps) + 1))


def test_ac3_csv_matches_json():
    rows = offboard_rows(load())
    assert [int(r["步骤"]) for r in rows] == [s["step"] for s in load()["offboarding"]]


@pytest.mark.parametrize("name", ["交还门禁", "资料导出", "保持联系"])
def test_ac3_rendered_everywhere(name):
    for f in ("sop_3321.md", "sop_3321.html", "offboarding_3321.md"):
        assert name in _txt(f), (f, name)


# ---------- 价值回顾会 ----------
def test_value_review_structure():
    vr = load()["value_review"]
    assert vr["opening"].strip() and vr["closing"].strip()
    assert len(vr["structure"]) >= 3


def test_value_review_in_scripts_md():
    sc = _txt("scripts_3321.md")
    for kw in ("价值回顾会", "开场话术", "收尾话术"):
        assert kw in sc, kw


def test_retention_script_complete():
    rs = load()["retention_script"]
    assert rs["opening"].strip() and rs["closing"].strip()
    assert len(rs["body"]) >= 2 and len(rs["forbidden"]) >= 2
