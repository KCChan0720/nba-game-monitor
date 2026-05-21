import json
import os
from typing import Any

CONFIG_PATH = os.path.expanduser('~/.nba_monitor_config.json')

_DEFAULTS: dict = {
    'notifications_enabled': True,
    'highlights_cache': {},
    'alan_url': '',     # 直播网站链接
    'baidu_appid': '',  # 百度翻译 APP ID（可选，用于自动翻译未识别的事件描述）
    'baidu_key': '',    # 百度翻译密钥
}


def load_config() -> dict:
    if not os.path.exists(CONFIG_PATH):
        return _DEFAULTS.copy()
    try:
        with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
            data = json.load(f)
        merged = _DEFAULTS.copy()
        merged.update(data)
        return merged
    except (json.JSONDecodeError, OSError):
        return _DEFAULTS.copy()


def save_config(config: dict) -> None:
    with open(CONFIG_PATH, 'w', encoding='utf-8') as f:
        json.dump(config, f, indent=2, ensure_ascii=False)
