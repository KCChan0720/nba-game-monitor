from unittest.mock import patch, MagicMock
import highlights


def test_get_highlights_url_returns_tencent_search_url():
    url = highlights.get_highlights_url('LAL', 'GSW')
    assert 'nba.qq.com' in url
    assert 'LAL' in url or 'GSW' in url


def test_check_highlights_available_returns_true_on_200_with_video(monkeypatch):
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.text = '<html><div class="highlight-video">LAL vs GSW Highlights</div></html>'
    monkeypatch.setattr('highlights.requests.get', lambda *a, **kw: mock_resp)
    assert highlights.check_highlights_available('LAL', 'GSW') is True


def test_check_highlights_available_returns_false_on_404(monkeypatch):
    mock_resp = MagicMock()
    mock_resp.status_code = 404
    monkeypatch.setattr('highlights.requests.get', lambda *a, **kw: mock_resp)
    assert highlights.check_highlights_available('LAL', 'GSW') is False


def test_check_highlights_available_returns_false_on_exception(monkeypatch):
    def raise_exc(*a, **kw):
        raise Exception('network error')
    monkeypatch.setattr('highlights.requests.get', raise_exc)
    assert highlights.check_highlights_available('LAL', 'GSW') is False
