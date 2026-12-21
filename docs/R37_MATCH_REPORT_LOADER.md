# R37：match_report 加载器接入

R36 恢复包内的原版 `app_lol_match_report.pyc` 已确认存在，但目前没有将该二进制字节码写入 Git 仓库的 recovery-input。为避免虚报“已集成”，本轮先完成可复用的加载接口。

## 新接口

- `load_original_module_from_pyc(module_name, pyc_path)`
- `load_original_match_report(pyc_path)`
- `R17Runtime.from_embedded(..., match_report_pyc_path=...)`

使用方式（Python 3.12、并且原应用依赖已安装）：

```python
from seraphine.recovered.runtime import R17Runtime

runtime = R17Runtime.from_embedded(
    match_report_pyc_path="recovered_pyc/app_lol_match_report.pyc",
    champion_repository=champion_repository,
)
```

## 必要前提

1. 从 R36 恢复包解压 `recovered_pyc/app_lol_match_report.pyc`。
2. 原版 `app.lol` 包路径及 ChampionRepository 等依赖必须在 Python import path 中。
3. 原版 PyQt 与游戏数据依赖需要匹配。
4. 当前 GitHub 仓库还未包含该 77 KB pyc 文件，因此默认运行时仍使用空 report namespace；传入文件路径后才加载原版模块。

本轮 CI 测试使用临时构造的 Python 3.12 code object 验证加载器行为，不将它冒充为原版 match_report 实测。
