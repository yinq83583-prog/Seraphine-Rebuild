# R41：修复 R40 安装包路径不一致

## 发现的问题

R40 ZIP 的 manifest 将四个模块记录为 `recovered_pyc/<name>.pyc`，但 ZIP 实际将字节码放在 `recovery-input/<name>.pyc`。旧安装器只按 manifest 的路径读取，因此在真实解压安装时抛出 FileNotFoundError。

## 修复

`tools/install_r36_modules.py` 现在依次查找：

1. manifest 中记录的相对路径；
2. ZIP 根目录下的 `recovery-input/<name>.pyc`；
3. ZIP 根目录下的 `recovered_pyc/<name>.pyc`。

安装前仍严格校验文件长度和 SHA-256；任何不匹配都会停止，不会安装损坏模块。

## 实测

对实际 R40 ZIP 解压后运行修复版安装器，四个文件全部安装成功：

- match_report：77,380 bytes
- champions：6,763 bytes
- champion_info：5,771 bytes
- game_info_interface：70,161 bytes

本次是恢复模块安装验证，不是完整应用启动或 EXE 验收。
