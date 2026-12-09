"""Subtract filament from the loaded spool when an OctoPrint printer finishes a print.

Same idea as the PrusaLink tracker (prusalink_usage.py), for the printers of Home Assistant's
own OctoPrint integration:
  * a print starts      -> find the file on OctoPrint and read the slicer's "filament used [g]"
                           comment from it (OctoPrint's own length estimate is the fallback)
  * the print finishes  -> subtract it from the spool loaded in that printer
  * cancelled           -> subtract the share that was printed (OctoPrint goes back to
                           "operational" after both, so the progress tells them apart)
Needs the file to be on OctoPrint's own storage (uploaded to OctoPrint), not on the printer's SD card.
"""

from __future__ import annotations

from typing import Any
from urllib.parse import quote

import httpx
from homeassistant.helpers.httpx_client import get_async_client

from .prusalink_usage import PrusaLinkTracker
from .printfile import PrintFileError, read_estimate_from

OCTOPRINT = "octoprint"
STATE_PREFIX = "Current State-"
PROGRESS_PREFIX = "Job Percentage-"


class _ApiKey(httpx.Auth):
    """Sends OctoPrint's API key with every request."""

    def __init__(self, key: str) -> None:
        self.key = key

    def auth_flow(self, request: httpx.Request):  # type: ignore[no-untyped-def]
        request.headers["X-Api-Key"] = self.key
        yield request


class OctoPrintTracker(PrusaLinkTracker):
    """Follows prints on the printers of Home Assistant's OctoPrint integration."""

    PLATFORM = OCTOPRINT
    PRINTING = frozenset({"printing"})
    BUSY = frozenset({"printing", "pausing", "paused", "resuming", "cancelling", "finishing"})
    ENDED = frozenset({"operational", "error", "offline", "offline_after_error"})

    def _entry_ids(self) -> list[str]:
        return [e.entry_id for e in self.hass.config_entries.async_entries(OCTOPRINT)]

    @staticmethod
    def _is_state(unique_id: str) -> bool:
        return unique_id.startswith(STATE_PREFIX)

    @staticmethod
    def _is_progress(unique_id: str) -> bool:
        return unique_id.startswith(PROGRESS_PREFIX)

    @staticmethod
    def _is_material(unique_id: str) -> bool:
        return False  # OctoPrint has no material sensor

    @staticmethod
    def _is_full(state: str, progress: float) -> bool:
        # OctoPrint is "operational" after a finished print and after a cancelled one
        return progress >= 99

    # ---- talking to OctoPrint ----------------------------------------------------

    def _connection(self, entry_id: str) -> tuple[Any, str, _ApiKey]:
        entry = self.hass.config_entries.async_get_entry(entry_id)
        if entry is None:
            raise RuntimeError("OctoPrint entry not found")
        d = entry.data
        path = str(d.get("path") or "/").strip("/")
        base = f"{'https' if d.get('ssl') else 'http'}://{d['host']}:{d.get('port', 80)}" + (f"/{path}" if path else "")
        client = get_async_client(self.hass, verify_ssl=bool(d.get("verify_ssl", True)))
        return client, base, _ApiKey(str(d["api_key"]))

    async def _api_job(self, entry_id: str) -> dict[str, Any]:
        client, base, auth = self._connection(entry_id)
        response = await client.get(f"{base}/api/job", auth=auth, timeout=15)
        if response.status_code in (401, 403):
            raise PrintFileError("OctoPrint refused the API key")
        response.raise_for_status()
        data = response.json()
        return data if isinstance(data, dict) else {}

    async def _read_job(self, entry_id: str, record: dict[str, Any]) -> dict[str, Any] | None:
        data = await self._api_job(entry_id)
        job = data.get("job") or {}
        file = job.get("file") or {}
        name = file.get("name") or file.get("display")
        if not name:
            return None
        if file.get("origin") not in (None, "local"):
            raise PrintFileError("the file is on the printer's SD card, not on OctoPrint, so its numbers cannot be read")
        progress = (data.get("progress") or {}).get("completion")
        return {
            # OctoPrint has no job number: the start time keeps two prints of the same file apart
            "id": record.get("started", ""),
            "name": file.get("display") or name,
            "progress": float(progress or 0),
            "refs": [file.get("path") or name],
            "meta": {},  # the file is read first; OctoPrint's own length is the fallback in _read_meta
        }

    async def _read_meta(self, entry_id: str, refs: list[str]) -> dict[str, Any]:
        client, base, auth = self._connection(entry_id)
        try:
            return await read_estimate_from(
                client, [f"{base}/downloads/files/local/{quote(p, safe='/')}" for p in refs], auth, base
            )
        except Exception as file_error:
            # the file could not be read: OctoPrint's own length estimate (from its G-code analysis)
            try:
                tools = ((await self._api_job(entry_id)).get("job") or {}).get("filament") or {}
                mm = sum(float(t.get("length") or 0) for t in tools.values() if isinstance(t, dict))
            except Exception:  # noqa: BLE001
                mm = 0.0
            if mm > 0:
                return {"filament_used_mm": mm}
            raise file_error
