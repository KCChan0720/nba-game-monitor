import re
import rumps
from data.models import Game, PlayEvent
from event_formatter import format_event_zh
from player_names_zh import TEAM_NAMES_ZH

def _team(tricode: str) -> str:
    return TEAM_NAMES_ZH.get(tricode, tricode)

def _clock(clock: str) -> str:
    m = re.match(r'PT(\d+)M([\d.]+)S', clock)
    return f'{int(m.group(1))}:{int(float(m.group(2))):02d}' if m else ''


def notify_score_event(event: PlayEvent, game: Game) -> None:
    away, home = _team(game.away_tricode), _team(game.home_tricode)
    desc = format_event_zh(event.description)
    period = game.period_label() if hasattr(game, 'period_label') else f'第{game.period}节'
    clk = _clock(event.clock)
    rumps.notification(
        title=f'🏀 {away} vs {home}',
        subtitle=f'{period} {clk}  {game.away_score}–{game.home_score}',
        message=desc,
        sound=False,
    )


def notify_game_starting(game: Game, minutes_until: int) -> None:
    away, home = _team(game.away_tricode), _team(game.home_tricode)
    rumps.notification(
        title='🏀 比赛即将开始',
        subtitle=None,
        message=f'{away} vs {home}  {minutes_until} 分钟后开赛',
        sound=False,
    )


def notify_game_final(game: Game, top_scorer: str = '') -> None:
    away, home = _team(game.away_tricode), _team(game.home_tricode)
    winner = away if game.away_score > game.home_score else home
    msg = f'{winner} 获胜  {game.away_score}–{game.home_score}'
    if top_scorer:
        msg += f'\n{top_scorer}'
    rumps.notification(
        title='🏀 比赛结束',
        subtitle=None,
        message=msg,
        sound=False,
    )
