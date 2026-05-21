"""
event_formatter.py — NBA 事件格式化工具

如果配置了百度翻译 API，会对本地翻译表无法识别的描述自动翻译。
配置方式：在 ~/.nba_monitor_config.json 添加 baidu_appid 和 baidu_key。
"""
import re
from player_names_zh import get_player_name_zh

# 百度翻译配置（由 app.py 启动时注入）
_BAIDU_APPID = ''
_BAIDU_KEY   = ''


def set_baidu_config(appid: str, key: str):
    global _BAIDU_APPID, _BAIDU_KEY
    _BAIDU_APPID = appid
    _BAIDU_KEY = key


def _has_english(text: str) -> bool:
    """判断结果是否还有明显残留英文（连续3+字母）"""
    return bool(re.search(r'[A-Za-z]{3,}', text))


def fmt_clock(clock: str) -> str:
    """'PT04M21.00S' → '4:21'"""
    m = re.match(r'PT(\d+)M([\d.]+)S', clock)
    if m:
        return f'{int(m.group(1))}:{int(float(m.group(2))):02d}'
    return '--:--'

# 动作类型 → 中文（需放在前面，优先匹配最长的）
_ACTION_DETAIL = [
    # ── 扣篮（从具体到通用）
    ('Alley Oop Slam Dunk',             '空接暴扣'),
    ('Alley Oop Dunk',                  '空接扣篮'),
    ('Alley Oop Layup',                 '空接上篮'),
    ('Reverse Slam Dunk',               '反身暴扣'),
    ('Putback Slam Dunk',               '补篮扣篮'),
    ('Driving Slam Dunk',               '持球强攻扣篮'),
    ('Driving Dunk',                    '持球扣篮'),
    ('Running Slam Dunk',               '行进间扣篮'),
    ('Slam Dunk',                       '暴力扣篮'),
    ('Running Dunk',                    '行进间扣篮'),
    ('Dunk',                            '扣篮'),
    # ── 跳投（从具体到通用）
    ('Step Back 3PT Jump Shot',         '后撤步三分命中'),
    ('Step Back Jump Shot',             '后撤步跳投'),
    ('Fadeaway 3PT Jump Shot',          '后仰三分命中'),
    ('Fadeaway Jump Shot',              '后仰跳投'),
    ('Turnaround Fadeaway Jump Shot',   '转身后仰跳投'),
    ('Turnaround Jump Shot',            '转身跳投'),
    ('Turnaround Hook Shot',            '转身勾手'),
    ('Turnaround Jumper',               '转身跳投'),
    ('Pullup 3PT Jump Shot',            '急停三分命中'),
    ('Pullup Jump Shot',                '急停跳投'),
    ('3PT Floating Jump Shot',          '三分抛投命中'),
    ('Floating Jump Shot',              '抛投'),
    ('Running Floating Jump Shot',      '行进间抛投'),
    ('Running Jump Shot',               '行进间跳投'),
    ('Running 3PT Jump Shot',           '行进间三分命中'),
    ('3PT Running Jump Shot',           '行进间三分命中'),
    ('3PT Jump Shot',                   '三分跳投命中'),
    ('2PT Jump Shot',                   '两分跳投命中'),
    ('Jump Shot',                       '跳投命中'),
    # 腾讯/部分 API 使用的格式
    ('pullup 3-point Shot',             '急停三分命中'),
    ('3-point Shot',                    '三分命中'),
    ('pullup Shot',                     '急停跳投命中'),
    ('layup Shot',                      '上篮命中'),
    ('dunk Shot',                       '扣篮'),
    # 特殊动作词
    ('Two-Handed Dunk',                 '双手扣篮'),
    ('Euro Step Layup',                 '欧步上篮'),
    ('Finger Roll',                     '手指拨投'),
    ('Turnaround Jumper',               '转身跳投'),
    ('Traveling',                       '走步'),
    # ── 勾手
    ('Running Hook Shot',               '行进间勾手'),
    ('Hook Bank Shot',                  '擦板勾手'),
    ('Hook Shot',                       '勾手投篮'),
    # ── 上篮（从具体到通用）
    ('Reverse Layup',                   '反手上篮'),
    ('Driving Floating Jump Shot',      '持球浮投'),
    ('Driving Floating Bank Jump Shot', '持球擦板浮投'),
    ('Driving Layup',                   '持球突破上篮'),
    ('Running Layup',                   '行进间上篮'),
    ('Running Reverse Layup',           '行进间反手上篮'),
    ('Finger Roll Layup',               '手指拨投'),
    ('Tip Layup',                       '补篮'),
    ('Putback Layup',                   '补篮'),
    ('Layup',                           '上篮'),
    # ── 篮板
    ('Offensive Rebound',               '进攻篮板'),
    ('Defensive Rebound',               '防守篮板'),
    ('Rebound',                         '篮板'),
    # ── 失误
    ('Bad Pass Turnover',               '传球失误'),
    ('Lost Ball Turnover',              '运球失误'),
    ('Out of Bounds Lost Ball Turnover','出界失误'),
    ('Out of Bounds Bad Pass Turnover', '出界传球失误'),
    ('Offensive Foul Turnover',         '进攻犯规失误'),
    ('Step Out of Bounds Turnover',     '出界失误'),
    ('3 Second Violation Turnover',     '3秒违例'),
    ('5 Second Violation',              '5秒违例'),
    ('Turnover',                        '失误'),
    # ── 助攻
    ('Assist',                          '助攻'),
    # ── 防守
    ('Block',                           '盖帽'),
    ('Steal',                           '抢断'),
    # ── 犯规
    ('Personal Take Foul',              '手犯规'),
    ('Blocking Foul',                   '阻挡犯规'),
    ('Personal Foul',                   '个人犯规'),
    ('Shooting Foul',                   '投篮犯规'),
    ('Loose Ball Foul',                 '争球犯规'),
    ('Flagrant Foul Type 1',            '2级恶意犯规'),
    ('Flagrant Foul Type 2',            '2级恶意犯规'),
    ('Flagrant Foul',                   '恶意犯规'),
    ('Technical Foul',                  '技术犯规'),
    ('Away From Play Foul',             '远端犯规'),
    # ── 罚球
    ('Free Throw 1 of 1',               '罚球'),
    ('Free Throw 1 of 2',               '第1罚'),
    ('Free Throw 2 of 2',               '第2罚'),
    ('Free Throw 1 of 3',               '第1罚'),
    ('Free Throw 2 of 3',               '第2罚'),
    ('Free Throw 3 of 3',               '第3罚'),
    ('Free Throw',                      '罚球'),
    # ── 其他
    ('Jump Ball',                       '争球'),
    ('Violation',                       '违例'),
    ('Timeout',                         '暂停'),
    ('Substitution',                    '换人'),
    ('Start of Period',                 '节开始'),
    ('End of Period',                   '节结束'),
]

# 清理残留英文修饰词
_RESIDUAL_WORDS = {
    'Running': '行进间',
    'Driving': '持球',
    'Putback': '补篮',
    'Reverse': '反身',
    'Bank': '擦板',
    'Floater': '浮投',
    'Jumper': '跳投',
    '3PT': '三分',
    '2PT': '两分',
    'PTS': '',
    'AST': '',
    'REB': '',
    'BLK': '',
    'STL': '',
}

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


# 缩写格式动作词映射（用于 MISS D.Harper 这类格式）
_ABBREV_ACTIONS = {
    r"3-point\s+Shot"        : "三分出手",
    r"pullup\s+3-point\s+Shot": "急停三分",
    r"pullup\s+Shot"         : "急停跳投",
    r"layup\s+Shot"          : "上篮",
    r"dunk\s+Shot"           : "扣篮",
    r"Hook\s+Shot"           : "勾手",
    r"Jump\s+Shot"           : "跳投",
    r"REBOUND"               : "篮板",
    r"TURNOVER"              : "失误",
    r"STEAL"                 : "抢断",
    r"BLOCK"                 : "盖帽",
    r"foul\s+FOUL"           : "犯规",
    r"offensive\s+foul"      : "进攻犯规",
    r"personal\s+foul"       : "个人犯规",
    r"shooting\s+foul"       : "投篮犯规",
    r"free\s+throw"          : "罚球",
    r"MISS"                  : "未中",
}


def _is_abbrev_format(description: str) -> bool:
    """判断是否为 NBA 缩写格式（如 MISS D. Harper 15' pullup Shot）"""
    return bool(re.match(r'^(MISS\s+)?[A-Z][a-z]?\.\s+\w', description))


def _get_player_by_lastname(lastname: str) -> str:
    """按姓氏查中文名（用于缩写格式 D. Harper → Harper → 哈珀）"""
    from player_names_zh import PLAYER_NAMES_ZH
    for full_name, zh in PLAYER_NAMES_ZH.items():
        if full_name.split()[-1].lower() == lastname.lower():
            return zh
    return lastname  # 找不到则返回原姓氏


def _format_abbrev(description: str) -> str:
    """处理 NBA 缩写格式事件"""
    text = description.strip()
    missed = text.startswith('MISS ')
    if missed:
        text = text[5:].strip()

    # 提取球员名（如 D. Harper 或 H. Barnes）
    m = re.match(r'^([A-Z][a-z]?\.\s+[\w-]+)\s*(.*)', text)
    if m:
        abbrev_name = m.group(1).strip()
        rest = m.group(2).strip()
        # 取姓氏查中文名
        lastname = abbrev_name.split()[-1]
        player_zh = _get_player_by_lastname(lastname)
    else:
        player_zh = ''
        rest = text

    # 提取得分
    pts_m = re.search(r'\((\d+)\s+PTS\)', rest, re.IGNORECASE)
    pts = f'（{pts_m.group(1)}分）' if pts_m else ''

    # 特殊组合：foul + TURNOVER
    if re.search(r'foul.*TURNOVER|TURNOVER.*foul', rest, re.IGNORECASE):
        foul_type = '进攻犯规' if re.search(r'offensive', rest, re.IGNORECASE) else '犯规'
        action_zh = foul_type + '失误'
    else:
        action_zh = ''
        for pattern, zh in _ABBREV_ACTIONS.items():
            if re.search(pattern, rest, re.IGNORECASE):
                action_zh = zh
                break

    # 判断命中/未中
    if re.search(r'Shot|Dunk|layup|Hook', rest, re.IGNORECASE) and action_zh:
        if missed:
            action_zh = action_zh + '未中'
        else:
            action_zh = action_zh + '命中'

    # 清理括号内容
    rest_clean = re.sub(r'\(.*?\)', '', rest).strip()
    dist_m = re.search(r"(\d+)'", rest_clean)
    dist = f"{dist_m.group(1)}尺" if dist_m else ''

    parts = [p for p in [player_zh, dist, action_zh, pts] if p]
    return ' '.join(parts)


def format_event_zh(description: str) -> str:
    """
    将 NBA API 描述转为中文。支持两种格式：
    标准格式：'Stephen Curry 3PT Jump Shot (32 PTS)'
    缩写格式：'MISS D. Harper 15' pullup Shot'
    """
    if not description:
        return ''

    # 缩写格式（如 G2/G3 季后赛部分球队使用）
    if _is_abbrev_format(description):
        result = _format_abbrev(description)
        if result:
            return result

    # 标准格式翻译
    player_zh, rest = _extract_player(description)
    rest = _translate_assist(rest)
    rest = _translate_action(rest)
    rest = _translate_stats(rest)

    rest = re.sub(r'\([A-Z]\d+\.[A-Z]\d+\)', '', rest)
    rest = re.sub(r'\([A-Za-z0-9 .]+\)', '', rest)
    for en_word, zh_word in _RESIDUAL_WORDS.items():
        rest = re.sub(r'\b' + en_word + r'\b', zh_word, rest)
    rest = re.sub(r'\s+', ' ', rest).strip()
    rest = re.sub(r'\b[A-Z][a-z]*(?:\s+[A-Z][a-z]*)*\b', '', rest)
    rest = re.sub(r'\s*-\s*', '', rest)   # 清理复合词（Two-Handed等）留下的孤立连字符
    rest = re.sub(r'\s+', ' ', rest).strip()

    result = f'{player_zh} {rest}'.strip()
    result = re.sub(r'\s+（', '（', result)
    result = re.sub(r'）\s+丨', '）丨', result)

    # 如果结果还有明显英文且配置了百度翻译，尝试翻译整段描述
    if _has_english(result) and _BAIDU_APPID and _BAIDU_KEY:
        from translator import translate_to_zh
        zh = translate_to_zh(description, _BAIDU_APPID, _BAIDU_KEY)
        if zh:
            return zh

    return result
