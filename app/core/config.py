from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql://wallet:wallet@localhost:5432/wallet"

    class Config:
        env_file = ".env"


settings = Settings()
