# R43：Windows 打包准备度与阻塞项

## 已确认

- R17 核心分析相关五个模块已作为 Python 3.12 原始字节码封装保存在仓库。
- R36 另四个模块仍需外置恢复包输入；仓库未包含其原始 pyc。
- Runtime Smoke Test 在 R42 提交上成功。
- R41 Windows CI 的唯一确定性失败是未知模块异常消息与旧测试契约不一致；R42 已恢复兼容消息。
- Windows CI 的 concurrency 原先启用 `cancel-in-progress: true`。连续小提交会取消同一分支先前的 Python 3.10/3.11/3.12 matrix job，导致检查记录大量显示 cancelled。R43 将其关闭，让矩阵完整排队执行。

## 不能安全生成最终 EXE 的原因

当前仓库仍没有：
- 可执行的桌面应用启动入口；
- 原版 696 个模块的完整依赖闭包；
- 原版 Qt UI 源码及其资源文件；
- 游戏客户端连接与 IPC/本地 API 接口的可运行实现；
- 完整、可验证的原版数据资源与图标；
- 可启动应用的端到端 smoke test。

因此只把 PyInstaller 加入依赖并打出一个 EXE 会得到空壳或无法启动程序，不应作为交付。

## R44 优先工作

1. 将原版模块恢复清单扩展为依赖图，逐个标注 embedded / external / missing。
2. 为原版 PYZ 解析器增加 TOC 清单导出，生成模块、类型、文件名和依赖导入报告。
3. 获取完整 R36 原始恢复包后，将外置 pyc 与资源按 manifest 安装。
4. 恢复 Qt UI 和游戏客户端连接后，再添加 PyInstaller one-file 构建与启动验收。
