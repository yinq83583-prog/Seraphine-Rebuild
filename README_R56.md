# Seraphine R56 — 阵容策略分析工作台

R56 在 R55 七标签页桌面工作台基础上新增“阵容策略分析”页，调用 recovered/strategy_analysis.py 的证据门控分析器。

## 输入格式
导入本地 JSON 对象，支持 lane_pairs（每项为 [ally_stats, enemy_stats]）、team（每位队员可包含 powerTiming 与 teamfightTags）、patch、item_dataset、enemy_threat_tags。

## 输出边界
- 分路比较只使用明确提供的样本数、胜率、KDA、15 分钟经济差；双方各至少 5 场才给出倾向性判断。
- 样本不足、字段缺失时明确标记，不按英雄名字推断克制关系。
- 阵容发力时间只根据显式 powerTiming 汇总；没有数据则显示“数据不足”。
- 团战风格只根据显式 teamfightTags 汇总。
- 装备建议必须有版本一致、更新时间、来源、items 和 counters 字段的补丁数据集；缺失或版本不匹配时禁用推荐。
- 结果可导出 JSON；所有分析在本地运行。

## 当前限制
策略页目前通过用户导入的本地 JSON 使用，不会自动从当前客户端或静态 Data Dragon 目录推导胜率、克制关系或推荐出装。Riot 静态英雄/装备目录仅用于名称、说明、价格和图标标识。实时战绩、赛后复盘、静态目录与策略分析仍为独立数据域。

## 验证
Windows x64 工作流运行 R51、R52、R53、R55、R56 回归测试，构建单文件 Seraphine_R56.exe，并检查七个标签页可启动。合成/离线测试不等于真实游戏客户端实测。
