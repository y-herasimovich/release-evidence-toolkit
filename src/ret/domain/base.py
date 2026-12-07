"""Strict shared models independent of parsers and execution."""

from pydantic import BaseModel, ConfigDict, Field


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Project(Model):
    name: str = Field(min_length=1, max_length=200)
    version: str = Field(min_length=1, max_length=200)
