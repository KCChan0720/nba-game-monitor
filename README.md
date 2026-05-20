# 🏀 NBA Game Monitor

A macOS menu bar app that shows live NBA scores and sends silent notifications for key events.

## Features

- Live scores in the menu bar (e.g. `LAL 98–102 GSW Q3`)
- Click to expand any game and see the latest play-by-play events
- Silent macOS notifications for scoring plays, game starts, and final scores (toggle on/off)
- Automatic highlights detection on Tencent NBA after games end
- 🎙 Quick-access button for your commentary stream of choice

## Requirements

- macOS 10.14+
- Python 3.9+

## Install & Run

```bash
git clone https://github.com/your-username/nba-game-monitoring.git
cd nba-game-monitoring
pip3 install -r requirements.txt
python3 main.py
```

## Configuration

Edit `~/.nba_monitor_config.json` to customize:

```json
{
  "notifications_enabled": true,
  "alan_url": "YOUR_COMMENTARY_URL_HERE",
  "highlights_cache": {}
}
```

Set `alan_url` to any URL you want the 🎙 button to open. Leave it empty (`""`) to disable the button.

## Notes

- Data is sourced from an unofficial NBA API (`stats.nba.com`). Users in mainland China may need a VPN.
- Highlights links point to Tencent NBA (`nba.qq.com`).
- Data updates approximately every 30–60 seconds (NBA CDN pipeline delay).

## Project Structure

```
├── main.py          # Entry point
├── app.py           # Menu bar app controller
├── config.py        # User config (JSON)
├── notifier.py      # macOS notifications
├── highlights.py    # Tencent NBA highlights detection
├── data/
│   ├── fetcher.py   # NBA API data fetching
│   └── models.py    # Game/PlayEvent data models
├── ui/
│   └── menu_builder.py  # Builds the dropdown menu
└── tests/           # Unit tests (pytest)
```

## License

MIT
