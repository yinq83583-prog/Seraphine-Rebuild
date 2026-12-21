# R39：R36 外置原版模块接入

本轮把恢复包中尚未纳入仓库的原版模块注册为外置输入，并完善运行时自动发现。

## 外置模块注册

- `app.lol.match_report` → `recovery-input/app_lol_match_report.pyc`
- `app.lol.champions` → `recovery-input/app_lol_champions.pyc`
- `app.lol.champion_info` → `recovery-input/app_lol_champion_info.pyc`
- `app.view.game_info_interface` → `recovery-input/app_view_game_info_interface.pyc`

`module_catalog.original_module_pyc_bytes()` 现在可以读取嵌入式 gzip/base64 字节码或外置原始 .pyc。缺失外置文件时会明确提示从 R36 恢复包提取，而不是静默回退到仿制实现。

`R17Runtime.from_embedded()` 会自动发现 `recovery-input/app_lol_match_report.pyc`；也可以显式传入 `match_report_pyc_path`。

## 当前边界

以上是加载路径和测试，不代表这些原始二进制已经提交到 Git。外置模块尚未放进仓库的 recovery-input，因此需要从 R36 恢复包解压后才能真正启用。原版 UI 模块还依赖 PyQt5、qfluentwidgets、qasync 及 app.common/app.components 其他模块；仅放入单个 UI pyc 并不能独立启动完整界面。

## 下一步

1. 把 R36 恢复包的原始 pyc 按模块清单安装到 recovery-input。
2. 核对模块 SHA-256 与 manifest。
3. 恢复 UI 依赖闭包（app.common、组件、资源、图标、配置）。
4. 恢复原始启动器与游戏客户端连接。
5. 做 Windows 11 x64 实机启动、对局检测、悬浮窗置顶和单文件打包。
