"""
highlights.py — 通过腾讯体育 matchVideoRelated 接口检测集锦是否上线。
"""
from typing import Optional
import requests

_HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)',
    'Referer': 'https://m.sports.qq.com/',
}
_TIMEOUT = 8


def _tencent_mid(game_id: str) -> str:
    """NBA game_id → Tencent mid
    NBA CDN 格式: '0042500301'      → '100000:10042500301'
    Tencent 格式: '100000:10042500301' → 原样返回
    """
    if game_id.startswith('100000:'):
        return game_id
    return f'100000:1{game_id}'


def check_highlights_available(game_id: str) -> Optional[str]:
    """检测腾讯 NBA 是否有该场比赛的集锦。有则返回播放 URL，无则返回 None。"""
    mid = _tencent_mid(game_id)
    try:
        r = requests.get(
            f'https://app.sports.qq.com/match/matchVideoRelated?mid={mid}&form=h5',
            headers=_HEADERS,
            timeout=_TIMEOUT,
        )
        if r.status_code != 200:
            return None
        for section in r.json().get('data', {}).get('replay', []):
            for video in section.get('list', []):
                if video.get('cateDesc') in ('集锦', '全场集锦'):
                    url = video.get('playUrl', '')
                    return url if url else None
    except Exception:
        pass
    return None
