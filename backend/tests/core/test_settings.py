from app.core.settings import Settings


def test_reads_values_from_environment(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.setenv("GOOGLE_APPLICATION_CREDENTIALS", "/keys/sa.json")
    monkeypatch.setenv("GROQ_API_KEY", "not-a-real-key")

    settings = Settings()

    assert settings.environment == "production"
    assert settings.google_application_credentials == "/keys/sa.json"
    assert settings.groq_api_key.get_secret_value() == "not-a-real-key"


def test_secret_is_hidden_when_printed(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "not-a-real-key")

    settings = Settings()

    assert "not-a-real-key" not in repr(settings)
    assert "not-a-real-key" not in str(settings.groq_api_key)


def test_defaults_when_environment_is_empty(monkeypatch):
    for name in ("ENVIRONMENT", "GOOGLE_APPLICATION_CREDENTIALS", "GROQ_API_KEY"):
        monkeypatch.delenv(name, raising=False)

    settings = Settings()

    assert settings.environment == "development"
    assert settings.google_application_credentials is None
    assert settings.groq_api_key is None


def test_does_not_read_env_files(monkeypatch, tmp_path):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    (tmp_path / ".env").write_text("GROQ_API_KEY=from-dot-env\n")
    (tmp_path / ".env.local").write_text("GROQ_API_KEY=from-dot-env-local\n")
    monkeypatch.chdir(tmp_path)

    assert Settings().groq_api_key is None
