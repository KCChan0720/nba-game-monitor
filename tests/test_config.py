import json, os, tempfile, pytest
import config as cfg

@pytest.fixture(autouse=True)
def tmp_config(tmp_path, monkeypatch):
    path = str(tmp_path / 'test_config.json')
    monkeypatch.setattr(cfg, 'CONFIG_PATH', path)
    yield path

def test_load_config_returns_defaults_when_missing():
    c = cfg.load_config()
    assert c['notifications_enabled'] is True
    assert c['highlights_cache'] == {}
    assert c['alan_url'] == ''

def test_save_and_reload():
    c = cfg.load_config()
    c['notifications_enabled'] = False
    c['highlights_cache']['abc123'] = 'https://example.com'
    cfg.save_config(c)
    reloaded = cfg.load_config()
    assert reloaded['notifications_enabled'] is False
    assert reloaded['highlights_cache']['abc123'] == 'https://example.com'

def test_load_config_tolerates_corrupt_file(tmp_path, monkeypatch):
    path = str(tmp_path / 'bad.json')
    monkeypatch.setattr(cfg, 'CONFIG_PATH', path)
    with open(path, 'w') as f:
        f.write('not json {{{')
    c = cfg.load_config()
    assert c['notifications_enabled'] is True
