# Seraphine R61 — 外部阵容文件监听

R61 adds opt-in file watching to the strategy panel.

## How it works
1. Open 阵容策略分析.
2. Click 监听阵容文件 and select the JSON file written by a local draft-data source.
3. Seraphine loads and validates the selected file immediately.
4. When the file modification timestamp changes, the strategy panel reloads and re-runs analysis automatically (700 ms polling).
5. Click 停止监听 to stop watching. Closing the application cancels the watcher timer.

## Accepted data
- Existing lane_pairs/team JSON format.
- Existing ally_roster/enemy_roster JSON format.
- The source must write valid UTF-8 JSON. For robust updates, write a temporary file and atomically replace the watched file after the write completes.

## Important limitation
- This is a local file bridge, not direct screen recognition or an official champion-select integration.
- It does not read game memory, inject into the game, or claim to detect champion picks itself.
- A separate trusted local data source must export the current draft to the watched JSON file.
- The analysis continues to mark missing or unsupported data as insufficient rather than inventing counters or builds.

## R60 package
- R60 Windows x64 artifact: `Seraphine_R60_Windows_x64` from the R60 Actions run.

## R61 validation
- Prior R51/R52/R53/R55/R56/R57/R58/R59/R60 regression suites.
- R61 watcher lifecycle/source tests.
- Python compileall, one-file Windows x64 EXE build and frozen GUI smoke test.
