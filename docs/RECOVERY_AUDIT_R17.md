# R17 原包检查记录（2026-12-21）

## 收到的文件

- 上传文件：`Seraphine_1.3.13_CurrentPatch_R17(2).zip`
- ZIP 大小：97,985,579 bytes
- ZIP 条目：2,601
- 主程序：`Seraphine/Seraphine.exe`，6,785,318 bytes
- 主程序封装：PyInstaller one-folder distribution
- PYZ 模块数：696
- Python 字节码 magic：`cb0d0d0a`（Python 3.12 系列）

## 结论：这不是原始源码工程

ZIP 中没有 Seraphine 自身的可读 Python 业务源码，也没有 PyInstaller `.spec`、requirements 锁定文件或原始构建脚本。

可见的少量 `.py` 文件位于 PyQt5 的 `uic/widget-plugins`，属于 Qt 辅助脚本，不是 Seraphine 业务源码。

因此，这次上传的是已经冻结打包的应用目录，不是丢失的原始源码工程。它仍然足以用于继续恢复模块结构、资源和接口，但不能直接当作源码工程重新构建。

## 已从原程序确认的分析逻辑元数据

从 `app.lol.analysis` 的编译模块恢复到以下事实：

- `analyze(allySummoners, enemySummoners)`
- `analyzeTeam(summoners)`
- `labelByKda(kda)`
- `labelOfPlayer(player)`
- `evaluateSummoner(summoner)`
- `_sortByPosition(players)`
- `laneScore(lanes)`

原模块文档字符串明确说明：
- 玩家实力分由段位 50%、近期战绩 30%、近期状态 12%、英雄熟练度 8% 构成。
- 综合分再与本局相对排名混合。
- 近期 KDA 大于 3.5 为上等马，小于 2 为下等马，其余为中等马。
- 没有近期战绩时才退回综合实力分档，不能把缺失 KDA 当成 0。
- 分路顺序为 TOP、JUNGLE、MIDDLE、BOTTOM、UTILITY。
- 原 analyze 返回字段包括 ally、enemy、sortedAlly、sortedEnemy、lanes、allySummary、enemySummary、mvp、weakest、players。

## 本仓库新增适配层

`src/seraphine/recovered/original_result_adapter.py` 是一个保守的兼容适配器：
- 按原版三档分组后，在每档内部按 KDA 从高到低排序。
- 缺失 KDA 放在同档末尾。
- 仅处理已确认的玩家列表字段。
- 保留 lane、summary、MVP 等其他原结果字段。
- 这是新写的兼容层，不冒充反编译得到的原始源码。

## 尚未完成

- 尚未把 97.9 MB 原始包上传到 Git 仓库（仓库当前为公开，避免未经检查就公开整个程序包）。
- 尚未把适配层注入原始 EXE。
- 尚未重建新的 Seraphine EXE。
- 尚未完成 Windows 实机启动与游戏内回归测试。

下一步需在 GitHub Actions 中建立 Python 3.12 恢复/构建作业，并将原包作为受控构建输入。CI 通过不等于 EXE 已可用。
