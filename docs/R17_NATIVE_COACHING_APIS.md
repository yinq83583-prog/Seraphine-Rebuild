# R17 原生教练与阵容分析接口恢复记录

本轮从原始 EXE 的 `app.lol.match_report` 编译模块中确认以下函数及签名：

- `laneAdvice(position, verdict, ally, enemy, repository)`
- `teamPlayPlans(ally, enemy, repository, noLanes)`
- `playerCoaching(player, repo, ally, context, noLanes)`
- `teamTiming(ally, enemy, repo, noLanes, allyChampions, enemyChampions)`
- `buildDetailedMessages(analysis, championRepository, includeWinRate, includeLanes, includeComposition, includeAdvice, includePrediction)`

原版 `AnalysisOverlay.showLines(lines, duration, hint)` 会调用 `playerCoaching`、`teamPlayPlans`、`_laneContext` 和 `teamTiming`，说明原版悬浮窗已有个人建议、团战策略、对线环境和发力期的组合能力。

## 本轮新增

`src/seraphine/recovered/match_report_bridge.py` 提供兼容桥：
- 优先调用原版 `buildDetailedMessages` 生成详细开局信息。
- 按原版 `laneAdvice` 为已知分路生成建议。
- 调用原版 `teamPlayPlans` 与 `teamTiming`，复用英雄定位与时间曲线。
- 调用原版 `playerCoaching` 为双方玩家生成个人建议。
- 当原模块不可用或输入缺失时安全降级，不伪造建议。

## 重要限制

该桥接层目前是恢复工程中的兼容代码，测试使用模拟原版模块验证调用契约；尚未注入冻结 EXE，也未生成新的可运行程序。完整集成仍需恢复原模块并重建 PyInstaller 包。
