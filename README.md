# CricLive Studio — v0.1

An original, local, dependency-free cricket visualization studio inspired by the feature category of OnAirHero. It is **not** an official OnAirHero clone and does not use its assets or code. All stadium geometry, player figures and trajectories are procedural. No match video is used.

## Quick start (Windows)
1. Extract the ZIP to E:\\ (the ZIP contains `CricLive_Studio`). Use a new directory if one already exists.
2. Install Python 3.10+ if needed. No pip packages, Node.js, Blender, npm or paid assets are needed.
3. Open PowerShell, run `cd E:\CricLive_Studio`, then `powershell -ExecutionPolicy Bypass -File .\start.ps1`.
4. Open http://127.0.0.1:8766/admin in Chrome or Edge. Click **Auto demo**, or trigger FOUR/SIX/WICKET manually. Configure teams, lineups, theme, camera and channel name in the dashboard. To test a full two-innings match quickly, reset to one over and start the demo. Click **Start second innings** when the first ends; restart auto demo if desired.
5. Open http://127.0.0.1:8766/broadcast separately for the clean program output. Keep PowerShell running. Ctrl+C stops the server.

## OBS
Install OBS Studio from https://obsproject.com/download (or `winget install --id OBSProject.OBSStudio -e`). Under Sources > + > Browser, turn off Local file and use http://127.0.0.1:8766/broadcast, width 1280, height 720. Use 30 FPS initially. `/strip` offers only the score bar on transparent background. Disable source shutdown when not visible if you want continuous event playback. The dashboard preview is speech-muted. If browser speech fails in OBS, use Chrome window capture and an appropriate audio capture source instead; voice availability and routing are platform-dependent. Test a private/unlisted broadcast before publishing. OBS must be configured with your YouTube account/stream key separately. Never share your stream key.

## Data modes
- Manual: enter one outcome at a time. Wicket subtypes: bowled, caught, LBW and run out. Animation is representative, not tracked footage.
- Auto demo: random simulated balls. Default 9 seconds between deliveries; animations last 5 seconds. First and second innings, chase target and result work. Demo data is fictional and labeled.
- External: this project accepts normalized ball events from a provider you are authorized to use. No API subscription, credentials, Cricbuzz/CREX scraping or provider-specific connector is bundled. Configure the actual lineup and overs before the match. The app rotates demo bowlers from the end of the opposing lineup and does not infer actual bowling changes. To track a real match accurately, a provider-specific mapping and richer scoring logic are required.

Example in PowerShell with External feed selected:

```powershell
py -3 .\examples\send_event.py match1-innings1-ball1 4
py -3 .\examples\send_event.py match1-innings1-ball2 6
py -3 .\examples\send_event.py match1-innings1-ball3 W --dismissal bowled
```

Same ID is ignored to prevent duplicates. Use chronological unique delivery IDs (including match and innings). `POST /api/ball` accepts JSON `{"id":"match1-i1-ball1","outcome":"4"}`. Allowed outcomes: `0`, `1`, `2`, `3`, `4`, `6`, `W`, `WD`, `NB`. Wickets accept optional `dismissal`. `GET /api/state?since=0` returns the current state and retained events. `GET /health` returns status. `POST /api/mode`, `/api/reset`, `/api/settings`, `/api/innings` are local operator endpoints. Server binds to loopback only, no public authentication; do not expose it on the Internet. State lives in memory and resets on server restart.

Optional generic poller for an authorized JSON endpoint that already provides the normalized format `{"events":[{"id":"m1-i1-1","outcome":"4"}]}`:

```powershell
$env:CRIC_FEED_TOKEN = 'your-provider-token' # optional; omit if no auth required
py -3 .\examples\poll_feed.py 'https://YOUR-AUTHORIZED-ENDPOINT' --interval 10
```

Default behavior ignores the initial batch so that historical deliveries are not replayed; start from a fresh feed / a new match for correct totals, or use `--include-existing` to replay the first batch from ball one. The feed must return events in chronological order and only for the innings currently selected. Stop/restart the adapter when changing matches. A commercial provider's raw schema usually needs a custom adapter. Do not use this with unlicensed scraped data.

## Tests
`powershell -ExecutionPolicy Bypass -File .\test.ps1` or `py -3 -m unittest discover -s tests -v`.

## Design and scope
- `server.py`: Python HTTP server, match state, simulator and event API.
- `web/stadium.js`: projected 3D geometry drawn on Canvas2D, joint-based characters, ball movement, camera cuts. This is stylized 2.5D/3D-perspective graphics, not a photorealistic WebGL game engine. Catch/LBW/run-out visualizations are basic and are not exact dismissals.
- `web/broadcast.js`: scoreboard, event queue, optional English/Hindi browser TTS and graphics. Score updates immediately; animation plays afterward. Under bursts, only the most recent four queued animations are retained, while the score still reflects all events.
- `web/admin.js`: operator controls and preview.
- `examples/`: normalized input adapters.

Current limitations: simple limited-overs scoring; no DLS, reviews, byes/leg-byes, penalty runs, compound deliveries, actual player tracking, official match schedule, chat polls, external provider integration, persistent DB, true AI commentary, photorealistic motion capture, automatic OBS scene/stream control. Browser TTS is optional and uses system voices. Windows/OBS performance must be tested on your machine. No footage or real audio is included. Use original branding and ensure data/voice/assets are licensed for your intended public/commercial stream.

References reviewed (not bundled or copied):
- https://onairhero.com/features — feature inspiration.
- https://github.com/webgl-games/live-3d-cricket — MIT procedural visualization architecture reference; remote source could not be cloned in build environment.
- https://github.com/Yash-Kavaiya/cricstudio-voice — broadcast scene reference.
- https://github.com/BridestoweBelstoneCC/Cricket-Live-Stream — score/OBS workflow reference (GPL-3.0).
- https://obsproject.com/kb/browser-source — OBS setup.

## v0.2 — real match score feed

Start the server using `powershell -ExecutionPolicy Bypass -File .\start.ps1`.
In another terminal, from this project folder, run `py -3 connect_live.py` to select an ongoing match from the first page of CricketData, or `py -3 connect_live.py --match MATCH_ID --interval 180 --max-polls 30` for a known ID. Enter the key at the hidden prompt. `--once` tests one fetch (connector then stops). Do not put keys into command arguments, files or messages.
Open `http://127.0.0.1:8766/live` for the real score broadcast and OBS. The old `/broadcast` is still the simulation output, independent of the real feed. Use only `/live` for the real scores. The feed uses `match_info`, with one request per refresh on the plan observed during development. It stops when the quota is unknown/exhausted, the match ends, a request fails, or the polling cap is reached. It retains the latest score, shows fetch age and a paused/stale warning. A successful fetch may itself be delayed at the provider. API keys stay in connector memory. Only use one connector at a time. No actual external feed was contacted during automated testing.

The current API returns score snapshots, not individual deliveries. Only generic score-update graphics are played; no four/six/wicket or simulated shot is inferred. The stadium is illustrative. Player statistics, exact bowling/batting events and provider-confirmed ball-by-ball animation are not integrated. Verify provider broadcasting rights before streaming publicly. Restarting the local server clears in-memory live snapshots. No additional pip packages required.
