# Seraphine R62 — 本机 League Client 选人读取

R62 adds an opt-in, read-only adapter for the local League Client API (LCU).

## Use
1. Start Riot Client and League of Legends client.
2. Open Seraphine → 阵容策略分析.
3. Click 连接游戏选人.
4. During ChampSelect, Seraphine polls the local client and displays both teams' selected champion IDs and assigned positions. If the local Data Dragon zh_CN cache exists, champion IDs are displayed as Chinese names.
5. Click 断开游戏选人 to stop polling.

## Local security
- Reads the League Client lockfile from known local Windows install locations.
- Uses its port/password only in memory to make Basic-authenticated HTTPS requests to 127.0.0.1.
- Does not transmit lockfile contents, password, summoner IDs or champion-select data to any remote server.
- Only reads /lol-gameflow/v1/gameflow-phase and /lol-champ-select/v1/session; no bans, picks, rerolls, trades or other game actions are sent.
- The local self-signed certificate is accepted only for this loopback connection.

## Scope and limitations
- Requires Riot Client/League client to be running and its lockfile accessible.
- LCU is a local client interface and may change between game client versions.
- Champion selection shows champion IDs/names and assigned positions. It does not yet fetch player history, matchup win rates, counters or builds. Those remain unavailable until backed by separate trusted data.
- If client is not in ChampSelect, the current gameflow phase is displayed and no draft is fabricated.
- This feature is opt-in and can be disconnected at any time.

## Validation
- R61 watcher tests and prior regression suites.
- R62 lockfile parsing, malformed lockfile rejection, non-ChampSelect behavior, roster mapping and read-endpoint allowlist tests.
- Python compileall, Windows x64 one-file EXE build, seven-tab GUI smoke test.
