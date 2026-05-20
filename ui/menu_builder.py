import re
import subprocess
from typing import List, Optional, Callable, Dict

import rumps

from data.models import Game, GameStatus
from player_names_zh import get_player_name_zh

VISIBLE_DEFAULT = 5

# action_type → Chinese label
_ACTION_ZH = {
    '2pt':       '两分',
    '3pt':       '三分 🔥',
    'freethrow': '罚球',
    'rebound':   '篮板',
    'assist':    '助攻',
    'block':     '盖帽',
    'steal':     '抢断',
    'turnover':  '失误',
}

class _SeparatorItem(rumps.MenuItem):
    IS_SEPARATOR = True
    def __init__(self):
        super().__init__('')


def _separator():
    return _SeparatorItem()


def build_menu_items(
    games: List[Game],
    expanded_game_id: Optional[str],
    show_all: bool,
    notifications_enabled: bool,
    refresh_countdown: int,
    highlights_cache: Dict[str, str],
    on_game_click: Callable,
    on_show_all: Callable,
    on_toggle_notifications: Callable,
    on_alan: Callable,
) -> list:
    items: list = []

    if expanded_game_id:
        expanded = next((g for g in games if g.game_id == expanded_game_id), None)
        if expanded:
            # Game header — clicking collapses back
            items.append(_make_game_header(expanded, on_click=on_game_click))
            # Event items added flat into the main list (not as submenu)
            if expanded.events:
                items.append(rumps.MenuItem('  ── 最新事件 ──'))
                for event in expanded.events:
                    clk = _fmt_event_clock(event.clock)
                    action_zh = _ACTION_ZH.get(event.action_type, event.action_type)
                    name = get_player_name_zh(_full_player_name(event.description))
                    items.append(rumps.MenuItem(
                        f'  {clk}  [{event.team_tricode}] {name}  {action_zh}'
                    ))
        others = [g for g in games if g.game_id != expanded_game_id]
        if others:
            items.append(rumps.MenuItem(
                f'其他 {len(others)} 场比赛 / 查看全部 ▼',
                callback=on_show_all,
            ))
    else:
        visible = games if show_all else games[:VISIBLE_DEFAULT]
        for game in visible:
            items.append(_make_game_header(
                game,
                highlights_cache=highlights_cache,
                on_click=on_game_click,
            ))
        hidden = len(games) - len(visible)
        if hidden > 0:
            items.append(rumps.MenuItem(
                f'▼ 查看更多（还有 {hidden} 场）',
                callback=on_show_all,
            ))

    items.append(_separator())

    notif_icon = '🔔' if notifications_enabled else '🔕'
    items.append(rumps.MenuItem(f'{notif_icon} 赛事播报', callback=on_toggle_notifications))
    items.append(rumps.MenuItem('🎙 艾伦解说', callback=on_alan))
    items.append(rumps.MenuItem(f'↺ {refresh_countdown}s 后刷新'))
    items.append(_separator())
    items.append(rumps.MenuItem('退出', callback=lambda _: rumps.quit_application()))

    return items


def _make_game_header(
    game: Game,
    highlights_cache: Dict[str, str] = None,
    on_click: Callable = None,
) -> rumps.MenuItem:
    title = _game_row_title(game)
    highlights_cache = highlights_cache or {}

    if game.status == GameStatus.FINISHED:
        hl_url = highlights_cache.get(game.game_id)
        if hl_url:
            return rumps.MenuItem(
                title + '   🎬',
                callback=lambda _, url=hl_url: subprocess.Popen(
                    ['open', '-a', 'Google Chrome', url]
                ),
            )
        return rumps.MenuItem(title)  # no callback = grayed out

    # Live / Upcoming: clicking expands/collapses (no sub-items, so callback fires)
    return rumps.MenuItem(
        title,
        callback=(lambda _, gid=game.game_id: on_click(gid)) if on_click else None,
    )


def _game_row_title(game: Game) -> str:
    s = game.status_label()
    if game.status == GameStatus.LIVE:
        return f'● {s}  {game.away_tricode} {game.away_score} — {game.home_score} {game.home_tricode}'
    elif game.status == GameStatus.UPCOMING:
        return f'○ {s}  {game.away_tricode} — {game.home_tricode}'
    else:
        return f'✓ 已结束  {game.away_tricode} {game.away_score} — {game.home_score} {game.home_tricode}'


def _full_player_name(description: str) -> str:
    """从 NBA API 描述里提取球员全名，如 'Stephen Curry 3PT Jump Shot' → 'Stephen Curry'"""
    parts = description.split()
    if len(parts) >= 2:
        return f'{parts[0]} {parts[1]}'
    return parts[0] if parts else ''


def _fmt_event_clock(clock: str) -> str:
    m = re.match(r'PT(\d+)M([\d.]+)S', clock)
    if m:
        return f'{int(m.group(1))}:{int(float(m.group(2))):02d}'
    return '--:--'
