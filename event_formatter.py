"""
event_formatter.py — 将 NBA 官方 play-by-play 描述翻译为中文
"""
import re
from player_names_zh import get_player_name_zh

# 动作类型 → 中文（需放在前面，优先匹配最长的）
_ACTION_DETAIL = [
    # 投篮类型
    ('Alley Oop Dunk',          '空接扣篮'),
    ('Alley Oop Layup',         '空接上篮'),
    ('Reverse Slam Dunk',       '反身暴扣'),
    ('Slam Dunk',               '暴力扣篮'),
    ('Putback Slam Dunk',       '补篮扣篮'),
    ('Driving Slam Dunk',       '持球扣篮'),
    ('Dunk',                    '扣篮'),
    ('Step Back Jump Shot',     '后撤步跳投'),
    ('Fadeaway Jump Shot',      '后仰跳投'),
    ('Turnaround Jump Shot',    '转身跳投'),
    ('Pullup Jump Shot',        '急停跳投'),
    ('Floating Jump Shot',      '抛投'),
    ('Running Floating Jump Shot', '行进间抛投'),
    ('Hook Shot',               '勾手投篮'),
    ('Tip Layup',               '补篮'),
    ('Reverse Layup',           '反手上篮'),
    ('Driving Layup',           '持球突破上篮'),
    ('Running Layup',           '行进间上篮'),
    ('Finger Roll Layup',       '手指拨投'),
    ('Layup',                   '上篮'),
    ('3PT Jump Shot',           '三分跳投命中'),
    ('3PT Running Jump Shot',   '行进间三分命中'),
    ('2PT Jump Shot',           '两分跳投命中'),
    ('Jump Shot',               '跳投命中'),
    # 未命中
    ('Missed 3PT',              '三分未中'),
    ('Missed 2PT',              '两分未中'),
    ('Missed',                  '投篮未中'),
    # 篮板
    ('Offensive Rebound',       '进攻篮板'),
    ('Defensive Rebound',       '防守篮板'),
    ('Rebound',                 '篮板'),
    # 失误
    ('Bad Pass Turnover',       '传球失误'),
    ('Lost Ball Turnover',      '运球失误'),
    ('Out of Bounds Lost Ball Turnover', '出界失误'),
    ('Offensive Foul Turnover', '进攻犯规失误'),
    ('Turnover',                '失误'),
    # 助攻
    ('Assist',                  '助攻'),
    # 防守
    ('Block',                   '盖帽'),
    ('Steal',                   '抢断'),
    # 犯规
    ('Personal Foul',           '个人犯规'),
    ('Loose Ball Foul',         '争球犯规'),
    ('Shooting Foul',           '投篮犯规'),
    ('Flagrant Foul',           '恶意犯规'),
    ('Technical Foul',          '技术犯规'),
    # 罚球
    ('Free Throw 1 of 1',       '罚球（1投1中）'),
    ('Free Throw 1 of 2',       '罚球第1球'),
    ('Free Throw 2 of 2',       '罚球第2球'),
    ('Free Throw 1 of 3',       '罚球第1球'),
    ('Free Throw 2 of 3',       '罚球第2球'),
    ('Free Throw 3 of 3',       '罚球第3球'),
    ('Free Throw',              '罚球'),
    # 其他
    ('Jump Ball',               '争球'),
    ('Violation',               '违例'),
    ('Timeout',                 '暂停'),
    ('Substitution',            '换人'),
    ('Start of Period',         '节开始'),
    ('End of Period',           '节结束'),
]

_STAT_SUFFIXES = [
    (r'\((\d+) PTS\)',   lambda m: f'（全场{m.group(1)}分）'),
    (r'\((\d+) REB\)',   lambda m: f'（{m.group(1)}篮板）'),
    (r'\((\d+) AST\)',   lambda m: f'（{m.group(1)}助攻）'),
    (r'\((\d+) BLK\)',   lambda m: f'（{m.group(1)}盖帽）'),
    (r'\((\d+) STL\)',   lambda m: f'（{m.group(1)}抢断）'),
]


def _extract_player(raw: str) -> tuple[str, str]:
    """返回 (中文名, 剩余描述)"""
    parts = raw.strip().split()
    if len(parts) >= 2:
        full = f'{parts[0]} {parts[1]}'
        remaining = raw[len(parts[0]) + len(parts[1]) + 2:].strip()
        return get_player_name_zh(full), remaining
    return raw, ''


def _translate_action(text: str) -> str:
    missed = 'Missed' in text
    if missed:
        text = text.replace('Missed', '').strip()
    for en, zh in _ACTION_DETAIL:
        if en in text:
            # 命中动作 + 未命中标记
            zh_action = zh.replace('命中', '') if missed else zh
            text = text.replace(en, zh_action + ('未中' if missed else ''), 1)
            break
    return text


def _translate_stats(text: str) -> str:
    for pattern, replacer in _STAT_SUFFIXES:
        text = re.sub(pattern, replacer, text)
    return text


def _translate_assist(text: str) -> str:
    """'(Draymond Green 8 AST)' → '丨格林 8助攻'"""
    m = re.search(r'\(([A-Z][a-z]+ [A-Z][a-z]+) (\d+) AST\)', text)
    if m:
        player_zh = get_player_name_zh(m.group(1))
        text = re.sub(r'\([A-Z][a-z]+ [A-Z][a-z]+ \d+ AST\)', f' 丨{player_zh} {m.group(2)}助攻', text)
    return text


def format_event_zh(description: str) -> str:
    """
    将 NBA API 描述转为中文。
    例：'Stephen Curry 3PT Jump Shot (32 PTS) (Draymond Green 8 AST)'
    →  '库里 三分跳投命中（全场32分）丨格林 8助攻'
    """
    if not description:
        return ''

    player_zh, rest = _extract_player(description)
    rest = _translate_assist(rest)
    rest = _translate_action(rest)
    rest = _translate_stats(rest)

    # 去除多余空格和剩余英文括号
    rest = re.sub(r'\([A-Za-z0-9 .]+\)', '', rest).strip()
    rest = re.sub(r'\s+', ' ', rest).strip()

    return f'{player_zh} {rest}'.strip()
