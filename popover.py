"""
popover.py — NSPopover + WKWebView 实现

使用苹果原生组件：
- NSPopover: 自动定位在图标正下方、自动收起（点外面关闭）
- WKWebView: 加载 panel.html，显示丰富的卡片 UI
- WKScriptMessageHandler: JS ↔ Python 双向通信桥
"""
import json
import os
import subprocess

import objc
from Foundation import NSObject, NSURL, NSMakeRect
from AppKit import NSPopover, NSSize, NSViewController
from WebKit import WKWebView, WKWebViewConfiguration, WKUserContentController

import config as cfg
from data.fetcher import fetch_today_games, fetch_play_events, fetch_player_stats, fetch_games_for_date, today_str
from data.models import GameStatus
from event_formatter import format_event_zh, fmt_clock
from highlights import check_highlights_available
from player_names_zh import TEAM_NAMES_ZH

import sys as _sys
if getattr(_sys, 'frozen', False):
    # py2app 打包后：Resources/ 目录在 Contents/Resources/
    _RESOURCES = os.path.normpath(os.path.join(os.path.dirname(_sys.executable), '..', 'Resources'))
else:
    _RESOURCES = os.path.dirname(os.path.abspath(__file__))

_HTML_PATH = os.path.join(_RESOURCES, 'ui', 'panel.html')

# ── 数据构建 ─────────────────────────────────────────────────────────────────

def _get_highlights_url(game_id: str, status, config: dict) -> str:
    """先查缓存，缓存没有时对已结束比赛重试 3 次检测并写入缓存。"""
    cached = config['highlights_cache'].get(game_id, '')
    if cached:
        return cached
    if status != GameStatus.FINISHED:
        return ''
    import time
    for attempt in range(3):
        url = check_highlights_available(game_id)
        if url:
            config['highlights_cache'][game_id] = url
            cfg.save_config(config)
            return url
        if attempt < 2:
            time.sleep(2)   # 每次重试间隔 2 秒
    return ''


def _game_to_json(g, config: dict, fetch_events: bool = True) -> dict:
    """将单个 Game 对象序列化为面板 JSON。"""
    from player_names_zh import get_player_name_zh

    # 事件流：优先使用已缓存的 g.events，否则实时拉取
    events = []
    source_events = g.events if (g.events or not fetch_events) else fetch_play_events(g.game_id)
    if g.status == GameStatus.LIVE:
        for e in source_events:
            score_str = f'{e.score_away}–{e.score_home}' if e.score_away and e.score_home else ''
            events.append({
                'clock': fmt_clock(e.clock),
                'team': e.team_tricode,
                'desc': format_event_zh(e.description),
                'score': score_str,
            })

    # 球员数据：优先用已缓存的 g.top_players
    players = []
    if g.status == GameStatus.FINISHED:
        player_list = g.top_players if g.top_players else fetch_player_stats(g.game_id)
        for ps in player_list:
            players.append({
                'name': get_player_name_zh(ps.name),
                'tricode': ps.tricode,
                'pts': ps.points,
                'reb': ps.rebounds,
                'ast': ps.assists,
            })

    return {
        'game_id': g.game_id,
        'home_tricode': g.home_tricode,
        'away_tricode': g.away_tricode,
        'home_name': TEAM_NAMES_ZH.get(g.home_tricode, g.home_tricode),
        'away_name': TEAM_NAMES_ZH.get(g.away_tricode, g.away_tricode),
        'home_score': g.home_score,
        'away_score': g.away_score,
        'status': g.status.name,
        'status_label': g.status_label(),
        'series_text': g.series_text,
        'events': events,
        'top_players': players,
        'highlights_url': _get_highlights_url(g.game_id, g.status, config),
    }


def build_panel_data_from_games(games: list) -> dict:
    """
    直接用已有 Game 对象构建面板数据（不再重复拉网络）。
    用于 app.py 的 _push_data()，确保面板和菜单栏用同一份数据。
    """
    config = cfg.load_config()
    return {
        'games': [_game_to_json(g, config, fetch_events=False) for g in games],
        'notifications_enabled': config['notifications_enabled'],
    }


def build_panel_data(date_str: str = '') -> dict:
    """获取比赛数据（会拉网络）。用于日期切换场景。"""
    config = cfg.load_config()
    today = today_str()
    if not date_str or date_str == today:
        games = fetch_today_games()
    else:
        games = fetch_games_for_date(date_str)
    return {
        'games': [_game_to_json(g, config, fetch_events=True) for g in games],
        'notifications_enabled': config['notifications_enabled'],
    }


# ── JS ↔ Python 消息桥 ────────────────────────────────────────────────────────

class _MessageHandler(NSObject):
    """
    WKScriptMessageHandler。
    JS 调用：window.webkit.messageHandlers.nba.postMessage({action, callbackId, ...})
    Python 回调：evaluateJavaScript('nbaAPIRespond("id", result)')
    """

    @objc.python_method
    def setup(self, webview, popover, app_ref):
        self._webview = webview
        self._popover = popover
        self._app = app_ref

    def userContentController_didReceiveScriptMessage_(self, ucc, message):
        try:
            body = dict(message.body())
            action = body.get('action', '')
            cb = body.get('callbackId', '')
            if action == 'get_data':
                # 数据拉取放后台线程，避免阻塞主线程（NSPopover/WKWebView 会卡住）
                import threading
                webview = self._webview
                def fetch():
                    try:
                        result = self._dispatch(action, body)
                        if cb:
                            js = f'nbaAPIRespond("{cb}", {json.dumps(result)})'
                            webview.evaluateJavaScript_completionHandler_(js, None)
                    except Exception:
                        pass
                threading.Thread(target=fetch, daemon=True).start()
            else:
                result = self._dispatch(action, body)
                if cb:
                    js = f'nbaAPIRespond("{cb}", {json.dumps(result)})'
                    self._webview.evaluateJavaScript_completionHandler_(js, None)
        except Exception:
            pass

    @objc.python_method
    def _dispatch(self, action, body):
        if action == 'get_data':
            try:
                date_str = body.get('date', '')
                return build_panel_data(date_str)
            except Exception as e:
                return {'error': str(e), 'games': [], 'notifications_enabled': True}

        elif action == 'toggle_notifications':
            c = cfg.load_config()
            c['notifications_enabled'] = not c['notifications_enabled']
            cfg.save_config(c)
            # 同步更新 app.py 的内存配置，否则通知开关不生效
            if self._app and hasattr(self._app, '_config'):
                self._app._config['notifications_enabled'] = c['notifications_enabled']
            return {'notifications_enabled': c['notifications_enabled']}

        elif action == 'set_focused_game':
            # 面板展开某场比赛时调用，让 app.py 只播报该比赛
            game_id = body.get('game_id', '')
            if self._app and hasattr(self._app, '_focused_game_id'):
                self._app._focused_game_id = game_id
            return {}

        elif action == 'open_url':
            url = body.get('url', '')
            if url:
                subprocess.Popen(['open', '-a', 'Google Chrome', url])

        elif action == 'open_alan':
            c = cfg.load_config()
            url = c.get('alan_url', '')
            if url:
                subprocess.Popen(['open', '-a', 'Google Chrome', url])
            elif self._app:
                self._app._prompt_alan_url()

        elif action == 'save_alan_url':
            c = cfg.load_config()
            c['alan_url'] = body.get('url', '')
            cfg.save_config(c)

        elif action == 'close_panel':
            if self._popover:
                self._popover.close()

        elif action == 'quit_app':
            if self._popover:
                self._popover.close()
            import rumps
            rumps.quit_application()

        return {}


# ── NSViewController ──────────────────────────────────────────────────────────

class _PanelVC(NSViewController):
    """NSPopover 需要一个 ViewController 持有 View。"""

    @objc.python_method
    def setup(self, webview):
        self._wkview = webview

    def loadView(self):
        self.setView_(self._wkview)


# ── 对外接口 ──────────────────────────────────────────────────────────────────

def create_popover(app_ref):
    """
    创建并返回 (NSPopover, WKWebView, _MessageHandler)。
    在 rumps 的 run loop 启动后调用（需要主线程）。
    """
    # WKWebView 配置
    ucc = WKUserContentController.alloc().init()
    msg_handler = _MessageHandler.alloc().init()
    ucc.addScriptMessageHandler_name_(msg_handler, 'nba')

    wk_config = WKWebViewConfiguration.alloc().init()
    wk_config.setUserContentController_(ucc)

    webview = WKWebView.alloc().initWithFrame_configuration_(
        NSMakeRect(0, 0, 340, 560), wk_config
    )

    # 加载 HTML
    html_url = NSURL.fileURLWithPath_(_HTML_PATH)
    webview.loadFileURL_allowingReadAccessToURL_(html_url, html_url)

    # ViewController
    vc = _PanelVC.alloc().initWithNibName_bundle_(None, None)
    vc.setup(webview)
    vc.loadView()

    # NSPopover
    popover = NSPopover.alloc().init()
    popover.setContentSize_(NSSize(340, 560))
    popover.setBehavior_(1)   # NSPopoverBehaviorTransient：点外部自动关
    popover.setContentViewController_(vc)

    msg_handler.setup(webview, popover, app_ref)
    return popover, webview, msg_handler
