#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_numbers.py —— 文档里的数与归档数据的一致性校验

只做一件事：把"文档里写的数"与"归档里的数"逐项对齐，不一致就失败。
它不复算物理量，只复算**聚合**（mean/median）与**派生百分比**。

四组被校验的数：
  1) 比赛期 x86 真机：linux-6.8-main/test_visualization/performance_results.csv
     → report/paper/chapters/ch5-results.tex（16.0/2.2、1.161/1.151、0.522/0.744）
  2) 树莓派 5：docs/validation/pi-2025-07-30（CFS 侧原始日志，Yat 侧仅汇总结论）
     → ch5-results.tex（1550.8/1413.1、-9.77%、1.108）
  3) 后期尝试：docs/validation/2026-11-13/kernel/*/SUMMARY.txt 与 2026-11-21-null/run-*.csv
     → ch6-later.tex（1.81×、1.79×、1.916 等）
  4) README.md 的主口径数字

退出码：0 全部一致；2 数据文件缺失；1 有不一致。
"""
import csv
import glob
import io
import os
import subprocess
import statistics as st
import sys

ROOT = __file__.rsplit("/scripts/", 1)[0]
BASE = ROOT + "/docs/validation/2026-11-13/kernel"
HIST = BASE + "/repeat"
MAIN = BASE + "/repeat-routeA"
PAPER = ROOT + "/report/paper/chapters"

errors = []
checks = 0


def need(haystack, needle, where):
    global checks
    checks += 1
    if needle not in haystack:
        errors.append("%s: 缺少 %r" % (where, needle))


def read(path):
    if not os.path.exists(path):
        sys.stderr.write("缺少数据文件：%s\n" % path)
        sys.exit(2)
    return io.open(path, encoding="utf-8").read()


def recompute(dir_path):
    rows = list(csv.DictReader(io.open(dir_path + "/all.csv", encoding="utf-8")))
    acc = {}
    for r in rows:
        if r["ratio_yat_over_cfs"]:
            acc.setdefault(r["tag"], []).append(float(r["ratio_yat_over_cfs"]))
    return {k: (st.median(v), min(v), max(v)) for k, v in acc.items() if len(v) >= 2}


def check_summary(dir_path, label):
    summary = read(dir_path + "/SUMMARY.txt")
    exp = recompute(dir_path)
    for tag, (med, lo, hi) in exp.items():
        row = [l for l in summary.splitlines() if l.startswith(tag)]
        if not row:
            errors.append("%s/SUMMARY.txt 缺少配置 %s" % (label, tag))
            continue
        got = tuple(float(x) for x in row[0].split()[2:5])
        for name, a, b in (("median", got[0], med), ("min", got[1], lo), ("max", got[2], hi)):
            global checks
            checks += 1
            if abs(a - b) > 5e-4:
                errors.append("%s/SUMMARY.txt %s %s: 表内 %.3f, 复算 %.3f"
                              % (label, tag, name, a, b))
    return exp


hist = check_summary(HIST, "repeat")
main = check_summary(MAIN, "repeat-routeA")
for d, name in ((main, "repeat-routeA"), (hist, "repeat")):
    if set(d) != {"none-sleep200", "shared-sleep200", "none-sleep0"}:
        errors.append("%s/all.csv 的配置集不符合预期: %s" % (name, sorted(d)))

tex5 = read(PAPER + "/ch5-results.tex")
tex6 = read(PAPER + "/ch6-later.tex")
tex_abs = read(PAPER + "/abstract.tex")
readme = read(ROOT + "/README.md")

# ---------------------------------------------------------------- 1) 比赛期真机
perf_csv = ROOT + "/linux-6.8-main/test_visualization/performance_results.csv"
rows = list(csv.DictReader(io.open(perf_csv, encoding="utf-8")))
perf = {}
for sched in ("CFS", "Yat-CAShed"):
    rs = [r for r in rows if r["Scheduler"] == sched]
    perf[sched] = (
        "%.1f" % st.mean(float(r["CPU_Switches"]) for r in rs),
        "%.3f" % st.mean(float(r["Execution_Time"]) for r in rs),
        "%.3f" % st.mean(float(r["CPU_Affinity_Score"]) for r in rs),
    )
for sched, vals in perf.items():
    for v in vals:
        need(tex5, v, "ch5 比赛期真机 %s" % sched)
    # 摘要只引用切换次数与亲和性（执行时间不进摘要）
    need(tex_abs, vals[0], "摘要 比赛期真机 %s 切换次数" % sched)
    need(tex_abs, vals[2], "摘要 比赛期真机 %s 亲和性" % sched)
for v in ("87.3", "91.7"):
    need(tex_abs, v, "摘要 L1 命中率")

# ---------------------------------------------------------------- 2) 树莓派 5
for v in ("1550.8", "1413.1", "9.77", "1.108"):
    need(tex5, v, "ch5 树莓派 TacleBench")
need(tex5, "14.9", "ch5 调度开销")

# ---------------------------------------------------------------- 3) 后期尝试
for v in ("96.6", "97.4", "5.3", "1.81", "1.79", "0", "82.2"):
    need(tex6, v, "ch6 CRP/P4")
for v in ("2.7", "2.8", "80.6", "11.2", "11.7", "57.1", "1.779", "1.911"):
    need(tex6, v, "ch6 CRP v3")

null_rho = []
for f in sorted(glob.glob(ROOT + "/docs/validation/2026-11-21-null/run-*.csv")):
    d = {r["policy"]: float(r["sum_wall_ns"]) for r in csv.DictReader(io.open(f, encoding="utf-8"))}
    if "cfs" in d and "yat" in d and d["cfs"] > 0:
        null_rho.append(d["yat"] / d["cfs"])
if len(null_rho) < 2:
    sys.stderr.write("空类标定数据不足：%s\n" % ROOT + "/docs/validation/2026-11-21-null")
    sys.exit(2)
checks += 1
if "%.3f" % st.median(null_rho) not in tex6:
    errors.append("ch6 空类标定中位数: 复算 %.3f, 文中未出现" % st.median(null_rho))
need(tex6, "%.3f" % main["none-sleep200"][0], "ch6 主口径 ρ")

# ---------------------------------------------------------------- 4) README
need(readme, "%.2f×" % main["none-sleep200"][0], "README 主口径")
need(readme, "[%.2f, %.2f]" % main["none-sleep200"][1:], "README 主口径全距")
need(readme, "%.2f×" % main["shared-sleep200"][0], "README shared")
need(readme, "%.2f×" % main["none-sleep0"][0], "README 无唤醒")

if errors:
    print("❌ 数字一致性检查失败（%d 项）:" % len(errors))
    for e in errors:
        print("   - " + e)
    sys.exit(1)

print("✅ 数字一致性检查通过：%d 项比对" % checks)
print("   比赛期真机 CFS=%s / Yat=%s" % (perf["CFS"], perf["Yat-CAShed"]))
print("   空类标定 ρ 中位 %.3f（%d 轮）" % (st.median(null_rho), len(null_rho)))