"""Bounded, explicit text encodings for retained command output."""

from typing import Literal

OutputEncoding = Literal[
    "utf-8",
    "utf-16",
    "utf-16-le",
    "utf-16-be",
    "utf-32",
    "utf-32-le",
    "utf-32-be",
    "ascii",
    "latin-1",
    "cp1250",
    "cp1251",
    "cp1252",
    "cp437",
    "cp850",
    "cp852",
    "cp866",
]
