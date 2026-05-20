import re
import rumps
from data.models import Game, PlayEvent


def notify_score_event(event: PlayEvent, game: Game) -> None:
    clk = _fmt_clock(event.clock)
    rumps.notification(
        title=f'NBA Monitor · {game.away_tricode} vs {game.home_tricode}',
        subtitle=None,
        message=f'{event.description}\n{game.away_score}–{game.home_score}  Q{event.period} {clk}',
        sound=False,
    )


def notify_game_starting(game: Game, minutes_until: int) -> None:
    rumps.notification(
        title='NBA Monitor · 比赛即将开始',
        subtitle=None,
        message=f'{game.away_tricode} vs {game.home_tricode} 将在 {minutes_until} 分钟后开始',
        sound=False,
    )


def notify_game_final(game: Game, top_scorer: str = '') -> None:
    winner = game.away_tricode if game.away_score > game.home_score else game.home_tricode
    msg = f'{winner} 获胜，最终 {game.away_score}–{game.home_score}'
    if top_scorer:
        msg += f'\n{top_scorer}'
    rumps.notification(
        title='NBA Monitor · 比赛结束',
        subtitle=None,
        message=msg,
        sound=False,
    )


def _fmt_clock(clock: str) -> str:
    m = re.match(r'PT(\d+)M([\d.]+)S', clock)
    if m:
        return f'{int(m.group(1))}:{int(float(m.group(2))):02d}'
    return ''
