# X03 · 无通知的记忆失效和恢复

在项目根目录运行，需 Python 3.10+，仅用标准库。保留断言。模拟、校验和解释均不联网。

```sh
python3 -B experiments/x03/run.py --check
python3 -B experiments/x03/audit.py
python3 -B experiments/x03/attribution.py
python3 -B experiments/x03/replay.py > /tmp/RSI-X03.html
```

- policy.py 只接收当前时刻、到达的业务结果及付费复核判断。run.py 负责配对环境和事后计分，无参数打印 JSON。冻结版本 b3ee29d。research/R09.md 是事前方案，research/R10.md 是报告。
- results.json 按情景和延迟索引。summary 是累计值，示例每组只有第 1 条。examples.traces 依次是备用、检查、阳性、失败的逐题位串。1 表示发生。每百题值除以 614.4，延迟除以 events，条件延迟用 conditional / paused。未发生变化的情景不计算延迟。
- backup 为切到备用的题量，checks 是复核，fails 为失败，fp 为误报，stop 为误停，idle 为正常期用备用，exposed 为失效期用旧方法。events 是失效段数，missed 为无阳性段，detect 和 recover 为封顶的等待长度之和。uncaught 为整段未恢复数。pair 是 H2 减 F2 的每序列总成本差及次序统计量。
- audit.py 复用环境抽样，另写触发逻辑与逐步计分，核对 30,720 条路径和未来数据不可见性。attribution.py 是事后拆解，将只在其中一组发生的失败分到该组本次首次阳性之前或之后，以 H2 失败记正、F2 失败记负。未修改策略。
- 用例均为合成数据。运行时没有长期开启的进程。浏览器仅展示冻结结果，成本改价不重新训练或调整策略。
