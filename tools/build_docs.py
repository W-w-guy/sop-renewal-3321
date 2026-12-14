"""从 verify.py 的真实输出生成 ACCEPTANCE.md。"""
from __future__ import annotations
import os
import re
import subprocess
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(_HERE)

AC_TEXT = {
    "AC1": "三类顾虑各 2 条回应口径",
    "AC2": "挽留措施只写类型，文中没有具体价格",
    "AC3": "离场步骤不少于 5 项",
}
AC_HOW = {
    "AC1": ("三类顾虑各 2 条回应口径——"
            "路径一读 data/sop.json 的 concerns 数组，断言类型恰为 价格/空间/服务，"
            "逐类数条数都是 2，共 6 条 id 互不重复；"
            "路径二（不同源）转去读磁盘上的 docs/scripts_3321.md 与 docs/sop_3321.html，"
            "逐条核对这 6 个编号都在两份产物里渲染出来了（不只查 JSON）。"
            "压边界与全称覆盖：六条逐个检查「顾虑原话/回应口径/可出示依据/禁区」四项是否写全，"
            "逐个比对 id 集合是否恰好 6 个且无重复，不是只看总数。"
            "反向对照：只断言「有 6 条口径」抓不到全堆在一类里——"
            "若价格 6 条、空间与服务 0 条，总数照样是 6；"
            "所以必须逐类数（每类恰 2）并逐类核对类型名。"
            "反证：把「空间」那一类的第 2 条删掉（变异 M01），逐类计数立刻变红。"),
    "AC2": ("挽留措施只写类型，文中没有具体价格——"
            "路径一读 data/sop.json 的 retention_measures，断言 7 项且类型两两不重复，"
            "再读 docs/retention_measures.csv 逐行核对「措施类型」列与真源完全相同；"
            "路径二（不同源）不信那一列，改用 8 条正则逐份扫描全部六份产物——"
            "¥数字 / ￥数字 / 数字元 / 数字万元 / 数字每月 / 数字每天 / 单价:数字 / 价格:数字，"
            "合计命中 0 次才算过。"
            "压边界与全称覆盖：六份产物（话术集、SOP MD、SOP HTML、离场清单、两份 CSV）逐份查，"
            "不看总数只看逐份各自为 0；另反向断言措施表的列名里不含任何「价 / 金额 / 费」字样，"
            "防止把价格换个列名藏起来。"
            "反向对照：只断言「措施表里没有金额列」抓不到别处写了价格——"
            "在话术里塞一句「参考¥18800 元/月」，列名检查照样过而正则扫描会红。"
            "反证：在措施说明里加一个「¥9800 元/月」（变异 M03），本条必须变红。"),
    "AC3": ("离场步骤不少于 5 项——"
            "路径一读 data/sop.json 的 offboarding 数组，断言步数 ≥5（实际 6 步）"
            "并逐项打印步骤名；"
            "路径二（不同源）读 docs/offboarding_steps.csv，逐行核对步骤编号是否从 1 连续到 6，"
            "再在 MD / HTML / 离场清单三份产物里逐个查每个步骤名是否都渲染出来了。"
            "压边界与全称覆盖：6 步逐个检查「责任人 / 时限 / 至少 1 条动作 / 留痕」四项，"
            "另逐词核对工单点名的三项（交还门禁、资料导出、保持联系）是否都在步骤名里——"
            "不能只数步数够了就交差。"
            "反向对照：只断言「步数 ≥5」抓不到把 6 步全写成同一件事——"
            "所以必须同时逐词核对工单点名的三项，并逐个查步骤名是否连续、无重名。"
            "反证：把第 5、6 步删掉（变异 M05），步数断言必须变红；"
            "把「保持联系」改名（变异 M06），逐词核对必须变红。"),
}
AC_CMD = {
    "AC1": "python tools/verify.py   （看 [AC1] 行；或 grep -c '^#### ' docs/scripts_3321.md）",
    "AC2": "python tools/verify.py   （看 [AC2] 行；或 grep -nE '[0-9]+元' docs/*.md docs/*.html docs/*.csv）",
    "AC3": "python tools/verify.py   （看 [AC3] 行；或 cat docs/offboarding_steps.csv）",
}


def run_verify():
    r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "verify.py")],
                       cwd=ROOT, capture_output=True, text=True,
                       encoding="utf-8", errors="ignore", timeout=900)
    return r.returncode, (r.stdout or "")


def main():
    rc, out = run_verify()
    lines = [l for l in out.splitlines()
             if l.startswith("[PASS]") or l.startswith("[FAIL]")]
    by = {}
    for l in lines:
        m = re.match(r"\[(PASS|FAIL)\] \[(AC\d+|范围)\]", l)
        if m:
            by.setdefault(m.group(2), []).append(l)
    parts = ["# 验收说明（ACCEPTANCE）", "",
             "本文件由 `tools/build_docs.py` 从 `tools/verify.py` 的真实输出生成，",
             "下面每条「实际输出原文」都是那次运行的逐字输出，没有手工改写。", "",
             "复跑：`python tools/gen.py && python tools/verify.py`", "",
             "【验收证据（四元组）】", ""]
    for ac in ("AC1", "AC2", "AC3"):
        parts.append("%s 原文：%s" % (ac, AC_TEXT[ac]))
        parts.append("判定方式：%s" % AC_HOW[ac])
        parts.append("复核命令：%s" % AC_CMD[ac])
        parts.append("实际输出原文：")
        for l in by.get(ac, []):
            parts.append(l)
        parts.append("")
    parts.append("## 范围类证据（非 AC，属交付物完整性）")
    parts.append("")
    parts.append("复核命令：python tools/verify.py   （看 [范围] 行）")
    parts.append("实际输出原文：")
    for l in by.get("范围", []):
        parts.append(l)
    parts.append("")
    parts.append("## 附录：三份交付物同源")
    parts.append("")
    parts.append("续约话术集、挽留措施类型表、离场步骤清单（含两份 CSV 与 SOP 正文 HTML）")
    parts.append("全部由 `pkg/render.py` 从 `data/sop.json` 渲染，改一处六份同步。")
    parts.append("复跑：`python tools/gen.py`。")
    parts.append("")
    with open(os.path.join(ROOT, "ACCEPTANCE.md"), "w", encoding="utf-8",
              newline="\n") as f:
        f.write("\n".join(parts))
    rc2, out2 = run_verify()
    fails = [l for l in out2.splitlines() if l.startswith("[FAIL]")]
    summ = [l for l in out2.splitlines() if l.startswith("SUMMARY")]
    print("first_rc=%d evidence_lines=%d" % (rc, len(lines)))
    print("final_rc=%d %s" % (rc2, summ[0] if summ else ""))
    for l in fails:
        print(l)
    return 0 if rc2 == 0 else rc2


if __name__ == "__main__":
    sys.exit(main())
