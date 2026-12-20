from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):

    rotacerta_login: str
    rotacerta_senha: str
    rotacerta_base_url: str

    postgres_db: str
    postgres_user: str
    postgres_password: str

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8"
    )


settings = Settings()
