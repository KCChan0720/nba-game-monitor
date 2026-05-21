import re
import rumps
from data.models import Game, PlayEvent
from event_formatter import format_event_zh

_TEAM_ZH = {
    'ATL': '老鹰',   'BOS': '凯尔特人', 'BKN': '篮网',   'CHA': '黄蜂',
    'CHI': '公牛',   'CLE': '骑士',     'DAL': '独行侠', 'DEN': '掘金',
    'DET': '活塞',   'GSW': '勇士',     'HOU': '火箭',   'IND': '步行者',
    'LAC': '快船',   'LAL': '湖人',     'MEM': '灰熊',   'MIA': '热火',
    'MIL': '雄鹿',   'MIN': '森林狼',   'NOP': '鹈鹕',   'NYK': '尼克斯',
    'OKC': '雷霆',   'ORL': '魔术',     'PHI': '76人',   'PHX': '太阳',
    'POR': '开拓者', 'SAC': '国王',     'SAS': '马刺',   'TOR': '猛龙',
    'UTA': '爵士',   'WAS': '奇才',
}

def _team(tricode: str) -> str:
    return _TEAM_ZH.get(tricode, tricode)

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
