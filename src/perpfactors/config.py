"""Paths and settings. Everything configurable comes from the environment."""

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


@dataclass(frozen=True)
class Paths:
    root: Path

    @property
    def raw(self) -> Path:
        return self.root / "raw"

    @property
    def panel(self) -> Path:
        return self.root / "panel.parquet"

    @property
    def universe(self) -> Path:
        return self.root / "universe.parquet"


def load_paths() -> Paths:
    load_dotenv()
    return Paths(root=Path(os.environ.get("PERP_DATA_DIR", "data")))
