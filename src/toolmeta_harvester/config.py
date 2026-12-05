import os
from dataclasses import dataclass

from dynaconf import Dynaconf

config_file = os.getenv("TOOLMETA_HARVESTER_CONFIG")
secrets_file = os.getenv("TOOLMETA_HARVESTER_SECRETS")

settings_files = [path for path in (config_file, secrets_file) if path]

settings = Dynaconf(
    envvar_prefix="TOOLMETA_HARVESTER",
    settings_files=settings_files,
    environments=False,
    load_dotenv=False,
    merge_enabled=True,
)


@dataclass(frozen=True)
class DatabaseConfig:
    host: str
    port: int
    user: str
    password: str
    name: str


@dataclass(frozen=True)
class GitConfig:
    api_key: str | None = None


def load_git_config() -> GitConfig:
    return GitConfig(
        api_key=settings.get("github.api_key"),
    )


def embedding_api() -> str | None:
    return settings.get("egi.embedding_api")


def embedding_api_key() -> str | None:
    return settings.get("egi.embedding_api_key")


def llm_api() -> str | None:
    return settings.get("egi.llm_api")


def egi_llm_api_key() -> str | None:
    return settings.get("egi.llm_api_key")


def load_db_config() -> DatabaseConfig:
    db = settings.database
    return DatabaseConfig(
        host=db["host"],
        port=db["port"],
        user=db["user"],
        password=db["password"],
        name=db["name"],
    )
