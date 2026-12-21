# R36：原版 match_report 模块恢复

从用户提供的 R17 EXE 的 PyInstaller CArchive/PYZ 中直接提取到原版 app.lol.match_report。原始 PYZ 目录共 696 个模块；match_report 压缩条目 37,075 字节，解压后的 marshal code object 77,364 字节，Python magic 为 cb0d0d0a。

## 原版接口（从 code object 读取）

- buildMessages(analysis, championRepository, includeWinRate, includeLanes, includeComposition, includeAdvice, includePrediction)
- buildChampSelectMessages(...)
- buildSpeechText(analysis, championRepository, includeComposition)
- buildDetailedMessages(analysis, championRepository, includeWinRate, includeLanes, includeComposition, includeAdvice, includePrediction)
- laneAdvice(position, verdict, ally, enemy, repository)
- teamPlayPlans(ally, enemy, repository, noLanes)
- playerCoaching(player, repo, ally, context, noLanes)
- teamTiming(ally, enemy, repo, noLanes, allyChampions, enemyChampions)

模块还包含英雄定位/阵容构成、玩家强弱项、个人建议、时间曲线和展示格式化函数。

## 可复现提取

tools/extract_r17_modules.py 仅依赖 Python 标准库，可从原始 EXE 提取九个模块：analysis、analysis_service、match_report、prediction、champions、champion_info、analysis_bar、analysis_overlay、game_info_interface。

PowerShell 命令：

    py -3.12 tools\extract_r17_modules.py .\Seraphine\Seraphine.exe --out .\recovered_pyc

## 验证

本轮对九个模块从原 EXE 重新提取，并与恢复包中保存的九份 .pyc 逐字节比较，全部一致。恢复包为 Seraphine_R36_OriginalMatchReport_RecoveryKit.zip。

## 边界

这恢复了原版编译模块，不等于完整可运行 EXE。match_report 尚需在 Python 3.12 环境反汇编/逐项核对，并接入原版 ChampionRepository、analysis 结果、PyQt UI 和原应用依赖。
