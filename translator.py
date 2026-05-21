"""
translator.py — 百度翻译 API 集成

配置方法：在 ~/.nba_monitor_config.json 添加：
{
  "baidu_appid": "你的 APP ID",
  "baidu_key": "你的密钥"
}

免费申请：https://fanyi-api.baidu.com/  → 通用文本翻译 → 标准版（免费 1M字/月）
"""
import hashlib
import random
import requests
from typing import Optional

_BAIDU_URL = 'https://fanyi-api.baidu.com/api/trans/vip/translate'
_CACHE: dict = {}   # 简单内存缓存，避免重复请求


def translate_to_zh(text: str, appid: str, key: str) -> Optional[str]:
    """调用百度翻译 API 将英文翻译为中文，失败返回 None。"""
    if not text or not appid or not key:
        return None
    if text in _CACHE:
        return _CACHE[text]
    try:
        salt = str(random.randint(10000, 99999))
        sign_raw = appid + text + salt + key
        sign = hashlib.md5(sign_raw.encode()).hexdigest()
        params = {'q': text, 'from': 'en', 'to': 'zh', 'appid': appid, 'salt': salt, 'sign': sign}
        r = requests.get(_BAIDU_URL, params=params, timeout=5)
        result = r.json().get('trans_result', [{}])[0].get('dst', '')
        if result:
            _CACHE[text] = result
        return result or None
    except Exception:
        return None
