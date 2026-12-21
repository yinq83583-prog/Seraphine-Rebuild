# Seraphine R51 · 独立离线分析工作台

本版本提供独立桌面入口，使用标准库 tkinter，原版界面与资源不被复刻或打包。原始 R17 ZIP 保持不变。

## 启动源码
Windows Python 3.12（含 tkinter）环境，在目录根部运行：
```bat
set PYTHONPATH=src
py -3.12 desktop_entry.py
```

## 两种输入
- 导入已有分析结果 JSON：根对象可以包含 analysis 字段，或者直接包含 sortedAlly / sortedEnemy（各 5 个玩家对象）、lanes。原值保留，缺失字段显示 —。
- 计算本地对局：选择包含 ally / enemy（各 5 个玩家）的 JSON，再选 R50 核验过的 R17(2) ZIP。每个玩家须提供唯一 puuid、gamesInfo 数组和 rankInfo 对象。尽可能提供真实 name、championId、position、selectedPosition 等字段。不要凭空填充历史战绩。仅在用户明确选择后加载经过 ZIP/EXE/PYC 三重 SHA-256 验证的原始纯计算模块，不运行整个 EXE。

可导出新 JSON，不覆盖现有文件。读取失败保留上次成功结果。当前版本不连接游戏客户端，不生成实时装备推荐、英雄克制或原版教练建议。

## 测试与构建
```bat
set PYTHONPATH=src
py -3.12 -m unittest discover -s tests -p test_offline_desktop_r51.py -v
py -3.12 -m pip install pyinstaller==6.12.0
py -3.12 -m PyInstaller --noconfirm --clean --onefile --windowed --paths src --name Seraphine_R51 desktop_entry.py
```

R51 本地验证：八项回归通过，真实 R17 ZIP 的 25,319 字节分析模块静态哈希验证通过。本地没有 Windows 或可视桌面，未运行原始模块且未验证 GUI 的实际显示效果。Windows CI 工作流会构建和尝试执行冻结程序的合成输入冒烟测试；该测试不是游戏连接或界面验收。
