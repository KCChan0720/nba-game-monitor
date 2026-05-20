import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import IntEnum
from typing import List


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
    action_type: str  # '2pt', '3pt', 'rebound', 'assist', 'freethrow', 'turnover', etc.
    score_away: str = ''   # 本次事件后的客队比分，如 "102"
    score_home: str = ''   # 本次事件后的主队比分，如 "98"


@dataclass
class Game:
    game_id: str
    home_tricode: str
    away_tricode: str
    home_score: int
    away_score: int
    status: GameStatus
    period: int
    clock: str          # ISO 8601 duration, e.g. 'PT04M21.00S'
    start_time_utc: str # ISO datetime string, e.g. '2026-05-19T23:30:00Z'
    events: List[PlayEvent] = field(default_factory=list)

    def score_diff(self) -> int:
        return abs(self.home_score - self.away_score)

    def clock_display(self) -> str:
        """Convert 'PT04M21.00S' → '4:21'. Returns '' for empty/invalid."""
        if not self.clock:
            return ''
        m = re.match(r'PT(\d+)M([\d.]+)S', self.clock)
        if m:
            mins = int(m.group(1))
            secs = int(float(m.group(2)))
            return f'{mins}:{secs:02d}'
        return ''

    def status_label(self) -> str:
        if self.status == GameStatus.LIVE:
            clk = self.clock_display()
            return f'第{self.period}节 {clk}' if clk else f'第{self.period}节'
        elif self.status == GameStatus.UPCOMING:
            try:
                dt = datetime.fromisoformat(self.start_time_utc.replace('Z', '+00:00'))
                return dt.astimezone().strftime('%H:%M')
            except Exception:
                return 'TBD'
        else:
            return '已结束'
