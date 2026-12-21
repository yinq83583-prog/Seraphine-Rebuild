# R44：原版 696 模块依赖审计工具

新增 `tools/audit_r17_dependencies.py`，直接读取原版 PyInstaller EXE 内的 PYZ TOC，遍历每个 Python code object（包括嵌套函数），提取 IMPORT_NAME 并生成模块依赖边。

输出 `build-audit/r17_module_dependency_audit.json`，记录：
- PYZ 模块总数、可解析 code object 数量；
- 每个模块类型、字节码载荷大小和导入项；
- 依赖边分类：PYZ 内部、常见外部 Qt runtime、未在 PYZ 内发现。

运行：

    py -3.12 tools\audit_r17_dependencies.py .\Seraphine.exe --out build-audit

注意：静态 IMPORT_NAME 扫描不能发现所有动态 import、插件加载、资源路径和 Qt Designer 运行时依赖；报告是依赖闭包的起点，不等于完整运行时清单。必须用原始 EXE 执行后结合运行时日志核验。
