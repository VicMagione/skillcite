import pytest

from app.config import Settings, load_dotenv


def test_defaults_match_readme():
    s = Settings.from_env({})
    assert s.tp1_url == "http://localhost:8001" and s.tp1_path == "/predict"
    assert s.tp2_url == "http://localhost:8002" and s.tp2_path == "/skills/recommend"
    assert s.timeout_seconds == 5.0 and s.use_mock_services is False
    assert s.min_confidence_threshold == 0.60 and s.min_margin_threshold == 0.15


def test_env_overrides_and_trailing_slash():
    s = Settings.from_env({"TP1_SERVICE_URL": "http://tp1:9000/", "TIMEOUT_SECONDS": "2.5",
                           "USE_MOCK_SERVICES": "TRUE", "SIMULATE_FAULT": "TP1_TIMEOUT"})
    assert s.tp1_url == "http://tp1:9000"
    assert s.timeout_seconds == 2.5 and s.use_mock_services is True
    assert s.simulate_fault == "TP1_TIMEOUT"


@pytest.mark.parametrize("env", [
    {"TIMEOUT_SECONDS": "0"}, {"TIMEOUT_SECONDS": "abc"},
    {"MIN_CONFIDENCE_THRESHOLD": "1.5"}, {"MIN_MARGIN_THRESHOLD": "-0.1"}, {"MAX_RETRIES": "-1"},
])
def test_invalid_values_rejected(env):
    with pytest.raises(ValueError):
        Settings.from_env(env)


def test_load_dotenv_parses_crlf_and_comments(tmp_path, monkeypatch):
    f = tmp_path / ".env"
    f.write_bytes(b"# comentario\r\nTP1_SERVICE_URL=http://x:1\r\n\r\nTIMEOUT_SECONDS=\"3\"\r\n")
    monkeypatch.delenv("TP1_SERVICE_URL", raising=False)
    monkeypatch.delenv("TIMEOUT_SECONDS", raising=False)
    loaded = load_dotenv(f)
    assert loaded == {"TP1_SERVICE_URL": "http://x:1", "TIMEOUT_SECONDS": "3"}
    assert Settings.from_env().timeout_seconds == 3.0


def test_missing_dotenv_is_ok(tmp_path):
    assert load_dotenv(tmp_path / "nao_existe.env") == {}
