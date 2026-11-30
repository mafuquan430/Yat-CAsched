# 竞赛阶段 x86 真机性能数据（2025-07-30）

## 数据来源

- 原始逐线程数据：[`linux-6.8-main/test_visualization/performance_results.csv`](../../../linux-6.8-main/test_visualization/performance_results.csv)
  （8 线程 × 2 策略 × 5 列：切换次数、执行时间、亲和性分数）
- 汇总原文：[`performance_summary.md`](../../../linux-6.8-main/test_visualization/img/performance_summary.md)
- 测试程序：`linux-6.8-main/test_visualization/performance_test.c`（自研，8 线程、每线程 2 MB 工作集）
- 测试条件：8 线程、每线程 10 次迭代、10 轮重复取均值、每 15 轮让步 20 µs

## 汇总（10 轮均值）

| 指标 | CFS | Yat-CAshed | 变化 |
|---|---|---|---|
| 平均 CPU 切换次数 | 16.0 | 2.2 | **−85.9%** |
| 逐线程切换范围 | 5–27 | 0–5 | — |
| 平均执行时间 (s) | 1.161 | 1.151 | −0.9% |
| CPU 亲和性分数 | 0.522 | 0.744 | **+42.4%** |

## 复算

```bash
cd linux-6.8-main/test_visualization
python3 - <<'PY'
import csv, statistics as st
rows = list(csv.DictReader(open("performance_results.csv")))
for pol in ("CFS", "Yat-CAShed"):
    sel = [r for r in rows if r["Scheduler"] == pol]
    sw = [int(r["CPU_Switches"]) for r in sel]
    et = [float(r["Execution_Time"]) for r in sel]
    af = [float(r["CPU_Affinity_Score"]) for r in sel]
    print(pol, "n=%d" % len(sel), "sw=%.1f [%d,%d]" % (st.mean(sw), min(sw), max(sw)),
          "time=%.3f" % st.mean(et), "aff=%.3f" % st.mean(af))
PY
```

输出应与上表一致（切换 16.0 → 2.2，时间 1.161 → 1.151，亲和性 0.522 → 0.744）。

## 这组数说明什么、不说明什么

- **说明**：任务被搬运的次数下降 85.9%，亲和性分数上升 42.4%——缓存局部性被保住了。
- **不说明**：吞吐提升。执行时间只差 0.9%，在该负载上不显著；吞吐收益的证据是树莓派
  那组 `1550.8 → 1413.1 ms（−9.77%）`，见 [`../pi-2025-07-30/`](../pi-2025-07-30/README.md)。
- **两组的拼法**：迁移削减是**机制**，轮次用时下降是**结果**；单独引用任一组都会失真。

## 局限

- 单机（x86）、8 线程、单次会话，未做多种子重复；
- 切换次数取自 `/proc` 调度统计，采样窗口与测试时长绑定；
- 亲和性分数为自定义指标（执行开始与采样时同核的比例），不可与其它论文的指标直接比较。