from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "KSEB Bulk Bill Downloader"
    app_env: str = "development"
    app_host: str = "127.0.0.1"
    app_port: int = 8000
    max_upload_size_mb: int = 5
    max_rows: int = 500
    request_timeout_seconds: int = 25
    retry_count: int = 2
    request_delay_seconds: float = 1.5
    job_ttl_hours: int = 6
    kseb_mode: str = "mock"
    kseb_billview_url: str = "https://old.kseb.in/billview/index.php"
    kseb_referer_url: str = "https://old.kseb.in/billview/index.php"
    kseb_user_agent: str = "Mozilla/5.0"
    kseb_tls_verify: bool = True
    retry_base_delay_seconds: float = 2.0
    cleanup_interval_minutes: int = 30


settings = Settings()
