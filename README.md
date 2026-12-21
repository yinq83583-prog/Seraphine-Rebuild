# Seraphine Rebuild

独立的 Seraphine R17 恢复与 Windows 构建工作区。

> 本仓库包含恢复工具、兼容层和接口测试。它目前不是原版应用源码，也尚未产出可运行的新 EXE。

## 当前已确认的原版结构

- 原版是 PyInstaller one-folder 程序，Python 3.12。
- 原版 PYZ 包含 696 个模块。
- `app.lol.analysis`：十人分析、马等分档和分路判断。
- `app.lol.match_report`：个人教练建议、分路建议、团战计划、阵容发力期。
- `app.components.analysis_bar`：分析栏与详情弹窗。
- `app.components.analysis_overlay`：游戏内悬浮窗。
- `app.lol.analysis_service`：对局分析服务。

## 已提交的恢复工作

- `src/seraphine/recovered/original_result_adapter.py`：保守的马等/KDA 排序适配层。
- `src/seraphine/recovered/player_presentation.py`：详细面板与紧凑悬浮窗数据模型。
- `src/seraphine/recovered/match_report_bridge.py`：调用原版 match_report 的接口桥。
- `src/seraphine/recovered/unified_match_payload.py`：统一生成详细面板和迷你悬浮窗数据。
- `src/seraphine/recovered/runtime.py`：应用层运行时入口，调用原版 `analyze` / `analyzeTeam` 并输出共享 UI 数据；可选加载 R36 原版 match_report。
- `src/seraphine/recovered/module_loader.py`：支持从 R36 独立 `.pyc` 恢复包加载原版模块。
- `src/seraphine/recovered/strategy_analysis.py`：证据驱动的对线优劣、应对策略、阵容发力期、团战标签与版本数据门禁。
- `src/seraphine/recovered/module_catalog.py`：原版模块目录、字节码校验与按原模块名加载工具；支持从 R36 恢复包外置加载 match_report、champions、champion_info、game_info_interface。
- `docs/R34_ORIGINAL_MODULE_ARCHIVE.md`：R17 原始模块归档说明。
- `docs/R33_RUNTIME_FACADE.md`：运行时入口与接入边界说明。
- `docs/R35_STRATEGY_ANALYSIS.md`：证据驱动的对线、团战和阵容发力期策略层。
- `docs/R36_MATCH_REPORT_RECOVERY.md`：原版 match_report 从 PYZ 精确提取的记录。
- `tools/extract_r17_modules.py`：从原始 EXE 可复现提取九个原版 Python 3.12 模块。
- `tools/install_r36_modules.py`：按 module_manifest 校验大小与 SHA-256，支持恢复包 `recovery-input/` 和 `recovered_pyc/` 两种目录布局安装原版模块。
- `docs/R17_ANALYSIS_RULES.md`：按原始字节码核对的实力分、马等分档、段位及分路规则。
- `recovery-input/`：保存从原始 R17 PyInstaller 包提取的 Python 3.12 原始字节码封装，包括 analysis、analysis_service、analysis_bar、analysis_overlay、prediction。
- `tools/disassemble_recovered.py`：在 Python 3.12 云端恢复字节码并生成反汇编。
- `.github/workflows/r17-analysis-recovery.yml`：云端恢复任务，尝试使用 pycdc 生成可读源码并上传 artifact。

## CI

- Windows x64 Python 3.10/3.11/3.12 的源码编译与单元测试。
- Python 3.12 原版 analysis 字节码恢复与反汇编。
- 原版 `analyzeTeam` 与十人 `analyze` 的真实字节码执行测试。
- 玩家卡片对原版身份、段位、KDA、分数、胜率、熟练度及置信度字段的保真测试。
- R17Runtime 双方五人阵容校验、原版分析调用与详细/悬浮窗统一输出测试。
- 原版 match_report 独立 `.pyc` 加载器测试（Python 3.12）。
- R36 外置模块目录路径、缺失文件提示及原始字节码头校验测试。
- R36 安装器两种目录布局兼容测试，以及模块被篡改时的哈希拒绝测试。
- 对线比较的最小样本门槛、胜率归一化、显式发力期/团战标签和装备数据版本门禁测试。
- 原版分析栏、悬浮窗、分析服务及预测模块字节码完整性校验。
- CI 通过仅表示恢复工具和兼容层测试通过，不表示原程序已被替换或 EXE 已经构建。

## 尚未完成

- 恢复并核对原版 analysis、analysis_service、prediction、analysis_bar、analysis_overlay 的可读源码与依赖关系。
- 恢复 AnalysisBar 和 AnalysisOverlay 的可修改源码。
- 将 R36 恢复包中的 match_report、champions、champion_info、game_info_interface `.pyc` 安装到 `recovery-input/` 并验证哈希（安装脚本已通过真实 R40 ZIP 的本地解压安装验证；GitHub 仓库仍未保存原始二进制）。
- 导入/恢复完整运行时、资源、依赖和启动入口。
- 在兼容的 PyInstaller 环境中重建 Windows x64 EXE。
- 启动验证、游戏连接验证和悬浮窗实测。

## 构建原则

1. 不把新写的兼容代码冒充原始源码。
2. 保留原版规则：KDA 缺失时使用原版综合实力分档，不把缺失值当作 0。
3. 不凭空生成英雄克制、装备推荐或当前版本数据。
4. 每个恢复点保留 Git 历史和可回退提交。
5. 不将账号凭据或个人数据提交到仓库。
