# Seraphine R53 — 离线赛后历史复盘

R53 在 R52 实时计分板旁新增“赛后复盘”页。导入本局 Match-V5 JSON 和历史 Match-V5 JSON（单场、数组或 matches 数组），所有处理均在本机离线完成，不需要 API Key，也不访问 Riot 服务器。

## 复盘规则
- 以本局 gameVersion 的 major.minor 作为版本条件，历史数据必须相同。
- queueId 必须与本局完全一致。
- 玩家身份只通过完全相同的 PUUID 匹配，不以 Riot ID、召唤师名或模糊昵称代替。
- 自动排除本局 matchId，避免把当前场重复计入历史样本。
- 输出本局 KDA、历史平均 KDA、历史胜率、历史补刀/分钟、样本数量。
- 样本缺失或字段无效显示“—”，不将缺失值伪造成 0，不生成无证据的克制结论。
- 历史数据最多 500 场；每场最多 10 名玩家；重复 matchId、重复 PUUID、缺失版本/队列/时长均拒绝导入。

## 使用
1. 启动 Seraphine_R53.exe。
2. 打开“赛后复盘”页，分别导入本局比赛 JSON 与历史比赛 JSON。
3. 点击“开始复盘”。结果按阵营分组、按本局 KDA 从高到低显示。
4. 实时战绩页仍只显示当前客户端计分板；历史数据不会混入实时刷新。

Riot Match-V5 官方接口定义与字段说明：https://developer.riotgames.com/apis#match-v5
Riot 官方文档说明通过 PUUID 获取 Match-V5 对局记录，并推荐以 Riot ID/PUUID 代替旧 Summoner Name：https://developer.riotgames.com/docs/lol

## 验证
R53 工作流执行 R51 离线、R52 实时连接、R53 历史复盘三组测试，并构建 Windows x64 单文件程序。GUI smoke test 检查 5 个标签页可以创建。合成测试不代表已连接真实游戏客户端或验证真实账号历史数据。
