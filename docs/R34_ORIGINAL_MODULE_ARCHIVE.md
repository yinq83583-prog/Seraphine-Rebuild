# R34：原版模块字节码归档

从原始 R17 PyInstaller 包提取的模块字节码现已进入受控恢复目录（gzip + base64 文本封装），保留原始 Python 3.12 `.pyc` 内容，不将其反编译成不完整源码。

## 新增原版模块

- `app.components.analysis_bar`
- `app.components.analysis_overlay`
- `app.lol.analysis_service`
- `app.lol.prediction`

原版 `app.lol.analysis` 已由既有恢复流程保存。其他模块的封装文件在 `recovery-input/`。

## 工具

`module_catalog.py` 提供：
- `available_original_modules()`
- `original_module_pyc_bytes(module_name)`
- `inspect_original_module(module_name)`：仅校验并检查 code object，不导入 PyQt 或游戏连接依赖。
- `load_original_module(module_name)`：仅在匹配的原始 Python 3.12 + 原依赖环境下执行模块。

## 验证边界

字节码完整性测试不代表 PyQt UI 已经成功运行。后续需要补齐原始资源、依赖、模块包路径和启动顺序，再在 Windows x64 上集成。
