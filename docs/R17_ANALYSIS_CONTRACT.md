# R17 对局分析模块接口与规则

依据 R17 的 PYZ 编译模块元数据恢复。此文档记录从原始 code object 直接读取到的模块说明、常量、函数名、签名和返回字段；没有把新写的适配代码伪称为原始源码。

## 原版分析规则（模块文档及常量）

- 实力分：段位 50%、近期战绩 30%、近期状态 12%、英雄熟练度 8%。
- 综合分：绝对实力 45%、本局相对排名 55%。
- 上等马：近期 KDA > 3.5。
- 下等马：近期 KDA < 2.0。
- 其余为中等马；KDA 缺失时回退综合实力分档，不能当作 0。
- 对线优势阈值常量：6.0。
- 分路顺序：TOP、JUNGLE、MIDDLE、BOTTOM、UTILITY。

## 原版函数

- `evaluateSummoner(summoner)`
- `labelByKda(kda)`
- `labelOfPlayer(player)`
- `_sortByPosition(players)`
- `_laneVerdict(diff)`
- `analyze(allySummoners, enemySummoners)`
- `laneScore(lanes)`
- `analyzeTeam(summoners)`

## analyze 返回字段

`ally`, `enemy`, `sortedAlly`, `sortedEnemy`, `lanes`, `allySummary`, `enemySummary`, `mvp`, `weakest`, `players`。

## 界面相关模块

- `app.components.analysis_bar`：HorseBadge、ProbabilityBar、AnalysisBar、AnalysisDetailDialog。
- `app.components.analysis_overlay`：AnalysisOverlay。
- `app.view.game_info_interface`：GameInfoInterface、SummonersView、TeamSummoners、SummonerInfoView、SummonersGamesView、Games、GameTab。

## 本仓库新增内容

- `original_result_adapter.py`：保守地对原版输出的玩家列表按马等和 KDA 排序。
- `player_presentation.py`：构造详细分析视图与紧凑悬浮窗数据；只展示原结果中确实存在的内容，不虚构英雄克制、装备或时间点。

## 集成状态

这些适配模块已通过 Windows CI 单元测试，但尚未注入原始 PyInstaller 程序，也没有生成或实机验证新的 EXE。
