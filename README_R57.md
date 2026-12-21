# Seraphine R57 — 五路阵容自动配对

R57 扩展 R56 阵容策略页，支持直接导入双方五人 roster，并按显式分路自动配对。

## 输入
在阵容策略分析页导入 JSON：

```json
{
  "ally_roster": [{"name":"玩家/英雄","position":"TOP","games":10,"winRate":0.52,"kda":3.1,"goldDiffAt15":120}],
  "enemy_roster": [{"name":"对手/英雄","position":"TOP","games":10,"winRate":0.48,"kda":2.8,"goldDiffAt15":-80}],
  "patch": "与装备数据集一致的补丁"
}
```

每队可包含 TOP、JUNGLE、MIDDLE、BOTTOM、UTILITY 五条分路。支持上单/上路、打野、中单/中路、下路/ADC、辅助等明确别名。

## 安全与分析边界
- 不会仅凭英雄名称猜测玩家位置；未知位置会列出。
- 重复分路、缺失分路会明确标记，不会虚构缺席玩家。
- 只对双方明确匹配的分路输出比较；样本少于 5 场不会判定谁占优。
- 阵容发力期和团战风格仍需显式 powerTiming/teamfightTags 数据。
- 装备推荐继续受补丁版本和数据来源验证约束。
- 当前通过用户导入 roster 工作；尚未声称自动读取游戏内选人界面。

## 构建
Windows x64 CI 执行 R51/R52/R53/R55/R56/R57 回归测试，构建单文件 Seraphine_R57.exe，并执行七标签页 GUI smoke test。
