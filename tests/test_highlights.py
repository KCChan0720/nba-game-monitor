from unittest.mock import MagicMock
import highlights


def test_tencent_mid_from_nba_id():
    assert highlights._tencent_mid('0042500301') == '100000:10042500301'


def test_tencent_mid_already_tencent():
    assert highlights._tencent_mid('100000:10042500301') == '100000:10042500301'


def test_check_highlights_returns_url_on_match(monkeypatch):
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {
        'data': {
            'replay': [{
                'list': [{
                    'cateDesc': '集锦',
                    'playUrl': 'https://v.qq.com/x/page/abc123.html',
                }]
            }]
        }
    }
    monkeypatch.setattr('highlights.requests.get', lambda *a, **kw: mock_resp)
    result = highlights.check_highlights_available('0042500301')
    assert result == 'https://v.qq.com/x/page/abc123.html'


def test_check_highlights_returns_none_on_404(monkeypatch):
    mock_resp = MagicMock()
    mock_resp.status_code = 404
    monkeypatch.setattr('highlights.requests.get', lambda *a, **kw: mock_resp)
    assert highlights.check_highlights_available('0042500301') is None


def test_check_highlights_returns_none_on_exception(monkeypatch):
    def raise_exc(*a, **kw):
        raise Exception('network error')
    monkeypatch.setattr('highlights.requests.get', raise_exc)
    assert highlights.check_highlights_available('0042500301') is None


def test_check_highlights_returns_none_when_no_replay(monkeypatch):
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {'data': {'replay': []}}
    monkeypatch.setattr('highlights.requests.get', lambda *a, **kw: mock_resp)
    assert highlights.check_highlights_available('0042500301') is None
