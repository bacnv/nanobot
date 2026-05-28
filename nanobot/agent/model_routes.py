"""Per-session model routing for Nanobot.

Routes are intentionally stored outside the main config so Telegram topic-level
choices can change at runtime without mutating global model/provider state.
"""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any


class ModelRouteStore:
    """Small JSON-backed route store.

    Schema:
    {
      "sessions": {"<session_key>": "<preset>"},
      "cron": {"<job_id>": "<preset>"}
    }
    """

    def __init__(self, path: Path | str | None = None):
        self.path = Path(path).expanduser() if path is not None else Path(os.environ.get("NANOBOT_MODEL_ROUTES", "~/.nanobot/model_routes.json")).expanduser()
        self._data: dict[str, dict[str, str]] = {"sessions": {}, "cron": {}}
        self.load()

    def load(self) -> None:
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            raw = {}
        except Exception:
            raw = {}
        self._data = {
            "sessions": self._clean_map(raw.get("sessions", {})),
            "cron": self._clean_map(raw.get("cron", {})),
        }

    @staticmethod
    def _clean_map(value: Any) -> dict[str, str]:
        if not isinstance(value, dict):
            return {}
        return {
            str(k): str(v)
            for k, v in value.items()
            if isinstance(k, str) and isinstance(v, str) and k and v
        }

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp_name = tempfile.mkstemp(prefix=self.path.name + ".", dir=str(self.path.parent))
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(self._data, f, ensure_ascii=False, indent=2, sort_keys=True)
                f.write("\n")
            os.replace(tmp_name, self.path)
        finally:
            if os.path.exists(tmp_name):
                os.unlink(tmp_name)

    def get_session(self, session_key: str | None) -> str | None:
        self.load()
        if not session_key:
            return None
        return self._data["sessions"].get(session_key)

    def set_session(self, session_key: str, preset: str) -> None:
        self.load()
        self._data["sessions"][session_key] = preset
        self.save()

    def clear_session(self, session_key: str) -> bool:
        self.load()
        existed = session_key in self._data["sessions"]
        self._data["sessions"].pop(session_key, None)
        if existed:
            self.save()
        return existed

    def sessions(self) -> dict[str, str]:
        self.load()
        return dict(self._data["sessions"])

    def get_cron(self, job_id: str | None) -> str | None:
        self.load()
        if not job_id:
            return None
        return self._data["cron"].get(job_id)

    def set_cron(self, job_id: str, preset: str) -> None:
        self.load()
        self._data["cron"][job_id] = preset
        self.save()

    def clear_cron(self, job_id: str) -> bool:
        self.load()
        existed = job_id in self._data["cron"]
        self._data["cron"].pop(job_id, None)
        if existed:
            self.save()
        return existed

    def cron(self) -> dict[str, str]:
        self.load()
        return dict(self._data["cron"])
