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
        """仅关闭面板窗口（失焦时调用）。"""
        window.destroy()

    def quit_app(self):
        """⏻ 退出按钮：关闭面板并退出父进程（rumps app）。"""
        import signal
        window.destroy()
        try:
            os.kill(os.getppid(), signal.SIGTERM)
        except Exception:
            pass


# ── 位置计算 ──────────────────────────────────────────────────────────────────
_HERE = os.path.dirname(os.path.abspath(__file__))
_HTML_PATH = os.path.join(_HERE, 'ui', 'panel.html')

PANEL_W, PANEL_H = 340, 560

def _calc_position():
    """
    计算面板位置：出现在菜单栏图标正下方。
    macOS Cocoa 坐标系：y=0 在屏幕底部，y 向上增大。
    pywebview 的 x/y 同样使用 Cocoa 坐标。
    """
    try:
        import AppKit
        icon_x = int(os.environ.get('NBA_ICON_X', 0))
        icon_y = int(os.environ.get('NBA_ICON_Y', 0))  # icon 底部 y（Cocoa）

        # 屏幕宽度，防止面板超出右边界
        screen_w = int(AppKit.NSScreen.mainScreen().frame().size.width)

        # x：让面板右边对齐图标右侧，不超出屏幕
        px = min(icon_x, screen_w - PANEL_W - 8)
        px = max(px, 8)

        # y：面板顶部贴着菜单栏底部 = icon_y - panel_height
        # (在 Cocoa 坐标中，icon_y 是 icon 的底部，即菜单栏底部)
        py = icon_y - PANEL_H

        return px, py
    except Exception:
        return None, None

px, py = _calc_position()

# ── 创建窗口 ───────────────────────────────────────────────────────────────────
api = GameAPI()

window = webview.create_window(
    title='NBA Monitor',
    url=f'file://{_HTML_PATH}',
    js_api=api,
    width=PANEL_W,
    height=PANEL_H,
    resizable=False,
    frameless=True,
    easy_drag=False,
    on_top=True,
    transparent=True,
    x=px,
    y=py,
)

# 失去焦点自动关闭通过 HTML 里的 window.blur 事件触发（见 panel.html）

def _on_started():
    """webview 启动后：激活窗口到前台，并监听失焦自动关闭。"""
    import AppKit
    # 让 pywebview 窗口出现在最前面（子进程默认不会抢焦点）
    AppKit.NSApplication.sharedApplication().activateIgnoringOtherApps_(True)

webview.start(func=_on_started, debug=False)
