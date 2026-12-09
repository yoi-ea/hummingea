"""2-way JSON file bridge between HummingEA dashboard and MetaTrader 5 EAs."""

from __future__ import annotations

import json
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

ALLOWED_ACTIONS = frozenset({"PING", "PAUSE", "RESUME", "CONTINUE_TRADE", "CLOSE_ONLY"})
_EA_ID_PATTERN = re.compile(r"^[a-zA-Z0-9_-]{2,48}$")


class MT5FileBridge:
    """Reads/writes portable JSON command & ACK files in MT5 FILE_COMMON (or local sandbox)."""

    def __init__(self, common_dir: Path) -> None:
        self.common_dir = common_dir
        self.common_dir.mkdir(parents=True, exist_ok=True)
        self.commands_file = self.common_dir / "hummingea_commands.json"

    def send_command(
        self,
        ea_id: str,
        action: str,
        note: str = "",
        daily_profit_cap_usd: float | None = None,
    ) -> dict[str, Any]:
        """Write a command entry for an MT5 EA to consume and acknowledge."""
        clean_ea = ea_id.strip()
        if not _EA_ID_PATTERN.match(clean_ea):
            raise ValueError("ea_id must be 2-48 alphanumeric, underscore, or hyphen characters")

        clean_action = action.strip().upper()
        if clean_action not in ALLOWED_ACTIONS:
            raise ValueError(f"Unsupported action '{action}'. Allowed: {sorted(ALLOWED_ACTIONS)}")

        existing = self._read_json(self.commands_file)
        commands = existing.get("commands", {}) if isinstance(existing, dict) else {}
        if not isinstance(commands, dict):
            commands = {}

        now = datetime.now(UTC).isoformat()
        cmd_payload: dict[str, Any] = {
            "ea_id": clean_ea,
            "action": clean_action,
            "issued_at_utc": now,
            "status": "PENDING_EA_ACK",
            "note": note.strip(),
        }
        if daily_profit_cap_usd is not None:
            cmd_payload["daily_profit_cap_usd"] = round(float(daily_profit_cap_usd), 2)

        commands[clean_ea] = cmd_payload
        document = {
            "schema_version": "1.0",
            "updated_at_utc": now,
            "commands": commands,
        }
        self._atomic_write_json(self.commands_file, document)
        return cmd_payload

    def get_status(self) -> dict[str, Any]:
        """Return current queued commands and all discovered EA ACK files."""
        commands_doc = self._read_json(self.commands_file)
        commands = commands_doc.get("commands", {}) if isinstance(commands_doc, dict) else {}

        acks: list[dict[str, Any]] = []
        for ack_path in sorted(self.common_dir.glob("hummingea_ea_ack_*.json")):
            parsed = self._read_json(ack_path)
            if isinstance(parsed, dict):
                acks.append(
                    {
                        "file": ack_path.name,
                        **parsed,
                    }
                )

        return {
            "common_dir": str(self.common_dir),
            "commands_file": str(self.commands_file),
            "commands": commands,
            "ea_acks": acks,
        }

    def write_demo_ack(self, ea_id: str, action: str = "RESUME") -> dict[str, Any]:
        """Helper for local testing/simulation when MT5 is not attached yet."""
        clean_ea = ea_id.strip()
        if not _EA_ID_PATTERN.match(clean_ea):
            raise ValueError("Invalid ea_id")
        now = datetime.now(UTC).isoformat()
        ack = {
            "ea_id": clean_ea,
            "acknowledged_action": action.upper(),
            "state": "CONNECTED_SIMULATED",
            "acked_at_utc": now,
            "daily_realized_pnl_usd": 0.0,
        }
        ack_path = self.common_dir / f"hummingea_ea_ack_{clean_ea}.json"
        self._atomic_write_json(ack_path, ack)
        return ack

    @staticmethod
    def _read_json(path: Path) -> dict[str, Any]:
        if not path.exists():
            return {}
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
        except Exception:
            return {}

    @staticmethod
    def _atomic_write_json(path: Path, data: dict[str, Any]) -> None:
        tmp = path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
        tmp.replace(path)
