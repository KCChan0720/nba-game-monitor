# app.py
import subprocess
import threading
import time
from datetime import datetime, timezone
from typing import List, Optional, Set

import rumps

import config as cfg
from data.fetcher import fetch_today_games, fetch_play_events, MOCK_MODE
from data.models import Game, GameStatus
from highlights import check_highlights_available, get_highlights_url
from notifier import notify_score_event, notify_game_starting, notify_game_final
from ui.menu_builder import build_menu_items

REFRESH_INTERVAL = 10          # seconds between data fetches
HIGHLIGHTS_CHECK_INTERVAL = 300  # 5 minutes


class NBAMonitorApp(rumps.App):
    def __init__(self):
        super().__init__('🏀', quit_button=None)
        self._config = cfg.load_config()
        if MOCK_MODE:
            # 预置一条集锦缓存，用于测试「有集锦」按钮激活状态
            self._config['highlights_cache'].setdefault(
                'mock_fin_1', 'https://nba.qq.com/search.html?query=CLE+MIL+highlights'
            )
        self._games: List[Game] = []
        self._expanded_game_id: Optional[str] = None
        self._show_all: bool = False
        self._seen_event_ids: Set[int] = set()
        self._notified_starting: Set[str] = set()
        self._notified_final: Set[str] = set()
        self._refresh_countdown = REFRESH_INTERVAL
        self._highlights_timers: dict = {}

        self._refresh_data()
        self._rebuild_menu()

        # Tick every 1 second for the countdown; fetch data every REFRESH_INTERVAL
        rumps.Timer(self._on_tick, 1).start()

    # ── Timer ────────────────────────────────────────────────────────────────

    def _on_tick(self, _timer):
        self._refresh_countdown -= 1
        if self._refresh_countdown <= 0:
            self._refresh_countdown = REFRESH_INTERVAL
            threading.Thread(target=self._refresh_data, daemon=True).start()
        else:
            self._update_title_and_countdown()

    # ── Data ─────────────────────────────────────────────────────────────────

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
            pass  # keep stale data on network error
        self._update_title_and_countdown()
        self._rebuild_menu()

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
        if not self._config['notifications_enabled']:
            return
        if game.game_id in self._notified_starting:
            return
        try:
            start = datetime.fromisoformat(game.start_time_utc.replace('Z', '+00:00'))
            now = datetime.now(timezone.utc)
            minutes_until = (start - now).total_seconds() / 60
            if 0 < minutes_until <= 10:
                notify_game_starting(game, int(minutes_until))
                self._notified_starting.add(game.game_id)
        except Exception:
            pass

    def _check_final_notification(self, game: Game):
        if not self._config['notifications_enabled']:
            return
        if game.game_id in self._notified_final:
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
        threading.Thread(
            target=self._poll_highlights, args=(game,), daemon=True
        ).start()

    def _poll_highlights(self, game: Game):
        for _ in range(12):  # try for up to 1 hour (12 × 5 min)
            if check_highlights_available(game.home_tricode, game.away_tricode):
                url = get_highlights_url(game.home_tricode, game.away_tricode)
                self._config['highlights_cache'][game.game_id] = url
                cfg.save_config(self._config)
                self._rebuild_menu()
                return
            time.sleep(HIGHLIGHTS_CHECK_INTERVAL)

    # ── Menu ─────────────────────────────────────────────────────────────────

    def _rebuild_menu(self):
        items = build_menu_items(
            games=self._games,
            expanded_game_id=self._expanded_game_id,
            show_all=self._show_all,
            notifications_enabled=self._config['notifications_enabled'],
            refresh_countdown=self._refresh_countdown,
            highlights_cache=self._config['highlights_cache'],
            on_game_click=self._on_game_click,
            on_show_all=self._on_show_all,
            on_toggle_notifications=self._on_toggle_notifications,
            on_alan=self._on_alan,
        )
        self.menu.clear()
        for item in items:
            if hasattr(item, 'IS_SEPARATOR'):
                self.menu.add(rumps.separator)
            else:
                self.menu.add(item)

    def _update_title_and_countdown(self):
        live = [g for g in self._games if g.status == GameStatus.LIVE]
        if live:
            g = live[0]
            self.title = (
                f'🏀 {g.away_tricode} {g.away_score}–{g.home_score} {g.home_tricode}'
                f' {g.status_label()}'
            )
        elif self._games:
            self.title = f'🏀 今日 {len(self._games)} 场比赛'
        else:
            self.title = '🏀'

    # ── Callbacks ────────────────────────────────────────────────────────────

    def _on_game_click(self, game_id: str):
        self._expanded_game_id = None if self._expanded_game_id == game_id else game_id
        self._show_all = False
        self._rebuild_menu()

    def _on_show_all(self, _):
        if self._expanded_game_id:
            self._expanded_game_id = None
        else:
            self._show_all = not self._show_all
        self._rebuild_menu()

    def _on_toggle_notifications(self, _):
        self._config['notifications_enabled'] = not self._config['notifications_enabled']
        cfg.save_config(self._config)
        self._rebuild_menu()

    def _on_alan(self, _):
        url = self._config.get('alan_url', '')
        if not url:
            window = rumps.Window(
                message='请输入艾伦解说的直播链接：',
                title='艾伦解说',
                default_text='',
                ok='保存并打开',
                cancel='取消',
                dimensions=(400, 24),
            )
            response = window.run()
            if response.clicked and response.text.strip():
                url = response.text.strip()
                self._config['alan_url'] = url
                cfg.save_config(self._config)
            else:
                return
        subprocess.Popen(['open', '-a', 'Google Chrome', url])
