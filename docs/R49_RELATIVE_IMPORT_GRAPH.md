# R49：相对导入依赖图增强

R48 让测试矩阵恢复通过。R49 继续增强静态依赖审计器：现在保留 IMPORT_NAME 对应的 fromlist 名称，而不只是数量，并根据当前模块的包路径和相对导入 level 解析目标模块。

示例：
- `app.lol.analysis` 中 `from . import sibling` → `app.lol` 与 `app.lol.sibling`
- `app.lol.analysis` 中 `from ..common.rules import Rule` → `app.common.rules` 与 `app.common.rules.Rule`

报告会把解析后的目标逐个分类为 PYZ 内部、外部运行时、未在 PYZ 中发现或无法解析的相对导入。

静态依赖仍无法覆盖动态 import、反射、Qt 插件、数据文件和运行时资源；完整审计仍需原版 EXE 输入与实际启动追踪。
