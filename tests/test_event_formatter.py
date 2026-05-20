from event_formatter import format_event_zh, fmt_clock


# ── fmt_clock ─────────────────────────────────────────────────────────────────

def test_fmt_clock_normal():
    assert fmt_clock('PT04M21.00S') == '4:21'

def test_fmt_clock_zero_seconds():
    assert fmt_clock('PT12M00.00S') == '12:00'

def test_fmt_clock_single_digit_minute():
    assert fmt_clock('PT02M05.00S') == '2:05'

def test_fmt_clock_invalid():
    assert fmt_clock('') == '--:--'
    assert fmt_clock('INVALID') == '--:--'


# ── format_event_zh ───────────────────────────────────────────────────────────

def test_three_pointer_with_assist():
    result = format_event_zh('Stephen Curry 3PT Jump Shot (32 PTS) (Draymond Green 8 AST)')
    assert '库里' in result
    assert '三分' in result
    assert '32分' in result
    assert '格林' in result
    assert '8助攻' in result

def test_driving_layup():
    result = format_event_zh('LeBron James Driving Layup (28 PTS)')
    assert '詹姆斯' in result
    assert '上篮' in result
    assert '28分' in result

def test_defensive_rebound():
    result = format_event_zh('Anthony Davis Defensive Rebound (11 REB)')
    assert '戴维斯' in result
    assert '防守篮板' in result
    assert '11篮板' in result

def test_missed_shot():
    result = format_event_zh('Jayson Tatum Missed 3PT Step Back Jump Shot')
    assert '塔图姆' in result
    assert '未中' in result
    # 没有英文残留
    import re
    has_upper_english = bool(re.search(r'\b[A-Z][a-z]+\b', result))
    assert not has_upper_english, f'残留英文: {result}'

def test_slam_dunk():
    result = format_event_zh('Giannis Antetokounmpo Slam Dunk (30 PTS)')
    assert '字母哥' in result
    assert '扣篮' in result

def test_free_throw():
    result = format_event_zh('Jimmy Butler Free Throw 2 of 2 (16 PTS)')
    assert '巴特勒' in result
    assert '第2罚' in result   # Free Throw 2 of 2 → 第2罚
    assert '16分' in result

def test_free_throw_single():
    result = format_event_zh('LeBron James Free Throw 1 of 1 (28 PTS)')
    assert '詹姆斯' in result
    assert '罚球' in result

def test_bad_pass_turnover():
    result = format_event_zh('Draymond Green Bad Pass Turnover (P3.T9)')
    assert '格林' in result
    assert '传球失误' in result
    # 技术标记 P3.T9 应被清除
    assert 'P3' not in result
    assert 'T9' not in result

def test_block():
    result = format_event_zh('Bam Adebayo Block (5 BLK)')
    assert '阿德巴约' in result
    assert '盖帽' in result

def test_alley_oop():
    result = format_event_zh('Jaylen Brown Alley Oop Dunk (22 PTS) (Jayson Tatum 9 AST)')
    assert '布朗' in result
    assert '空接' in result
    assert '塔图姆' in result
    assert '9助攻' in result

def test_unknown_player_falls_back_to_abbrev():
    result = format_event_zh('Unknown Player Jump Shot (10 PTS)')
    # 未知球员应有缩写
    assert result  # 不为空
    assert '10分' in result

def test_empty_description():
    assert format_event_zh('') == ''
