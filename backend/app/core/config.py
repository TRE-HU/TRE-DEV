"""Application settings driven by environment variables (12-factor, no secrets in git)."""

from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

DEFAULT_DEV_JWT_SECRET = "tre-local-dev-jwt-secret-key-do-not-use-in-prod-32b"

# Draft data-use terms shown before a researcher first uses an approved dataset. Change the version
# whenever the text changes, so everyone accepts the new terms.
DEFAULT_DATA_USE_TERMS = (
    "1. I will use this data only for the purpose and benefit stated in my project's approved access request.\n"
    "2. I will not try to identify, contact or re-identify any person in the data, or link it with other data "
    "to do so.\n"
    "3. I will keep the data inside the TRE and take results out only through an approved download or "
    "airlock export.\n"
    "4. I will not share the data, my access or my sign-in with anyone outside the approved project.\n"
    "5. I will report any suspected breach, or any identifying information I find, to the data custodian "
    "straight away.\n"
    "6. I understand that my activity is logged and that my access can be revoked."
)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="TRE_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    environment: str = "dev"
    app_title: str = "Global Health TRE — Backend API"
    app_version: str = "0.1.0"
    git_sha: str = "local-dev"
    enable_docs: bool | None = None

    # Database (SQLite locally when Docker/Postgres isn't present; PostgreSQL in Docker/AWS)
    database_url: str = "sqlite:///./tre_local.db"

    # Soft-WORM Object Storage (empty endpoint = Amazon S3 with IAM role; set URL for MinIO)
    storage_backend: Literal["local", "s3", "memory"] = "local"
    local_storage_dir: str = "./.tre_vault"
    s3_endpoint_url: str = ""
    s3_bucket: str = "ghtre-vault"
    s3_access_key: str = ""
    s3_secret_key: str = ""
    s3_region: str = "us-east-1"
    s3_force_path_style: bool = True

    # Identity Provider / OIDC
    auth_mode: Literal["dev_stub", "oidc_jwks"] = "dev_stub"
    jwt_secret: str = DEFAULT_DEV_JWT_SECRET

    # Data-use agreement: off until the frontend shows the terms; then set TRE_REQUIRE_DATA_USE_AGREEMENT=true
    require_data_use_agreement: bool = False
    data_use_terms_version: str = "2026-12"
    data_use_terms_text: str = DEFAULT_DATA_USE_TERMS
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 120
    oidc_issuer: str = ""
    oidc_audience: str = "tre-api"
    oidc_jwks_url: str = ""
    oidc_token_url: str = ""
    oidc_client_id: str = ""
    oidc_client_secret: str = ""
    oidc_redirect_uri: str = ""

    # Cookie CSRF protection & account verification
    csrf_cookie_name: str = "tre_csrf"
    enforce_csrf_token: bool = False
    verification_token_expire_hours: int = 24

    # Optional built React SPA directory (set in full-stack Docker/AWS deployments)
    frontend_dist_dir: str = ""

    # Operational limits & privacy controls (Safe Outputs + OWASP A10 / API4)
    max_upload_bytes: int = 10 * 1024 * 1024  # 10 MB
    max_explore_rows: int = 500
    default_min_cohort_size: int = 1
    translation_api_url: str = "https://api.mymemory.translated.net/get"
    rate_limit_enabled: bool = True
    rate_limit_window_seconds: int = 60
    rate_limit_max_requests: int = 30
    cors_origins: str = "http://localhost:3000,http://localhost:5173,http://127.0.0.1:5500,http://127.0.0.1:8080"

    # Async notification webhook (optional; never blocks HTTP decision responses)
    notification_webhook_url: str = ""
    require_https_externals: bool = False

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def docs_enabled(self) -> bool:
        if self.enable_docs is not None:
            return self.enable_docs
        return self.environment.strip().lower() != "prod"


@lru_cache
def get_settings() -> Settings:
    return Settings()
