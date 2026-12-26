import pytest


def test_production_secret_guard(monkeypatch):
    import api

    monkeypatch.setattr(api, "demo", False)
    monkeypatch.delenv("ADMIN_KEY", raising=False)
    with pytest.raises(RuntimeError, match="ADMIN_KEY"):
        api.config()
