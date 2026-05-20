import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import IntEnum
from typing import List, Optional


class GameStatus(IntEnum):
    UPCOMING = 1
    LIVE = 2
    FINISHED = 3


@dataclass
class PlayEvent:
    action_number: int
    team_tricode: str
    description: str
    period: int
    clock: str
    action_type: str
    score_away: str = ''
    score_home: str = ''


@dataclass
class PlayerStat:
    name: str
    tricode: str
    points: int
    rebounds: int
    assists: int


@dataclass
class Game:
    game_id: str
    home_tricode: str
    away_tricode: str
    home_score: int
    away_score: int
    status: GameStatus
    period: int
    clock: str
    start_time_utc: str
    events: List[PlayEvent] = field(default_factory=list)
    series_text: str = ''               # e.g. "NYK leads 1-0"
    top_players: List[PlayerStat] = field(default_factory=list)  # 已结束时的主要球员数据

    def score_diff(self) -> int:
        return abs(self.home_score - self.away_score)

    def clock_display(self) -> str:
        if not self.clock:
            return ''
        m = re.match(r'PT(\d+)M([\d.]+)S', self.clock)
        if m:
            return f'{int(m.group(1))}:{int(float(m.group(2))):02d}'
        return ''

    def period_label(self) -> str:
        """第N节，加时赛为'加时'/'加时2'..."""
        if self.period <= 4:
            return f'第{self.period}节'
        elif self.period == 5:
            return '加时'
        else:
            return f'加时{self.period - 4}'

    def status_label(self) -> str:
        if self.status == GameStatus.LIVE:
            clk = self.clock_display()
            p = self.period_label()
            return f'{p} {clk}' if clk else p
        elif self.status == GameStatus.UPCOMING:
            try:
                dt = datetime.fromisoformat(self.start_time_utc.replace('Z', '+00:00'))
                return dt.astimezone().strftime('%H:%M')
            except Exception:
                return 'TBD'
        else:
            return '已结束'
