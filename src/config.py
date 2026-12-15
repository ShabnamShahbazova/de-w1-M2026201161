"""Ümumi konfiqurasiya — bütün skriptlər ID-ni buradan götürür."""
from __future__ import annotations

import os
from pathlib import Path

# ---------------------------------------------------------------- tələbə
STUDENT_ID_ENV = "STUDENT_ID"
DEFAULT_ID = "2026201161"
STUDENT_NAME = "Şəbnəm Şahbazova"
STUDENT_GROUP = "656TR1"


def student_id() -> int:
    raw = os.getenv(STUDENT_ID_ENV, DEFAULT_ID)
    return int(raw.lstrip("M"))


def sid_str() -> str:
    return str(student_id())


# ---------------------------------------------------------------- yollar
ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OUT = ROOT / "out"
SHOTS = ROOT / "screenshots"

for _p in (DATA, OUT, SHOTS):
    _p.mkdir(parents=True, exist_ok=True)


def csv_path() -> Path:
    """Xam data faylı (git-ə düşmür)."""
    return DATA / f"sales_{sid_str()}.csv"


def out_path(name: str) -> Path:
    return OUT / name
