"""
panel.py — 独立进程，用 pywebview 展示 NBA 面板 HTML
由 app.py 通过 subprocess 启动。
"""
import json
import os
import subprocess
import sys

import webview

# 把项目根目录加入 sys.path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import config as cfg
from data.fetcher import fetch_today_games, fetch_play_events, MOCK_MODE
from data.models import GameStatus
from player_names_zh import get_player_name_zh
from ui.menu_builder import _ACTION_ZH, _full_player_name, _fmt_event_clock


class GameAPI:
    """pywebview JS bridge — 所有方法均可在 HTML 里通过 window.pywebview.api.xxx() 调用"""

    def get_data(self) -> str:
        """返回完整面板数据（比赛列表 + 配置状态）"""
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
                    raw_events = fetch_play_events(g.game_id)
                    for e in raw_events:
                        name = get_player_name_zh(_full_player_name(e.description))
                        action_zh = _ACTION_ZH.get(e.action_type, e.action_type)
                        clk = _fmt_event_clock(e.clock)
                        events.append({
                            'clock': clk,
                            'team': e.team_tricode,
                            'player': name,
                            'action': action_zh,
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
            # 弹输入框让用户填写（在主窗口里提示）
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
        import signal
        window.destroy()
        # 同时退出父进程（rumps app）
        os.kill(os.getppid(), signal.SIGTERM)


# ── HTML 路径 ─────────────────────────────────────────────────────────────────
_HERE = os.path.dirname(os.path.abspath(__file__))
_HTML_PATH = os.path.join(_HERE, 'ui', 'panel.html')

api = GameAPI()

window = webview.create_window(
    title='NBA Monitor',
    url=f'file://{_HTML_PATH}',
    js_api=api,
    width=340,
    height=560,
    resizable=False,
    frameless=True,
    easy_drag=True,
    on_top=True,
    background_color='#EBEBEB',
    x=None,   # 居中或上次位置
    y=None,
)

webview.start(debug=False)
