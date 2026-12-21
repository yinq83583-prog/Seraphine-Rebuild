# R30：原版编译模块直接恢复加载

## 关键变化

pycdc 对 Python 3.12 的源码反编译输出不完整，但 GitHub Actions 已成功使用 Python 3.12 原生 `marshal` 与 `dis` 读取原始 code object，并生成完整反汇编。

因此，恢复原分析功能不必等待完整反编译。Python 3.12 可以直接执行原始 code object：

1. 校验 pyc 的 Python magic。
2. 从 pyc 头部之后读取 marshal code object。
3. 创建原模块命名空间并执行 code object。
4. 在保留原始 `analyze` / `analyzeTeam` 的基础上安装 KDA 排序包装。

## 新增文件

- `src/seraphine/recovered/module_loader.py`
- `tests/test_module_loader.py`

## 兼容性

R17 pyc magic 为 `cb0d0d0a`，只允许 Python 3.12 运行。其他 Python 版本会明确报错，不会尝试执行不兼容字节码。

## 边界

这一步恢复的是原版纯计算分析模块，不等于完整恢复 PyQt 界面或整个 PyInstaller 程序。后续仍需恢复 match_report、analysis_bar、analysis_overlay、资源、连接器和原始依赖，再建立完整启动入口并构建 EXE。
