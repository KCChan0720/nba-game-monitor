"""
panel.py — NBA 面板（子进程），由 app.py 启动。

三个关键修复：
1. 启动时设置 NSApplicationActivationPolicyRegular，确保窗口能显示
2. 去掉 transparent=True（触发已弃用 API）
3. close_panel 只关窗口，不 kill 父进程；quit_app 才完全退出
"""
import json
import os
import subprocess
import sys

# macOS 要求在创建任何窗口前先设置激活策略
import AppKit
_ns_app = AppKit.NSApplication.sharedApplication()
_ns_app.setActivationPolicy_(0)   # NSApplicationActivationPolicyRegular

import webview

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import config as cfg
from data.fetcher import fetch_today_games, fetch_play_events, MOCK_MODE
from data.models import GameStatus
from player_names_zh import get_player_name_zh
from ui.menu_builder import _ACTION_ZH, _full_player_name, _fmt_event_clock

PANEL_W, PANEL_H = 340, 560
_HERE = os.path.dirname(os.path.abspath(__file__))


class GameAPI:
    def get_data(self) -> str:
        try:
            config = cfg.load_config()
            if MOCK_MODE:
                config['highlights_cache'].setdefault(
                    'mock_fin_1', 'https://nba.qq.com/search.html?query=CLE+MIL+highlights'
                )
            games = fetch_today_games()
            games_json = []
            for g in games:
                events = []
                if g.status == GameStatus.LIVE:
                    for e in fetch_play_events(g.game_id):
                        events.append({
                            'clock': _fmt_event_clock(e.clock),
                            'team': e.team_tricode,
                            'player': get_player_name_zh(_full_player_name(e.description)),
                            'action': _ACTION_ZH.get(e.action_type, e.action_type),
                        })
                games_json.append({
                    'game_id': g.game_id,
                    'home_tricode': g.home_tricode,
                    'away_tricode': g.away_tricode,
                    'home_score': g.home_score,
                    'away_score': g.away_score,
                    'status': g.status.name,
                    'status_label': g.status_label(),
                    'events': events,
                    'highlights_url': config['highlights_cache'].get(g.game_id, ''),
                })
            return json.dumps({
                'games': games_json,
                'notifications_enabled': config['notifications_enabled'],
            })
        except Exception as e:
            return json.dumps({'error': str(e), 'games': [], 'notifications_enabled': True})

    def toggle_notifications(self) -> str:
        config = cfg.load_config()
        config['notifications_enabled'] = not config['notifications_enabled']
        cfg.save_config(config)
        return json.dumps({'notifications_enabled': config['notifications_enabled']})

    def open_url(self, url: str):
        subprocess.Popen(['open', '-a', 'Google Chrome', url])

    def open_alan(self):
        config = cfg.load_config()
        url = config.get('alan_url', '')
        if url:
            subprocess.Popen(['open', '-a', 'Google Chrome', url])
        else:
            window.evaluate_js("""
                const url = prompt('请输入艾伦解说直播链接：');
                if (url && url.trim()) {
                    window.pywebview.api.save_alan_url(url.trim()).then(() => {
                        window.pywebview.api.open_alan();
                    });
                }
            """)

    def save_alan_url(self, url: str):
        config = cfg.load_config()
        config['alan_url'] = url
        cfg.save_config(config)

    def close_panel(self):
        """仅关闭窗口，不影响父进程（rumps 继续运行）。"""
        window.destroy()

    def quit_app(self):
        """⏻：关闭面板并退出整个 app（rumps + panel）。"""
        import signal
        window.destroy()
        try:
            os.kill(os.getppid(), signal.SIGTERM)
        except Exception:
            pass


# ── 计算窗口位置 ──────────────────────────────────────────────────────────────
def _calc_pos():
    try:
        ix = int(os.environ.get('NBA_ICON_X', 0))
        iy = int(os.environ.get('NBA_ICON_Y', 0))
        sw = int(AppKit.NSScreen.mainScreen().frame().size.width)
        px = max(8, min(ix, sw - PANEL_W - 8))
        py = iy - PANEL_H
        return px, py
    except Exception:
        return None, None


px, py = _calc_pos()

# ── 创建窗口 ──────────────────────────────────────────────────────────────────
api = GameAPI()
window = webview.create_window(
    title='NBA Monitor',
    url=f'file://{os.path.join(_HERE, "ui", "panel.html")}',
    js_api=api,
    width=PANEL_W,
    height=PANEL_H,
    resizable=False,
    frameless=True,
    on_top=True,
    background_color='#EBEBEB',
    x=px,
    y=py,
)


def _on_started():
    # 确保窗口出现在最前面
    _ns_app.activateIgnoringOtherApps_(True)


webview.start(func=_on_started, debug=False)
