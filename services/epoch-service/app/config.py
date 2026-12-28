"""Loads and validates the YAML configuration file."""

from pathlib import Path
from typing import Annotated, Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field

UrlPath = Annotated[str, Field(pattern=r"^/")]


class StrictModel(BaseModel):
    # Reject unknown keys, so a typo in the config file fails at startup.
    model_config = ConfigDict(extra="forbid")


class ServerConfig(StrictModel):
    host: str = "0.0.0.0"
    port: int = Field(default=8081, ge=1, le=65535)


class EndpointsConfig(StrictModel):
    epoch: UrlPath = "/epoch"
    health: UrlPath = "/health"


class Config(StrictModel):
    server: ServerConfig = ServerConfig()
    endpoints: EndpointsConfig = EndpointsConfig()
    log_level: Literal["debug", "info", "warning", "error"] = "info"


def load_config(path: str | Path) -> Config:
    return Config.model_validate(yaml.safe_load(Path(path).read_text()) or {})
