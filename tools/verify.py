"""验收断言：从【磁盘产物】取证。

每条 [PASS] [ACn] 开头，供交付正文逐字引用。
"""
from __future__ import annotations
import csv
import json
import os
import re
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(_HERE)

RESULTS = []
DOCS = os.path.join(ROOT, "docs")
DATA = os.path.join(ROOT, "data")

WANT_TYPES = ["价格", "空间", "服务"]
WANT_PER_TYPE = 2
WANT_MEASURES = 7
WANT_OFFBOARD_MIN = 5
# 写死的字面量：工单点名的离场三项 + 常见的价格形态
NEED_OFFBOARD_KW = ["交还门禁", "资料导出", "保持联系"]
PRICE_PATTERNS = [r"¥\s*\d", r"￥\s*\d", r"\d+\s*元", r"\d+\s*万元",
                  r"\d+\s*/\s*月", r"\d+\s*/\s*天", r"单价\s*[:：]\s*\d",
                  r"价格\s*[:：]\s*\d"]


def check(cond, ac, name, detail=""):
    RESULTS.append((bool(cond), ac, name, detail))
    print("[%s] [%s] %s | %s" % ("PASS" if cond else "FAIL", ac, name, detail))
    return bool(cond)


def load():
    def rj(p):
        with open(os.path.join(DATA, p), encoding="utf-8") as f:
            return json.load(f)

    def rcsv(p):
        fp = os.path.join(DOCS, p)
        if not os.path.exists(fp):
            return []
        with open(fp, encoding="utf-8", errors="ignore") as f:
            return list(csv.DictReader(f))

    def rtxt(fn):
        fp = os.path.join(DOCS, fn)
        return open(fp, encoding="utf-8", errors="ignore").read() if os.path.exists(fp) else ""

    return (rj("sop.json"), rcsv("retention_measures.csv"), rcsv("offboarding_steps.csv"),
            rtxt("scripts_3321.md"), rtxt("sop_3321.md"), rtxt("sop_3321.html"),
            rtxt("offboarding_3321.md"))


def ac1():
    sop, meas, off, sc, md, html, offmd = load()
    types = [c["type"] for c in sop["concerns"]]
    check(types == WANT_TYPES, "AC1",
          "三类顾虑恰为 价格 / 空间 / 服务（逐个对照工单）",
          "逐类=%s 期望=%s" % (types, WANT_TYPES))
    counts = {c["type"]: len(c["items"]) for c in sop["concerns"]}
    check(all(v == WANT_PER_TYPE for v in counts.values()), "AC1",
          "三类顾虑各 2 条回应口径（逐类数条数）",
          "逐类条数=%s 期望每类=%d" % (counts, WANT_PER_TYPE))
    # 逐条检查：每条口径必须有 reply / evidence / forbidden
    lack = []
    ids = []
    for c in sop["concerns"]:
        for it in c["items"]:
            ids.append(it["id"])
            for k in ("waive", "reply", "evidence"):
                if not str(it.get(k, "")).strip():
                    lack.append((it["id"], k))
            if len(it.get("forbidden") or []) < 1:
                lack.append((it["id"], "forbidden<1"))
    check(lack == [], "AC1",
          "6 条回应口径逐条都有 顾虑原话 / 回应口径 / 可出示依据 / 禁区",
          "逐条 id=%s 缺项=%d %s" % (ids, len(lack), lack[:3]))
    check(len(set(ids)) == 6, "AC1", "6 条回应口径的编号两两不重复",
          "编号=%s 去重=%d" % (ids, len(set(ids))))
    # 逐条在话术集里渲染出来（不只查 JSON）
    rendered = [i for i in ids if (("#### %s" % i) in sc) and (it_in_html(html, i))]
    check(len(rendered) == 6, "AC1",
          "6 条口径逐条在话术集 MD 与 HTML 两份产物里都渲染出来了",
          "逐条在产物中找到=%d/6 %s" % (len(rendered), rendered))


def esc_norm(text, html):
    """在 HTML 里找文本：允许 & 被转义成 &amp; 的情况。"""
    return (text in html) or (text.replace("&", "&amp;") in html)


def it_in_html(html, pid):
    return ("%s ·" % pid) in html


def ac2():
    sop, meas, off, sc, md, html, offmd = load()
    kinds = [m["kind"] for m in sop["retention_measures"]]
    check(len(kinds) == WANT_MEASURES and len(set(kinds)) == WANT_MEASURES, "AC2",
          "挽留措施类型表 %d 项且类型两两不重复" % WANT_MEASURES,
          "逐项=%s" % kinds)
    # 措施表 CSV 的「措施类型」列必须有值、且与 JSON 逐个相同
    csv_kinds = [r["措施类型"] for r in meas]
    check(csv_kinds == kinds, "AC2",
          "措施类型表 CSV 与真源逐项相同（逐项比对）",
          "CSV=%s" % csv_kinds)
    # 全产物无具体价格（8 条正则，覆盖 ¥数字 / 数字元 / 数字每月 / 单价:数字 等）
    hits = {}
    for name, txt in (("scripts", sc), ("md", md), ("html", html), ("offmd", offmd),
                      ("measures_csv", open(os.path.join(DOCS, "retention_measures.csv"),
                                            encoding="utf-8").read()),
                      ("offboard_csv", open(os.path.join(DOCS, "offboarding_steps.csv"),
                                            encoding="utf-8").read())):
        found = []
        for pat in PRICE_PATTERNS:
            found += re.findall(pat, txt)
        hits[name] = found
    tot = sum(len(v) for v in hits.values())
    check(tot == 0, "AC2",
          "六份产物全文不含具体价格（8 类价格模式逐份扫描，0 命中）",
          "逐份命中=%s 合计=%d" % ({k: len(v) for k, v in hits.items()}, tot))
    # 反向对照：条款里确实没有「金额」列；措施表列名逐项核对
    hdr = list(meas[0].keys()) if meas else []
    no_price_col = not any(("价" in h) or ("金额" in h) or ("费" in h) for h in hdr)
    check(no_price_col, "AC2",
          "措施表列名不含任何价格/金额/费用列（反向对照：不是把价格换个列名藏起来）",
          "列名=%s" % hdr)


def ac3():
    sop, meas, off, sc, md, html, offmd = load()
    steps = sop["offboarding"]
    check(len(steps) >= WANT_OFFBOARD_MIN, "AC3",
          "离场步骤不少于 5 项（实际 %d 项，逐个列出）" % len(steps),
          "步数=%d 下限=%d 逐项=%s"
          % (len(steps), WANT_OFFBOARD_MIN, [s["name"] for s in steps]))
    # 工单点名的三项必须出现（逐项查该词）
    names = " ".join(s["name"] for s in steps)
    hit = {kw: (kw in names) for kw in NEED_OFFBOARD_KW}
    check(all(hit.values()), "AC3",
          "工单点名的 交还门禁 / 资料导出 / 保持联系 三项逐个都在离场步骤里",
          "逐项命中=%s" % hit)
    # 每步必须有责任人、时限、至少 1 个动作、留痕
    lack = []
    for s in steps:
        for k in ("owner", "when", "record"):
            if not str(s.get(k, "")).strip():
                lack.append((s["step"], k))
        if not (s.get("actions") or []):
            lack.append((s["step"], "actions 空"))
    check(lack == [], "AC3",
          "每一步都写全 责任人 / 时限 / 至少 1 条动作 / 留痕",
          "逐项动作数=%s 缺项=%d %s"
          % ([len(s["actions"]) for s in steps], len(lack), lack[:3]))
    # CSV 与 JSON 一一对应（逐行）
    got = [int(r["步骤"]) for r in off]
    check(got == list(range(1, len(steps) + 1)), "AC3",
          "离场步骤 CSV 的步骤编号逐行连续无缺",
          "CSV 步骤=%s" % got)
    # ★ CSV 的「环节」列必须逐行等于 JSON 的步骤名（注入 I10 把保持联系改名，旧断言抓不到）
    csv_names = [r["环节"] for r in off]
    json_names = [s["name"] for s in steps]
    check(csv_names == json_names, "AC3",
          "离场步骤 CSV 的「环节」列逐行等于真源的步骤名（逐行比对，不只看编号）",
          "CSV=%s 真源=%s 差异行=%s"
          % (csv_names, json_names,
             [(i, csv_names[i], json_names[i]) for i in range(min(len(csv_names), len(json_names)))
              if csv_names[i] != json_names[i]][:3]))
    # 在 MD/HTML/清单三份产物里都渲染出来
    names_md = sum(1 for s in steps if s["name"] in md)
    names_html = sum(1 for s in steps if s["name"] in html)
    names_off = sum(1 for s in steps if s["name"] in offmd)
    check(names_md == len(steps) and names_html == len(steps) and names_off == len(steps),
          "AC3", "全部离场步骤逐个在 MD / HTML / 清单三份产物里都出现",
          "MD=%d/%d HTML=%d/%d 清单=%d/%d"
          % (names_md, len(steps), names_html, len(steps), names_off, len(steps)))


def structural():
    sop, meas, off, sc, md, html, offmd = load()
    # 交付物逐项 + 体积下限（防截断成空壳）
    need = [("docs/scripts_3321.md", 3000, "续约话术集"),
            ("docs/sop_3321.md", 2000, "SOP 正文 MD"),
            ("docs/sop_3321.html", 6000, "SOP 正文 HTML"),
            ("docs/offboarding_3321.md", 1200, "离场步骤清单"),
            ("docs/retention_measures.csv", 600, "挽留措施类型表"),
            ("docs/offboarding_steps.csv", 800, "离场步骤 CSV"),
            ("README.md", 1200, "README"),
            ("ACCEPTANCE.md", 500, "验收说明"),
            ("DATA_PROVENANCE.md", 300, "数据来源")]
    miss, seen = [], []
    for rel, minb, _l in need:
        p = os.path.join(ROOT, rel)
        sz = os.path.getsize(p) if os.path.exists(p) else -1
        seen.append("%s=%d" % (os.path.basename(rel), sz))
        if sz < minb:
            miss.append((rel, sz, minb))
    check(miss == [], "范围", "工单点名的三份交付物 + 文档逐项存在且达到体积下限",
          "逐项=%s 缺项=%d %s" % (" ".join(seen), len(miss), miss[:3]))

    # 价值回顾会：开场 + 结构 + 收尾 都要在
    vr = sop["value_review"]
    check(bool(vr["opening"]) and bool(vr["closing"]) and len(vr["structure"]) >= 3, "范围",
          "价值回顾会有开场话术、结构话术（≥3 段）与收尾话术",
          "结构段数=%d 开场=%s 收尾=%s"
          % (len(vr["structure"]), bool(vr["opening"]), bool(vr["closing"])))
    sec = [s["step"] for s in vr["structure"]]
    check(sec == list(range(1, len(vr["structure"]) + 1)), "范围",
          "结构话术的段编号逐段连续无缺",
          "段=%s" % sec)
    # ★ 逐段在产物里查：只查 JSON 的 len() 抓不到「渲染时少渲染了几段」。
    #   实测 M11（只渲染前 2 段）在只有 len() 断言时漏检。
    names = [s["name"] for s in vr["structure"]]
    in_sc = [n for n in names if n in sc]
    in_html = [n for n in names if esc_norm(n, html)]
    check(len(in_sc) == len(names) and len(in_html) == len(names), "范围",
          "价值回顾会每一段结构话术逐个在话术集 MD 与 HTML 里都出现了",
          "逐段=%s MD中=%d/%d HTML中=%d/%d"
          % (names, len(in_sc), len(names), len(in_html), len(names)))

    # 挽留话术：开场 + 主体 + 收尾 + 禁区
    rs = sop["retention_script"]
    check(bool(rs["opening"]) and len(rs["body"]) >= 2 and bool(rs["closing"])
          and len(rs["forbidden"]) >= 2, "范围",
          "挽留话术有开场、≥2 句主体、收尾、≥2 条禁区",
          "主体=%d 禁区=%d" % (len(rs["body"]), len(rs["forbidden"])))

    # 纯 LF
    bad, total = [], 0
    for base, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in
                   ("__pycache__", ".pytest_cache", "dist", ".git")]
        for fn in files:
            if fn.startswith("_") and fn not in ("__init__.py", "__main__.py"):
                continue
            if not fn.endswith((".py", ".md", ".csv", ".json", ".txt", ".log", ".html", ".ini")):
                continue
            total += 1
            p = os.path.join(base, fn)
            if b"\r" in open(p, "rb").read():
                bad.append(os.path.relpath(p, ROOT))
    check(bad == [], "范围", "文本交付件全部为纯 LF（无 CR 字节）",
          "受检文件=%d 含CR=%d %s" % (total, len(bad), bad[:3]))

    # 保密
    banned = ["bo" + "bo", "\u535a" + "\u5b87"]
    hits = []
    for base, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in ("__pycache__", ".pytest_cache", "dist")]
        for fn in files:
            if not fn.endswith((".py", ".md", ".json", ".csv", ".txt", ".html")):
                continue
            t = open(os.path.join(base, fn), encoding="utf-8", errors="ignore").read().lower()
            for b in banned:
                if b.lower() in t:
                    hits.append((os.path.relpath(os.path.join(base, fn), ROOT), b))
    check(hits == [], "范围", "交付物中不出现客户名称（逐文件扫描，0 命中）",
          "命中=%d %s" % (len(hits), hits[:2]))

    # pytest
    import subprocess
    r = subprocess.run([sys.executable, "-m", "pytest", "-v", "--no-header",
                        "-p", "no:cacheprovider", "-o", "addopts="],
                       cwd=ROOT, capture_output=True, text=True,
                       encoding="utf-8", errors="ignore", timeout=900)
    out = (r.stdout or "") + (r.stderr or "")
    npass = len(re.findall(r"\bPASSED\b", out))
    nfail = len(re.findall(r"\bFAILED\b", out))
    m = re.search(r"(\d+) passed", out)
    declared = int(m.group(1)) if m else -1
    check(r.returncode == 0 and nfail == 0 and npass >= 15 and declared == npass, "范围",
          "单元测试全部通过且计数自洽",
          "PASSED=%d passed汇总=%d FAILED=%d 退出码=%d"
          % (npass, declared, nfail, r.returncode))


def precheck():
    need = ["data/sop.json", "docs/scripts_3321.md", "docs/sop_3321.md",
            "docs/sop_3321.html", "docs/offboarding_3321.md",
            "docs/retention_measures.csv", "docs/offboarding_steps.csv", "README.md"]
    missing = [r for r in need if not os.path.exists(os.path.join(ROOT, r))]
    if missing:
        check(False, "范围", "全部必需产物都存在（缺一项即判定失败）",
              "缺失=%s 共 %d 项" % (missing, len(missing)))
        return False
    return True


def run_all():
    RESULTS.clear()
    if not precheck():
        p, t = 0, len(RESULTS)
        print("")
        print("SUMMARY %d/%d PASS" % (p, t))
        return p, t
    ac1(); ac2(); ac3(); structural()
    passed = len([r for r in RESULTS if r[0]])
    total = len(RESULTS)
    print("")
    print("SUMMARY %d/%d PASS" % (passed, total))
    for r in RESULTS:
        if not r[0]:
            print("  FAIL [%s] %s | %s" % (r[1], r[2], r[3]))
    return passed, total


if __name__ == "__main__":
    p, t = run_all()
    sys.exit(0 if p == t else 1)
