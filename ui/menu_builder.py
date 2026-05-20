import subprocess
from typing import List, Optional, Callable, Dict
import rumps
from data.models import Game, GameStatus

VISIBLE_DEFAULT = 5

# Sentinel used to signal a menu separator.
# rumps accepts None as a separator when building menus, but we wrap it in a
# MenuItem subclass so that code iterating over the returned list can safely
# access .title without an AttributeError.
class _SeparatorItem(rumps.MenuItem):
    """Thin wrapper around rumps.MenuItem used as a separator placeholder."""
    IS_SEPARATOR = True

    def __init__(self):
        super().__init__('')  # empty title — never displayed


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
        # Show only the expanded game + a collapse summary
        expanded = next((g for g in games if g.game_id == expanded_game_id), None)
        if expanded:
            items.append(_make_game_item(expanded, expanded=True, on_click=on_game_click))
        others = [g for g in games if g.game_id != expanded_game_id]
        if others:
            label = f'其他 {len(others)} 场比赛 / 查看全部 ▼'
            items.append(rumps.MenuItem(label, callback=on_show_all))
    else:
        visible = games if show_all else games[:VISIBLE_DEFAULT]
        for game in visible:
            items.append(_make_game_item(
                game, expanded=False,
                highlights_cache=highlights_cache,
                on_click=on_game_click,
            ))
        hidden = len(games) - len(visible)
        if hidden > 0:
            label = f'▼ 查看更多（还有 {hidden} 场）'
            items.append(rumps.MenuItem(label, callback=on_show_all))

    items.append(_separator())

    # Bottom toolbar
    notif_icon = '🔔' if notifications_enabled else '🔕'
    items.append(rumps.MenuItem(f'{notif_icon} 赛事播报', callback=on_toggle_notifications))
    items.append(rumps.MenuItem('🎙 艾伦解说', callback=on_alan))
    items.append(rumps.MenuItem(f'↺ {refresh_countdown}s 后刷新'))
    items.append(_separator())
    items.append(rumps.MenuItem('退出', callback=lambda _: rumps.quit_application()))

    return items


def _make_game_item(
    game: Game,
    expanded: bool,
    highlights_cache: Dict[str, str] = None,
    on_click: Callable = None,
) -> rumps.MenuItem:
    title = _game_row_title(game)
    highlights_cache = highlights_cache or {}

    if game.status == GameStatus.FINISHED:
        # Finished games: clicking opens highlights if available
        hl_url = highlights_cache.get(game.game_id)
        if hl_url:
            callback = lambda _, url=hl_url: subprocess.Popen(
                ['open', '-a', 'Google Chrome', url]
            )
            label = title + '   🎬'
        else:
            callback = None  # disabled (grayed out) when no highlights
            label = title
        return rumps.MenuItem(label, callback=callback)

    # Live / Upcoming: clickable to expand/collapse
    item = rumps.MenuItem(
        title,
        callback=(lambda _, gid=game.game_id: on_click(gid)) if on_click else None,
    )

    if expanded and game.events:
        item.add(rumps.MenuItem('── 最新事件 ──'))
        for event in game.events:
            clk = _fmt_event_clock(event.clock)
            item.add(rumps.MenuItem(f'  {clk}  {event.team_tricode}  {event.description}'))

    return item


def _game_row_title(game: Game) -> str:
    s = game.status_label()
    if game.status == GameStatus.LIVE:
        return f'● {s}  {game.away_tricode} {game.away_score} — {game.home_score} {game.home_tricode}'
    elif game.status == GameStatus.UPCOMING:
        return f'○ {s}  {game.away_tricode} — {game.home_tricode}'
    else:
        return f'✓ 已结束  {game.away_tricode} {game.away_score} — {game.home_score} {game.home_tricode}'


def _fmt_event_clock(clock: str) -> str:
    import re
    m = re.match(r'PT(\d+)M([\d.]+)S', clock)
    if m:
        return f'{int(m.group(1))}:{int(float(m.group(2))):02d}'
    return '--:--'
