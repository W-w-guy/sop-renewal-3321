# 续约预警 SOP · 续约沟通话术与挽留方案（S1-SOP-014）

会员到期前 60 天起的续约沟通：价值回顾会、三类顾虑回应口径、挽留话术与措施类型、离场步骤清单。
全部为虚构示例，**文中不出现任何具体价格**。

## 一眼看懂

| 项 | 数值 |
|---|---|
| 价值回顾会 | 1 场（开场 + 5 段结构 + 收尾） |
| 顾虑类型 | 3 类（价格 / 空间 / 服务），各 2 条回应口径，共 6 条 |
| 挽留措施类型 | 7 项（只写类型，不写价格） |
| 离场步骤 | 6 步（含交还门禁 / 资料导出 / 保持联系） |
| 依赖 | 无（Markdown + CSV + HTML，零依赖） |

## 目录

```
data/sop.json                     内容唯一真源
pkg/render.py                     渲染 Markdown / HTML / CSV
tools/gen.py                      生成全部产物
tools/verify.py                   验收断言
tools/mutate.py                   变异测试
tools/inject.py                   注入测试
docs/scripts_3321.md              续约话术集（交付物 1）
docs/retention_measures.csv       挽留措施类型表（交付物 2）
docs/offboarding_3321.md          离场步骤清单（交付物 3）
docs/offboarding_steps.csv        离场步骤 CSV
docs/sop_3321.md / .html          三份合一的 SOP 正文
```

## 运行

```bash
python tools/gen.py
python tools/verify.py
python -m pytest -v -p no:cacheprovider -o addopts=
python tools/mutate.py
python tools/inject.py
```

## 三条验收点怎么满足的

**1. 三类顾虑各 2 条回应口径**
`data/sop.json` 的 `concerns` 下 价格 / 空间 / 服务 各 2 条，共 6 条，
每条含「顾虑原话 / 回应口径 / 可出示的依据 / 禁区」。断言逐条核对 6 条 id 互不重复，
且逐条在话术集 MD 与 HTML 里都渲染出来了。

**2. 挽留措施只写类型，文中没有具体价格**
`retention_measures` 7 项全是类型名（升级权益、调整空间、灵活租期、增补服务、
专属对接人、联合活动、延长试用期），没有任何金额字段。
另外用 8 条正则逐份扫六份产物（¥数字 / 数字元 / 数字每月 / 单价:数字 等），命中 0 次；
并反向断言措施表的列名里不含任何「价 / 金额 / 费」字样——防止把价格换个列名藏起来。

**3. 离场步骤不少于 5 项**
实际 6 步：确认不续约意向 → 交还门禁 → 资料导出 → 结算与对账 → 保持联系 → 反馈与改进。
每步都写全 责任人 / 时限 / 动作 / 留痕；工单点名的三项（交还门禁、资料导出、保持联系）
逐词核对存在；步骤编号连续，CSV 与 JSON 逐行一致。

## 数据与保密

本 SOP 为虚构示例：角色、时限、措施类型全部虚构，不对应任何真实企业制度。
文中不出现任何具体价格或金额。话术中的公司名与联系人一律用 X 占位。
不含真实个人信息或企业信息；交付物中不出现客户名称。
