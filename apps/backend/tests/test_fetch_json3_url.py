from english_learning_api.infra.ytdlp.ytdlp_download import fetch_json3_url


def test_fetch_json3_url_retries_then_ok(monkeypatch) -> None:
    calls = {"n": 0}

    class FakeResponse:
        def __init__(self, status_code: int, text: str = "") -> None:
            self.status_code = status_code
            self.ok = status_code < 400
            self.text = text

    def fake_get(url, headers=None, timeout=None):
        calls["n"] += 1
        if calls["n"] < 2:
            return FakeResponse(429)
        return FakeResponse(200, '{"events":[]}')

    monkeypatch.setattr(
        "english_learning_api.infra.ytdlp.ytdlp_download.requests.get",
        fake_get,
    )
    monkeypatch.setattr(
        "english_learning_api.infra.ytdlp.ytdlp_download.time.sleep",
        lambda _s: None,
    )
    assert fetch_json3_url("https://example.com/json3") == '{"events":[]}'
    assert calls["n"] == 2
