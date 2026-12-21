# R40：R36 原版模块自动安装器

新增 `tools/install_r36_modules.py`。安装器从 R36 恢复包读取 module_manifest.json，仅复制四个未嵌入仓库的模块，并逐个验证文件大小与 SHA-256：

- app.lol.match_report
- app.lol.champions
- app.lol.champion_info
- app.view.game_info_interface

命令：

    py -3.12 tools\install_r36_modules.py .\Seraphine_R36_OriginalMatchReport_RecoveryKit

默认写入仓库 `recovery-input/`。任何模块缺失、大小不符或哈希不符都会立即失败，不会把不完整模块当成已安装。

当前仓库没有携带原版二进制包，因此脚本尚未在 GitHub CI 中执行真实 R36 安装；它是可复现安装步骤，不代表原始模块已经进入仓库。
