# X02 · 记忆有效性、重新绑定和可逆暂停

从仓库根目录执行，Python 3.10+，只使用标准库。

```sh
python3 -B experiments/x02/run.py --check
python3 -B experiments/x02/audit.py
```

run.py 无参输出完整 JSON 到标准输出。--check 在内存复算后与 results.json 逐字比较。audit.py 独立使用候选集合遍历回答树，核对全部主要轨迹、静态指标、练习选择、分段成本及查找费变化。不要使用关闭断言的模式。

- static 对应原样、14 种移位、缺失、涨价与偏斜。n 是不同真值数，weight 是总权重，wins 是成功权重，cost 是加权总成本，fail 是失败真值列表。
- traces 按环境、策略、真值索引，steps 顺序为编号、阈值、回答、决策路径、收费、剩余最小值与最大值。old 表示沿用旧树，live 是现场计算，missing 与 price 是查找后退回现场计算的原因。
- primary 是主三段实验。streams 包含 normal（中段回原编号）和 fixed（不换编号只换价格）两种三段条件。每段 practice 是 8 值练习结果，score 是 16 值小测重复四遍，totals 汇总运行及练习开销。
- stress 是查找费为 2 或 3 的复核。指标和判据见 research/R07.md，报告见 research/R08.md。没用外部模型或任何个人记忆。

在仓库根目录执行 `python3 -B experiments/x02/replay.py > /tmp/RSI-X02.html` 可生成独立离线回放。切换查找费用会读取不同的冻结记录，练习费开关只影响图表统计口径。
