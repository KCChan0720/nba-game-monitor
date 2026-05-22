import os
import subprocess
import threading
from datetime import datetime, timezone
from typing import List, Set

import objc
import rumps
from Foundation import NSObject

import config as cfg
from data.fetcher import fetch_today_games, fetch_play_events, fetch_player_stats
from data.models import Game, GameStatus
from highlights import check_highlights_available
from notifier import notify_score_event, notify_game_starting, notify_game_final

REFRESH_LIVE = 10       # 有直播时每 10 秒刷新
REFRESH_IDLE = 60       # 无比赛时每 60 秒刷新
HIGHLIGHTS_CHECK_INTERVAL = 300
_HERE = os.path.dirname(os.path.abspath(__file__))


@rumps.notifications
def _on_notification_click(info):
    """用户点击通知横幅的「显示」按钮时，打开面板。"""
    app_ref = getattr(rumps.App, '*app_instance', None)
    if app_ref and hasattr(app_ref, '_show_panel'):
        app_ref._show_panel()


class _ClickDelegate(NSObject):
    """点击状态栏图标时直接触发 toggle，不显示下拉菜单。"""
    app_ref = None

    @objc.signature(b'v@:@')
    def handleClick_(self, sender):
        if self.app_ref:
            self.app_ref._toggle_panel()


class NBAMonitorApp(rumps.App):
    def __init__(self):
        super().__init__('🏀', quit_button=None)

        self._config = cfg.load_config()
        # 注入百度翻译配置（若已配置则自动翻译未识别的事件描述）
        from event_formatter import set_baidu_config
        set_baidu_config(
            self._config.get('baidu_appid', ''),
            self._config.get('baidu_key', ''),
        )
        self._games: List[Game] = []
        self._focused_game_id: str = ''  # 面板当前展开的比赛，空字符串=全部通知
        self._popover = None
        self._wkwebview = None
        self._icon_patched = False
        self._seen_event_ids: Set[int] = set()
        self._notified_starting: Set[str] = set()
        self._notified_final: Set[str] = set()
        self._highlights_timers: dict = {}
        self._countdown = REFRESH_LIVE   # 倒计时，每秒 -1

        self._click_delegate = _ClickDelegate.alloc().init()
        self._click_delegate.app_ref = self

        # 尽快初始化 popover + 劫持图标点击（需要 run loop 已启动）
        rumps.Timer(self._setup, 0.05).start()

        self._refresh_data()
        rumps.Timer(self._on_tick, 1).start()  # 每秒 tick，智能决定何时刷新

    # ── 初始化（run loop 启动后） ───────────────────────────────────────────────

    def _setup(self, timer):
        timer.stop()
        self._setup_popover()
        self._patch_icon_click()

    def _setup_popover(self):
        from popover import create_popover
        try:
            self._popover, self._wkwebview, _ = create_popover(self)
        except Exception as e:
            pass

    def _patch_icon_click(self):
        if self._icon_patched:
            return
        try:
            si = self._nsapp.nsstatusitem
            si.button().setTarget_(self._click_delegate)
            si.button().setAction_('handleClick:')
            si.setMenu_(None)
            self._icon_patched = True
        except Exception:
            pass

    # ── Popover 显示/关闭 ─────────────────────────────────────────────────────

    def _toggle_panel(self):
        if self._popover is None:
            return
        if self._popover.isShown():
            self._popover.close()
        else:
            self._show_panel()

    def _show_panel(self):
        # 推送最新数据到 WKWebView
        # 先立即弹出面板，再异步推送数据（避免网络请求阻塞弹出动画）
        btn = self._nsapp.nsstatusitem.button()
        from AppKit import NSRectEdgeMinY
        self._popover.showRelativeToRect_ofView_preferredEdge_(
            btn.bounds(), btn, NSRectEdgeMinY
        )
        threading.Thread(target=self._push_data, daemon=True).start()

    def _push_data(self):
        """把最新比赛数据推送到 WKWebView。"""
        if self._wkwebview is None:
            return
        import json
        from popover import build_panel_data_from_games
        try:
            has_live = any(g.status == GameStatus.LIVE for g in self._games)
            interval = REFRESH_LIVE if has_live else REFRESH_IDLE
            # 直接用 self._games（已拉好的数据），不再二次请求
            data = build_panel_data_from_games(self._games)
            data['refresh_interval'] = interval
            data['countdown'] = max(1, self._countdown)  # 当前剩余秒数
            js = f'updateFromPython({json.dumps(data, ensure_ascii=False)})'
            self._wkwebview.evaluateJavaScript_completionHandler_(js, None)
        except Exception:
            pass

    # ── alan URL 弹窗（在主线程显示 rumps.Window） ───────────────────────────

    def _prompt_alan_url(self):
        w = rumps.Window(
            message='请输入直播网站的直播链接：',
            title='直播网站',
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
            subprocess.Popen(['open', '-a', 'Google Chrome', url])

    # ── Timer ─────────────────────────────────────────────────────────────────

    def _on_tick(self, _):
        self._countdown -= 1
        if self._countdown <= 0:
            has_live = any(g.status == GameStatus.LIVE for g in self._games)
            self._countdown = REFRESH_LIVE if has_live else REFRESH_IDLE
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
                    # 预取球员数据，面板和菜单栏共用同一份
                    if not game.top_players:
                        game.top_players = fetch_player_stats(game.game_id)
            self._games = games
        except Exception:
            pass
        self._update_title()
        # 面板打开时同步推送（直接用 self._games，不再重复拉网络）
        if self._popover and self._popover.isShown():
            self._push_data()

    def _update_title(self):
        from popover import TEAM_NAMES_ZH
        live = [g for g in self._games if g.status == GameStatus.LIVE]
        if live:
            g = live[0]
            away = TEAM_NAMES_ZH.get(g.away_tricode, g.away_tricode)
            home = TEAM_NAMES_ZH.get(g.home_tricode, g.home_tricode)
            self.title = f'🏀 {away} {g.away_score}–{g.home_score} {home} {g.status_label()}'
        else:
            self.title = '🏀'  # 无直播时只显示图标，不显示文案

    # ── Notifications ─────────────────────────────────────────────────────────

    def _check_score_notifications(self, game: Game):
        if not self._config['notifications_enabled']:
            return
        # 如果用户在面板里展开了某场比赛，只播报那场；没展开则播报全部直播
        if self._focused_game_id and game.game_id != self._focused_game_id:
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
            url = check_highlights_available(game.game_id)
            if url:
                self._config['highlights_cache'][game.game_id] = url
                cfg.save_config(self._config)
                return
            time.sleep(HIGHLIGHTS_CHECK_INTERVAL)
