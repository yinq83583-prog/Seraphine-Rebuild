# Seraphine R68 — 五项功能一体化

R68 combines the five requested features in the existing Windows desktop application and single-file EXE.

## 1. Five-lane independent history comparison
- Post-match review emits TOP, JUNGLE, MIDDLE, BOTTOM and UTILITY separately.
- Blue/red player history metrics remain separate: KDA, win rate, CS/min and sample counts.
- At least five same-patch/same-queue matches per side are required before lane metrics are marked comparable.
- Missing lanes and insufficient samples are explicit; no zero-fill or fabricated counter claims.

## 2. Recent-form chart
- Player detail draws the latest ten dated games as a KDA trend curve.
- Recent five are compared with the preceding five for KDA, win rate and CS/min.
- Requires ten dated eligible matches; missing values remain gaps.

## 3. Champion proficiency
- Per-player champion samples include games, win rate, average KDA and sample confidence.
- Champions are ranked by observed play frequency; win rate/KDA are descriptive and only sample-based at five games.
- This is historical usage, not an official mastery score or account mastery points.

## 4. Lane strengths, weaknesses and response plans
- Strategy panel keeps each of the five lane matchup verdicts and evidence separate.
- Each lane gets its own actions and avoid list from the validated strategy engine.
- With no trustworthy matchup dataset, the UI explicitly falls back to safe neutral lane advice rather than guessing counters.

## 5. Unified opening and mini overlay
- Opening summary includes all available lane verdicts, per-lane posture, team synergy coverage and power timing.
- The same validated strategy payload is sent to LivePanel; mini overlay shows lane verdicts, first response action per lane and team power timing.
- Live scoreboard facts remain distinct from imported strategy/history data.

## Data and validation
- Match history is local Match-V5 JSON import; exact PUUID join, same major.minor patch, same queue; anchor match excluded.
- No hidden player data, API credentials or unverified matchup stats are invented.
- Added regression coverage for five-lane rows and champion proficiency; all prior R51–R67 suites remain enabled.
- Windows x64 one-file EXE build and frozen GUI smoke test are required before release.
