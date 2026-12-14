"""渲染 3321 的三份交付物：续约话术集、挽留措施类型表、离场步骤清单。

★ 全部服务端渲染；改 data/sop.json 重跑即三份产物同步。
★ 第 2 条 AC「挽留措施只写类型，文中没有具体价格」——本模块不生成任何金额字段，
  验收另用正则扫全产物（0 命中才算过）。
"""
from __future__ import annotations
import csv
import json
import os

_HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(_HERE)
DOCS = os.path.join(ROOT, "docs")

MEASURE_FIELDS = ["编号", "措施类型", "适用触发", "申请对象", "说明"]
OFFBOARD_FIELDS = ["步骤", "环节", "责任人", "时限", "具体动作（逐条）", "留痕"]

PRICE_PATTERNS = [r"¥\s*\d", r"￥\s*\d", r"\d+\s*元", r"\d+\s*万元",
                  r"\d+\s*/\s*月", r"\d+\s*/\s*天", r"单价\s*[:：]\s*\d"]


def load():
    with open(os.path.join(ROOT, "data", "sop.json"), encoding="utf-8") as f:
        return json.load(f)


def esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;"))


def measure_rows(sop):
    return [{"编号": m["id"], "措施类型": m["kind"], "适用触发": m["trigger"],
             "申请对象": m["approver"], "说明": m["note"]}
            for m in sop["retention_measures"]]


def offboard_rows(sop):
    return [{"步骤": "%d" % o["step"], "环节": o["name"], "责任人": o["owner"],
             "时限": o["when"],
             "具体动作（逐条）": " / ".join("%d) %s" % (i + 1, a)
                                       for i, a in enumerate(o["actions"])),
             "留痕": o["record"]}
            for o in sop["offboarding"]]


def write_csv(path, rows, fields):
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in fields})


def render_scripts_md(sop):
    """续约话术集：价值回顾会 + 三类顾虑各 2 条 + 挽留话术。"""
    vr = sop["value_review"]
    L = ["# 续约话术集", "",
         "> %s" % sop["meta"]["note"], "",
         "## 一、价值回顾会（到期前 60 天）", "",
         "| 项 | 内容 |", "|---|---|",
         "| 时长 | %s |" % vr["duration"],
         "| 参会人 | %s |" % "、".join(vr["attendees"]), "",
         "**开场话术**", "", "> %s" % vr["opening"], "",
         "**结构话术（%d 段）**" % len(vr["structure"]), "",
         "| 段 | 名称 | 分钟 | 话术 |", "|---|---|---|---|"]
    for s in vr["structure"]:
        L.append("| %d | %s | %d | %s |" % (s["step"], s["name"], s["minutes"], s["script"]))
    L += ["", "**收尾话术**", "", "> %s" % vr["closing"], ""]

    L += ["## 二、三类顾虑的回应口径（各 2 条）", ""]
    for c in sop["concerns"]:
        L.append("### %s（%d 条）" % (c["type"], len(c["items"])))
        L.append("")
        for it in c["items"]:
            L.append("#### %s · %s" % (it["id"], it["waive"]))
            L.append("")
            L.append("**回应口径**：%s" % it["reply"])
            L.append("")
            L.append("**可出示的依据**：%s" % it["evidence"])
            L.append("")
            L.append("**禁区**：")
            L.append("")
            for b in it["forbidden"]:
                L.append("- ✗ %s" % b)
            L.append("")
    rs = sop["retention_script"]
    L += ["## 三、挽留话术（会员明确不续约时）", "",
          "**场景**：%s" % rs["when"], "",
          "**开场**：%s" % rs["opening"], "", "**主体**", ""]
    L += ["- %s" % b for b in rs["body"]]
    L += ["", "**收尾**：%s" % rs["closing"], "", "**话术禁区**", ""]
    L += ["- ✗ %s" % f for f in rs["forbidden"]]
    L.append("")
    return "\n".join(L)


def render_md(sop):
    L = ["# %s" % sop["meta"]["title"], "", "> %s" % sop["meta"]["note"], "",
         "| 项 | 内容 |", "|---|---|",
         "| 工单编号 | %s |" % sop["meta"]["code"],
         "| 责任人 | %s |" % sop["meta"]["owner"],
         "| 适用范围 | %s |" % sop["meta"]["scope"],
         "| 版本 | %s |" % sop["meta"]["version"], ""]
    L += ["## 一、续约话术（详见 docs/scripts_3321.md）", "",
          "价值回顾会 %d 段结构与开场收尾、三类顾虑各 2 条回应口径、挽留话术 1 条。" % len(sop["value_review"]["structure"]), ""]
    L += ["## 二、挽留措施类型表（只写类型，不写价格）", "",
          "| 编号 | 措施类型 | 适用触发 | 申请对象 | 说明 |", "|---|---|---|---|---|"]
    for m in sop["retention_measures"]:
        L.append("| %s | %s | %s | %s | %s |"
                 % (m["id"], m["kind"], m["trigger"], m["approver"], m["note"]))
    L += ["", "## 三、离场步骤清单（%d 项）" % len(sop["offboarding"]), ""]
    for o in sop["offboarding"]:
        L.append("### 第 %d 步 · %s（%s / %s）" % (o["step"], o["name"], o["owner"], o["when"]))
        L.append("")
        for i, a in enumerate(o["actions"], 1):
            L.append("%d. %s" % (i, a))
        L.append("")
        L.append("- 留痕：%s" % o["record"])
        L.append("")
    return "\n".join(L) + "\n"


CSS = """
*{box-sizing:border-box}
body{margin:0;background:#FAFDFF;color:#1A1C1E;font:14px/1.7 -apple-system,"Segoe UI","Microsoft YaHei",sans-serif}
.wrap{max-width:1140px;margin:0 auto;padding:26px 22px 60px}
h1{font-size:24px;margin:0 0 6px}
h2{font-size:18px;margin:32px 0 12px;padding-bottom:8px;border-bottom:2px solid #E4E7EB}
h3{font-size:15px;margin:20px 0 8px;color:#0253C3}
.note{background:#FFF6EB;border-left:3px solid #F59E0B;padding:10px 13px;border-radius:8px;font-size:12.5px;margin:0 0 18px}
table{border-collapse:collapse;width:100%;font-size:12.5px;margin:10px 0}
th,td{border:1px solid #D0D2D6;padding:8px 10px;text-align:left;vertical-align:top}
th{background:#E4E7EB;font-weight:600;white-space:nowrap}
.card{background:#fff;border:1px solid #E4E7EB;border-radius:10px;padding:16px 18px;margin:12px 0}
blockquote{margin:8px 0;padding:10px 14px;border-left:3px solid #1F6FEB;background:#F5F9FF;border-radius:6px}
.bad{color:#B91C1C}
@media (max-width:820px){.wrap{padding:16px 12px 44px}h1{font-size:20px}table{font-size:11.5px}th,td{padding:6px 7px}}
"""


def render_html(sop):
    m = sop["meta"]
    vr = sop["value_review"]
    P = ["<!DOCTYPE html><html lang=\"zh-CN\"><head><meta charset=\"utf-8\">",
         "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">",
         "<title>%s</title><style>%s</style></head><body><div class=\"wrap\">" % (esc(m["title"]), CSS),
         "<h1>%s</h1>" % esc(m["title"]),
         '<p class="note">%s</p>' % esc(m["note"]),
         "<p>%s｜%s｜%s</p>" % (esc(m["code"]), esc(m["owner"]), esc(m["version"]))]

    P.append("<h2>一、价值回顾会（到期前 60 天）</h2>")
    P.append("<p>时长 %s；参会人：%s</p>" % (esc(vr["duration"]), esc("、".join(vr["attendees"]))))
    P.append("<p><b>开场话术</b></p><blockquote>%s</blockquote>" % esc(vr["opening"]))
    P.append("<table><tr><th>段</th><th>名称</th><th>分钟</th><th>话术</th></tr>")
    for s in vr["structure"]:
        P.append("<tr><td>%d</td><td>%s</td><td>%d</td><td>%s</td></tr>"
                 % (s["step"], esc(s["name"]), s["minutes"], esc(s["script"])))
    P.append("</table>")
    P.append("<p><b>收尾话术</b></p><blockquote>%s</blockquote>" % esc(vr["closing"]))

    P.append("<h2>二、三类顾虑的回应口径（各 2 条）</h2>")
    for c in sop["concerns"]:
        P.append('<div class="card"><h3>%s（%d 条）</h3>' % (esc(c["type"]), len(c["items"])))
        for it in c["items"]:
            P.append("<p><b>%s · %s</b></p>" % (esc(it["id"]), esc(it["waive"])))
            P.append("<p><b>回应口径</b>：%s</p>" % esc(it["reply"]))
            P.append("<p><b>可出示的依据</b>：%s</p>" % esc(it["evidence"]))
            P.append("<p><b>禁区</b></p><ul>")
            for b in it["forbidden"]:
                P.append('<li class="bad">✗ %s</li>' % esc(b))
            P.append("</ul>")
        P.append("</div>")

    rs = sop["retention_script"]
    P.append("<h2>三、挽留话术（会员明确不续约时）</h2>")
    P.append("<p><b>场景</b>：%s</p>" % esc(rs["when"]))
    P.append("<p><b>开场</b>：%s</p>" % esc(rs["opening"]))
    P.append("<p><b>主体</b></p><ul>")
    for b in rs["body"]:
        P.append("<li>%s</li>" % esc(b))
    P.append("</ul><p><b>收尾</b>：%s</p>" % esc(rs["closing"]))
    P.append("<p><b>话术禁区</b></p><ul>")
    for f in rs["forbidden"]:
        P.append('<li class="bad">✗ %s</li>' % esc(f))
    P.append("</ul>")

    P.append("<h2>四、挽留措施类型表（只写类型，不写价格）</h2>")
    P.append("<table><tr><th>编号</th><th>措施类型</th><th>适用触发</th><th>申请对象</th><th>说明</th></tr>")
    for x in sop["retention_measures"]:
        P.append("<tr><td>%s</td><td><b>%s</b></td><td>%s</td><td>%s</td><td>%s</td></tr>"
                 % (esc(x["id"]), esc(x["kind"]), esc(x["trigger"]),
                    esc(x["approver"]), esc(x["note"])))
    P.append("</table>")

    P.append("<h2>五、离场步骤清单（%d 项）</h2>" % len(sop["offboarding"]))
    for o in sop["offboarding"]:
        P.append('<div class="card"><h3>第 %d 步 · %s</h3>' % (o["step"], esc(o["name"])))
        P.append("<p>%s ｜ %s</p><ol>" % (esc(o["owner"]), esc(o["when"])))
        for a in o["actions"]:
            P.append("<li>%s</li>" % esc(a))
        P.append("</ol><p><b>留痕</b>：%s</p></div>" % esc(o["record"]))
    P.append("</div></body></html>")
    return "".join(P)


def render_offboard_md(sop):
    L = ["# 离场步骤清单", "", "> %s" % sop["meta"]["note"], "",
         "共 %d 步，从确认不续约意向到离场后回访。" % len(sop["offboarding"]), ""]
    for o in sop["offboarding"]:
        L.append("## 第 %d 步 · %s" % (o["step"], o["name"]))
        L.append("")
        L.append("- 责任人：%s" % o["owner"])
        L.append("- 时限：%s" % o["when"])
        L.append("- 留痕：%s" % o["record"])
        L.append("")
        for i, a in enumerate(o["actions"], 1):
            L.append("%d. %s" % (i, a))
        L.append("")
    return "\n".join(L)


def main():
    sop = load()
    os.makedirs(DOCS, exist_ok=True)
    with open(os.path.join(DOCS, "scripts_3321.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write(render_scripts_md(sop))
    with open(os.path.join(DOCS, "sop_3321.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write(render_md(sop))
    with open(os.path.join(DOCS, "sop_3321.html"), "w", encoding="utf-8", newline="\n") as f:
        f.write(render_html(sop))
    with open(os.path.join(DOCS, "offboarding_3321.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write(render_offboard_md(sop))
    write_csv(os.path.join(DOCS, "retention_measures.csv"), measure_rows(sop), MEASURE_FIELDS)
    write_csv(os.path.join(DOCS, "offboarding_steps.csv"), offboard_rows(sop), OFFBOARD_FIELDS)
    print("concerns=%d(每类 %s) measures=%d offboard=%d"
          % (len(sop["concerns"]), [len(c["items"]) for c in sop["concerns"]],
             len(sop["retention_measures"]), len(sop["offboarding"])))
    return 0
