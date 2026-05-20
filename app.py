import os
import subprocess
import sys
import threading
from datetime import datetime, timezone
from typing import List, Optional, Set

import objc
import rumps
from Foundation import NSObject

import config as cfg
from data.fetcher import fetch_today_games, fetch_play_events, MOCK_MODE
from data.models import Game, GameStatus
from highlights import check_highlights_available, get_highlights_url
from notifier import notify_score_event, notify_game_starting, notify_game_final

REFRESH_INTERVAL = 10
HIGHLIGHTS_CHECK_INTERVAL = 300

_HERE = os.path.dirname(os.path.abspath(__file__))


class _ClickDelegate(NSObject):
    """PyObjC delegate：把状态栏图标的点击直接转发给 App，不显示下拉菜单。"""
    app_ref = None

    @objc.signature(b'v@:@')
    def handleClick_(self, sender):
        if self.app_ref:
            self.app_ref._open_panel()


class NBAMonitorApp(rumps.App):
    def __init__(self):
        super().__init__('🏀', quit_button=None)

        self._config = cfg.load_config()
        if MOCK_MODE:
            self._config['highlights_cache'].setdefault(
                'mock_fin_1', 'https://nba.qq.com/search.html?query=CLE+MIL+highlights'
            )

        self._games: List[Game] = []
        self._seen_event_ids: Set[int] = set()
        self._notified_starting: Set[str] = set()
        self._notified_final: Set[str] = set()
        self._refresh_countdown = REFRESH_INTERVAL
        self._highlights_timers: dict = {}
        self._panel_process: Optional[subprocess.Popen] = None
        self._icon_patched = False

        self._click_delegate = _ClickDelegate.alloc().init()
        self._click_delegate.app_ref = self

        self._refresh_data()
        rumps.Timer(self._on_tick, 1).start()
        # _nsapp 在 run() 里创建，用短延迟 Timer 在 run loop 启动后再打补丁
        rumps.Timer(self._patch_icon_click, 0.2).start()

    # ── Menu ─────────────────────────────────────────────────────────────────

    def _rebuild_menu(self):
        notif_icon = '🔔' if self._config['notifications_enabled'] else '🔕'
        self.menu = [
            rumps.MenuItem('📺 打开比赛面板', callback=self._open_panel),
            None,
            rumps.MenuItem(f'{notif_icon} 赛事播报', callback=self._toggle_notifications),
            rumps.MenuItem('🎙 艾伦解说', callback=self._on_alan),
            None,
            rumps.MenuItem('退出', callback=lambda _: self._quit()),
        ]

    # ── Icon click patch ──────────────────────────────────────────────────────

    def _patch_icon_click(self, timer):
        """run loop 启动后执行一次：移除下拉菜单，改为直接点击打开面板。"""
        timer.stop()
        if self._icon_patched:
            return
        try:
            si = self._nsapp.nsstatusitem
            si.button().setTarget_(self._click_delegate)
            si.button().setAction_('handleClick:')
            si.setMenu_(None)
            self._icon_patched = True
        except Exception as e:
            pass  # 如果失败保持默认菜单行为

    # ── Panel ─────────────────────────────────────────────────────────────────

    def _open_panel(self, _=None):
        # 如果面板已在运行就不重复打开
        if self._panel_process and self._panel_process.poll() is None:
            return
        env = os.environ.copy()
        if MOCK_MODE:
            env['NBA_MOCK'] = '1'
        # 获取图标在屏幕上的坐标，传给 panel.py 做精确定位
        try:
            si = self._nsapp.nsstatusitem
            btn = si.button()
            win = btn.window()
            if win:
                rect = win.convertRectToScreen_(btn.frame())
                env['NBA_ICON_X'] = str(int(rect.origin.x))
                env['NBA_ICON_Y'] = str(int(rect.origin.y))  # Cocoa 坐标（y=0 在屏幕底部）
        except Exception:
            pass
        self._panel_process = subprocess.Popen(
            [sys.executable, os.path.join(_HERE, 'panel.py')],
            env=env,
        )

    # ── Timer ─────────────────────────────────────────────────────────────────

    def _on_tick(self, _):
        self._refresh_countdown -= 1
        if self._refresh_countdown <= 0:
            self._refresh_countdown = REFRESH_INTERVAL
            threading.Thread(target=self._refresh_data, daemon=True).start()

    # ── Data ──────────────────────────────────────────────────────────────────

    def _refresh_data(self):
        try:
            games = fetch_today_games()
            for game in games:
                if game.status == GameStatus.LIVE:
                    game.events = fetch_play_events(game.game_id)
                    self._check_score_notifications(game)
                elif game.status == GameStatus.UPCOMING:
                    self._check_starting_soon_notification(game)
                elif game.status == GameStatus.FINISHED:
                    self._check_final_notification(game)
                    self._schedule_highlights_check(game)
            self._games = games
        except Exception:
            pass
        self._update_title()

    def _update_title(self):
        live = [g for g in self._games if g.status == GameStatus.LIVE]
        if live:
            g = live[0]
            self.title = f'🏀 {g.away_tricode} {g.away_score}–{g.home_score} {g.home_tricode} {g.status_label()}'
        elif self._games:
            self.title = f'🏀 今日 {len(self._games)} 场'
        else:
            self.title = '🏀'

    # ── Notifications ─────────────────────────────────────────────────────────

    def _check_score_notifications(self, game: Game):
        if not self._config['notifications_enabled']:
            return
        for event in game.events:
            if event.action_number not in self._seen_event_ids:
                self._seen_event_ids.add(event.action_number)
                if event.action_type in ('2pt', '3pt', 'freethrow'):
                    notify_score_event(event, game)

    def _check_starting_soon_notification(self, game: Game):
        if not self._config['notifications_enabled'] or game.game_id in self._notified_starting:
            return
        try:
            start = datetime.fromisoformat(game.start_time_utc.replace('Z', '+00:00'))
            minutes_until = (start - datetime.now(timezone.utc)).total_seconds() / 60
            if 0 < minutes_until <= 10:
                notify_game_starting(game, int(minutes_until))
                self._notified_starting.add(game.game_id)
        except Exception:
            pass

    def _check_final_notification(self, game: Game):
        if not self._config['notifications_enabled'] or game.game_id in self._notified_final:
            return
        notify_game_final(game)
        self._notified_final.add(game.game_id)

    # ── Highlights ────────────────────────────────────────────────────────────

    def _schedule_highlights_check(self, game: Game):
        if game.game_id in self._config['highlights_cache']:
            return
        if game.game_id in self._highlights_timers:
            return
        self._highlights_timers[game.game_id] = True
        threading.Thread(target=self._poll_highlights, args=(game,), daemon=True).start()

    def _poll_highlights(self, game: Game):
        import time
        for _ in range(12):
            if check_highlights_available(game.home_tricode, game.away_tricode):
                url = get_highlights_url(game.home_tricode, game.away_tricode)
                self._config['highlights_cache'][game.game_id] = url
                cfg.save_config(self._config)
                return
            time.sleep(HIGHLIGHTS_CHECK_INTERVAL)

    # ── Callbacks ─────────────────────────────────────────────────────────────

    def _toggle_notifications(self, _):
        self._config['notifications_enabled'] = not self._config['notifications_enabled']
        cfg.save_config(self._config)
        self._rebuild_menu()

    def _on_alan(self, _):
        url = self._config.get('alan_url', '')
        if not url:
            w = rumps.Window(
                message='请输入艾伦解说的直播链接：',
                title='艾伦解说',
                default_text='',
                ok='保存并打开',
                cancel='取消',
                dimensions=(400, 24),
            )
            response = w.run()
            if response.clicked and response.text.strip():
                url = response.text.strip()
                self._config['alan_url'] = url
                cfg.save_config(self._config)
            else:
                return
        subprocess.Popen(['open', '-a', 'Google Chrome', url])

    def _quit(self):
        if self._panel_process and self._panel_process.poll() is None:
            self._panel_process.terminate()
        rumps.quit_application()
