from typing import Optional
import requests

_HEADERS = {'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)'}
_TIMEOUT = 8


def get_highlights_url(home_tricode: str, away_tricode: str) -> str:
    """Return Tencent NBA search URL for a game's highlights."""
    query = f'{away_tricode}+{home_tricode}'
    return f'https://nba.qq.com/search.html?query={query}+highlights'


def check_highlights_available(home_tricode: str, away_tricode: str) -> bool:
    """
    Check if Tencent NBA has highlights for this matchup.
    Returns True if a relevant page is found with team references.
    """
    url = get_highlights_url(home_tricode, away_tricode)
    try:
        resp = requests.get(url, headers=_HEADERS, timeout=_TIMEOUT)
        if resp.status_code != 200:
            return False
        text = resp.text.lower()
        return (home_tricode.lower() in text or away_tricode.lower() in text)
    except Exception:
        return False
