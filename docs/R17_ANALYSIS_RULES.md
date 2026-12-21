# R17 原版分析规则核对表

> 本文依据原始 Python 3.12 字节码的 code object、常量表与反汇编记录整理。它记录已能直接核对的规则，不把推断冒充原始源码。实际运行仍以原始 `app.lol.analysis` 字节码为准。

## 玩家实力分

原版 `evaluateSummoner` 先计算四个子分，再按以下权重合成：

| 子分 | 权重 | 含义 |
|---|---:|---|
| 段位 | 50% | 段位映射 ELO 后的分数 |
| 近期战绩 | 30% | 胜率 62% + KDA 38%，小样本向 50 收缩 |
| 近期状态 | 12% | 最近 3 场与更早战绩的胜率差 |
| 英雄熟练度 | 8% | 当前英雄在近期对局中的表现 |

`analyze` 再将绝对实力分与本局十人相对百分位混合：

- 绝对实力分：45%
- 相对百分位：55%
- 结果写入 `rankScoreFinal`，并保留原始子分。

## 上等马 / 中等马 / 下等马

- KDA 大于 3.5：上等马。
- KDA 小于 2.0：下等马。
- 其余有 KDA 的玩家：中等马。
- 无近期战绩时，才回退到综合实力分档，避免将缺失战绩当成 0 KDA。

注意：这是原版分档逻辑。界面列表的 KDA 降序排列是展示层排序，不应改写原版综合实力评分。

## 段位与分路

- 段位顺序：IRON、BRONZE、SILVER、GOLD、PLATINUM、EMERALD、DIAMOND、MASTER、GRANDMASTER、CHALLENGER。
- 分路顺序：TOP、JUNGLE、MIDDLE、BOTTOM、UTILITY。
- 对位差值阈值：6 分。
- 双方分路信息不完整时，原版会将分路差值回退为 0，并标记均势。
- 对局结果包含 ally、enemy、sortedAlly、sortedEnemy、lanes、allySummary、enemySummary、mvp、weakest、players。

## 恢复边界

1. 当前仓库直接加载原版 analysis 字节码，不以不完整反编译文本代替它。
2. KDA 降序与段位排序属于展示层；不改变原版 `score`、`rankScoreFinal`、胜率或对位计算。
3. 原版 `match_report`、界面、悬浮窗、游戏连接与完整运行时尚需独立恢复和验证。
4. CI 通过只说明当前代码和测试通过，不等于完整 EXE 已生成或完成游戏内实测。
