# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

```bash
# Run the app
python3 main.py

# Run all tests
python3 -m pytest tests/ -q

# Run a single test file
python3 -m pytest tests/test_models.py -v

# Run a single test
python3 -m pytest tests/test_models.py::test_period_label_overtime_1 -v
```

## Architecture

This is a macOS menu bar app built with Python. Two layers run in the same process:

**1. Menu bar layer (`app.py`, `main.py`)**
- `main.py` sets `NSApplicationActivationPolicyAccessory` (no Dock icon) then starts `NBAMonitorApp`
- `NBAMonitorApp(rumps.App)` owns the status bar icon and the smart refresh timer
- A `_ClickDelegate(NSObject)` patches the status bar button at startup (0.05s Timer) to call `_toggle_panel()` directly instead of showing a dropdown menu — `si.setMenu_(None)` is called to remove the dropdown
- Smart refresh: `REFRESH_LIVE=10s` when any game is LIVE, `REFRESH_IDLE=60s` otherwise
- `self._games` is the **single source of truth** — both menu bar title and panel always read from it

**2. Panel layer (`popover.py`, `ui/panel.html`)**
- `NSPopover` + `WKWebView` auto-positions below the status bar icon and dismisses on outside click
- Created in `_setup_popover()` (called from a 0.05s Timer after the run loop starts)
- JS ↔ Python bridge: JS sends `window.webkit.messageHandlers.nba.postMessage({action, callbackId, ...})` → Python runs `_MessageHandler._dispatch()` in a background thread for `get_data` actions → Python calls back via `evaluateJavaScript_completionHandler_('nbaAPIRespond("id", result)', None)`
- `get_data` actions run in background thread to avoid blocking the main thread (UI)
- Data push flow: `_refresh_data()` → updates `self._games` → if panel open, calls `_push_data()` → `build_panel_data_from_games(self._games)` (no second network request)

## Data Sources

**Today's games**: NBA official CDN — `cdn.nba.com/static/json/liveData/scoreboard/todaysScoreboard_00.json`  
Requires `Referer: https://www.nba.com` header (returns 403 without it).

**Historical/future dates**: Tencent Sports API — `matchweb.sports.qq.com/feeds/type/list?indexID={nba_date}`  
Beijing time offset: `nba_index_date = beijing_date - 1 day` (NBA games tip off US evening = next morning Beijing time). The API's `startTime` field uses Beijing time; filter by `startTime.startswith(beijing_date_str)`.

**Play-by-play**: `cdn.nba.com/static/json/liveData/playbyplay/playbyplay_{game_id}.json`  
**Boxscore** (player stats): `cdn.nba.com/static/json/liveData/boxscore/boxscore_{game_id}.json`

## Key Files

| File | Responsibility |
|------|---------------|
| `app.py` | Orchestrator: timer, notifications, highlights polling, data sync |
| `popover.py` | NSPopover + WKWebView panel; `TEAM_NAMES_ZH` dict; `build_panel_data_from_games()` |
| `data/fetcher.py` | All NBA/Tencent network calls; `fetch_today_games`, `fetch_play_events`, `fetch_games_for_date`, `fetch_player_stats` |
| `data/models.py` | `Game`, `PlayEvent`, `PlayerStat` dataclasses; `period_label()` handles OT (`第5节`→`加时`) |
| `event_formatter.py` | Translates NBA play-by-play descriptions to Chinese. Two formats: standard (`Stephen Curry 3PT Jump Shot`) and abbreviated (`MISS D. Harper 15' pullup Shot`). Baidu Translate API fallback when English remains. |
| `highlights.py` | Tencent `matchVideoRelated` API; `_tencent_mid()` converts NBA game_id: `'0042500301'` → `'100000:10042500301'` |
| `player_names_zh.py` | `PLAYER_NAMES_ZH` dict (full English name → Chinese); used by both event_formatter and notifier |
| `translator.py` | Optional Baidu Translate API; injected into event_formatter via `set_baidu_config()` |
| `ui/panel.html` | Single-file HTML/CSS/JS panel. `updateFromPython(data)` handles smart DOM updates (avoids full re-render when only scores change). `seriesZh()` translates `"SAS leads 1-0"` → `"马刺 1-0 领先"`. |

## Configuration

`~/.nba_monitor_config.json`:
```json
{
  "notifications_enabled": true,
  "alan_url": "",       
  "baidu_appid": "",    
  "baidu_key": "",      
  "highlights_cache": {}
}
```

`baidu_appid`/`baidu_key`: optional Baidu Translate API credentials. When set, `event_formatter.py` auto-translates descriptions that still contain English after local pattern matching. Set via `set_baidu_config()` at app startup.

## macOS / PyObjC Notes

- `NSPopover.showRelativeToRect_ofView_preferredEdge_()` with `NSRectEdgeMinY` positions the panel below the status bar button
- Status bar item accessed via `self._nsapp.nsstatusitem` (available after `run()` starts the Cocoa loop)
- `_SeparatorItem` with `IS_SEPARATOR=True` is used in some places as a sentinel — check `hasattr(item, 'IS_SEPARATOR')` when iterating menu items
- `NBAMonitorApp` never calls `setMenu_()` in `__init__` because `_nsapp` doesn't exist yet; the icon click patch must happen in a Timer callback after `run()` starts

## Testing

Tests use `monkeypatch` to mock `rumps.notification` and `requests.get`. No tests directly invoke `app.py` or `popover.py` (integration layer). When adding tests for new fetcher functions, mock at `data.fetcher.requests.get`.
