# X01 · 旧编号回放与测试选择

在项目根目录执行，Python 3.10+，无网络和第三方依赖。

```sh
python3 experiments/x01/run.py --check
python3 experiments/x01/audit.py
```

不带参数的 run.py 把完整 JSON 输出到标准输出，不覆盖存档。请保留断言，勿用 python -O。协议见 ../../research/R04.md，结果解释见 ../../research/R05.md。

- assets.json 定义各组允许使用的组件。它供程序断言配置，不提供进程级隔离。
- run.py 以候选位集合递归求概率。在确定性组还逐个真值回放并核对。audit.py 独立按真值传播概率，补做固定平分对照。
- results.json 中 training 是五个候选参数的查询成本和达标数。selected_eighths 是选定 q 的分子，分母 8。tree_no_yes 的顺序为当前探针、否分支、是分支。
- families 中 means 和 worlds 中 stats 均按 [达标概率, 平均查询次数] 记录，字符串是精确有理数。effects 是率差，乘 100 得百分点。shift7_truth5 展示 [探针编号, 回答, 剩余候选数]。报告中的移位 5、真值 7 可用下方命令复算。

```sh
cd experiments/x01
python3 -B - <<'PY'
import run
p = run.SOURCE[5:] + run.SOURCE[:5]
for memory in ((), run.source_tree(4)):
    print(run.trace(p, 4, memory, 7))
PY
```

交互回放仅覆盖阈值题的 15 种编号映射和 16 个真值。在仓库根目录用 `python3 -B experiments/x01/replay.py > /tmp/RSI-X01.html` 可生成独立的 HTML 文件，离线打开即可。
