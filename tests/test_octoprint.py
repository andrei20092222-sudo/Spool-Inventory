"""Automatic subtraction from OctoPrint prints, and one loaded spool per printer."""

from unittest.mock import patch

import httpx
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.spool_inventory.octoprint_usage import OctoPrintTracker
from custom_components.spool_inventory.prusalink_usage import PrusaLinkTracker

from .test_features import _add
from .test_prusalink import FakeClient
from .test_spool_inventory import _setup

GCODE = b"G1 X1\n" * 50 + b"; filament used [mm] = 5000.0\n; filament used [g] = 12.5\n; total filament used [g] = 12.5\n"


class FakeOcto:
    """What /api/job says, and what reading the file gives."""

    def __init__(self, grams=12.5):
        self.api = {"job": {"file": {"name": "moss.gcode", "display": "moss.gcode", "origin": "local", "path": "moss.gcode"}}, "progress": {"completion": 0}}
        self.meta = {"filament_used_g": grams}
        self.fail = False


async def _octo(hass: HomeAssistant, fake: FakeOcto, with_prusalink: bool = False):
    entry = await _setup(hass)
    m = entry.runtime_data
    op = MockConfigEntry(domain="octoprint", unique_id="abc", data={"host": "pi", "port": 80, "path": "/", "ssl": False, "api_key": "KEY"})
    op.add_to_hass(hass)
    reg = er.async_get(hass)
    state = reg.async_get_or_create("sensor", "octoprint", "Current State-abc", config_entry=op, suggested_object_id="mk3s_state")
    prog = reg.async_get_or_create("sensor", "octoprint", "Job Percentage-abc", config_entry=op, suggested_object_id="mk3s_progress")
    m.settings["prusalink_auto"] = True

    async def api_job(self, eid):
        return fake.api

    async def read_meta(self, eid, refs):
        if fake.fail:
            raise RuntimeError("boom")
        return fake.meta

    patches = [
        patch.object(OctoPrintTracker, "_api_job", api_job),
        patch.object(OctoPrintTracker, "_read_meta", read_meta),
        patch("custom_components.spool_inventory.prusalink_usage.CLOSE_RETRY_DELAYS", (0, 0, 0)),
    ]
    if with_prusalink:
        client = FakeClient(40.0)

        async def pl_meta(self, eid, ref):
            return client.meta

        patches += [patch.object(PrusaLinkTracker, "_client", lambda self, eid: client), patch.object(PrusaLinkTracker, "_read_meta", pl_meta)]
    for p in patches:
        p.start()

    class _Stop:
        @staticmethod
        def stop():
            for p in patches:
                p.stop()

    return m, op, state.entity_id, prog.entity_id, _Stop


async def test_octoprint_finished_print_subtracts(hass: HomeAssistant) -> None:
    m, op, st, pg, patcher = await _octo(hass, FakeOcto(12.5))
    try:
        a = await _add(hass, "Galaxy Black", remaining_weight=800)
        m.async_update(a, {"loaded": True})
        hass.states.async_set(st, "operational")
        hass.states.async_set(st, "printing")
        await hass.async_block_till_done()
        assert m.auto_jobs
        hass.states.async_set(pg, "100")
        hass.states.async_set(st, "operational")
        await hass.async_block_till_done()
        assert m.get(a).remaining_weight == 787.5
        assert m.history(a)[0]["note"] == "auto: moss.gcode, 12.5 g, estimate"
        hass.states.async_set(st, "operational")  # nothing is billed twice
        await hass.async_block_till_done()
        assert m.get(a).remaining_weight == 787.5
    finally:
        patcher.stop()


async def test_octoprint_cancelled_print_subtracts_share(hass: HomeAssistant) -> None:
    m, op, st, pg, patcher = await _octo(hass, FakeOcto(100.0))
    try:
        a = await _add(hass, "Galaxy Black", remaining_weight=500)
        m.async_update(a, {"loaded": True})
        hass.states.async_set(st, "printing")
        await hass.async_block_till_done()
        hass.states.async_set(pg, "40")
        hass.states.async_set(st, "paused")
        hass.states.async_set(st, "printing")
        hass.states.async_set(st, "cancelling")
        hass.states.async_set(st, "operational")
        await hass.async_block_till_done()
        assert m.get(a).remaining_weight == 460
        assert "stopped at 40%" in m.history(a)[0]["note"]
    finally:
        patcher.stop()


async def test_octoprint_two_prints_of_the_same_file_both_count(hass: HomeAssistant) -> None:
    m, op, st, pg, patcher = await _octo(hass, FakeOcto(10.0))
    try:
        a = await _add(hass, "Galaxy Black", remaining_weight=500)
        m.async_update(a, {"loaded": True})
        for _ in range(2):
            hass.states.async_set(st, "printing")
            await hass.async_block_till_done()
            hass.states.async_set(pg, "100")
            hass.states.async_set(st, "operational")
            await hass.async_block_till_done()
            hass.states.async_set(pg, "0")
        assert m.get(a).remaining_weight == 480
    finally:
        patcher.stop()


async def test_octoprint_sd_card_file_is_explained(hass: HomeAssistant) -> None:
    fake = FakeOcto()
    fake.api["job"]["file"]["origin"] = "sdcard"
    m, op, st, pg, patcher = await _octo(hass, fake)
    try:
        a = await _add(hass, "Galaxy Black", remaining_weight=500)
        m.async_update(a, {"loaded": True})
        hass.states.async_set(st, "printing")
        await hass.async_block_till_done()
        hass.states.async_set(pg, "100")
        hass.states.async_set(st, "operational")
        await hass.async_block_till_done()
        assert m.get(a).remaining_weight == 500
        from homeassistant.components import persistent_notification as pn  # noqa: PLC0415

        notes = pn._async_get_or_create_notifications(hass)  # noqa: SLF001
        assert any("SD card" in n["message"] for n in notes.values())
    finally:
        patcher.stop()


async def test_two_printers_each_use_their_own_spool(hass: HomeAssistant) -> None:
    m, op, st, pg, patcher = await _octo(hass, FakeOcto(12.5), with_prusalink=True)
    try:
        pl = MockConfigEntry(domain="prusalink", data={"host": "x", "username": "maker", "password": "p"})
        pl.add_to_hass(hass)
        reg = er.async_get(hass)
        pst = reg.async_get_or_create("sensor", "prusalink", f"{pl.entry_id}_printer.state", config_entry=pl, suggested_object_id="core_one").entity_id
        a = await _add(hass, "Galaxy Black", remaining_weight=800)  # in the Core One
        b = await _add(hass, "Pistachio Green", remaining_weight=600)  # in the MK3S+
        m.async_update(a, {"loaded": True, "printer_id": "core"})
        m.async_update(b, {"loaded": True, "printer_id": "mk3"})
        m.async_update_settings({"printer_links": {pl.entry_id: "core", op.entry_id: "mk3"}})
        hass.states.async_set(st, "printing")
        hass.states.async_set(pst, "printing")
        await hass.async_block_till_done()
        hass.states.async_set(pg, "100")
        hass.states.async_set(st, "operational")
        hass.states.async_set(pst, "finished")
        await hass.async_block_till_done()
        assert m.get(a).remaining_weight == 760  # 40 g from the Core One's spool
        assert m.get(b).remaining_weight == 587.5  # 12.5 g from the MK3S+'s spool
    finally:
        patcher.stop()


async def test_loading_a_printer_replaces_its_spool(hass: HomeAssistant) -> None:
    entry = await _setup(hass)
    m = entry.runtime_data
    a = await _add(hass, "Galaxy Black")
    b = await _add(hass, "Pistachio Green")
    c = await _add(hass, "Orange")
    m.async_update(a, {"loaded": True, "printer_id": "core"})
    m.async_update(b, {"loaded": True, "printer_id": "mk3"})
    assert m.get(a).loaded and m.get(b).loaded  # two printers, two spools
    m.async_update(c, {"loaded": True, "printer_id": "core"})
    assert not m.get(a).loaded and m.get(a).printer_id == "" and m.get(c).loaded and m.get(b).loaded
    m.async_update(c, {"loaded": False})
    assert m.get(c).printer_id == ""
    m.async_clear_loaded("mk3")  # only that printer's spool
    assert not m.get(b).loaded


async def test_unlinked_printer_keeps_the_old_rule(hass: HomeAssistant) -> None:
    m, op, st, pg, patcher = await _octo(hass, FakeOcto(10.0))
    try:
        a = await _add(hass, "Galaxy Black", remaining_weight=500)
        b = await _add(hass, "Pistachio Green", remaining_weight=500)
        m.async_update(a, {"loaded": True})
        m.async_update(b, {"loaded": True})  # two loaded, no printers said: cannot tell which
        hass.states.async_set(st, "printing")
        await hass.async_block_till_done()
        hass.states.async_set(pg, "100")
        hass.states.async_set(st, "operational")
        await hass.async_block_till_done()
        assert m.get(a).remaining_weight == 500 and m.get(b).remaining_weight == 500
    finally:
        patcher.stop()


async def test_octoprint_reads_the_gcode_with_the_api_key(hass: HomeAssistant) -> None:
    entry = await _setup(hass)
    m = entry.runtime_data
    op = MockConfigEntry(domain="octoprint", unique_id="abc", data={"host": "pi", "port": 5000, "path": "/octo/", "ssl": True, "api_key": "KEY", "verify_ssl": False})
    op.add_to_hass(hass)
    seen = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append((str(request.url), request.headers.get("x-api-key")))
        return httpx.Response(200, content=GCODE, headers={"content-type": "text/plain"})

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    tracker = OctoPrintTracker(hass, m)
    with patch("custom_components.spool_inventory.octoprint_usage.get_async_client", lambda hass, verify_ssl=True: client):
        got = await tracker._read_meta(op.entry_id, ["sub dir/my file.gcode"])  # noqa: SLF001
    assert got["filament_used_g"] == 12.5
    assert seen == [("https://pi:5000/octo/downloads/files/local/sub%20dir/my%20file.gcode", "KEY")]
    await client.aclose()


async def test_websocket_printer_choice_and_links(hass: HomeAssistant, hass_ws_client) -> None:
    from custom_components.spool_inventory.const import DOMAIN  # noqa: PLC0415

    entry = await _setup(hass)
    m = entry.runtime_data
    op = MockConfigEntry(domain="octoprint", unique_id="abc", title="Old workhorse", data={"host": "pi", "api_key": "K"})
    op.add_to_hass(hass)
    a = await _add(hass, "Galaxy Black")
    client = await hass_ws_client(hass)

    async def call(payload):
        await client.send_json_auto_id(payload)
        while (msg := await client.receive_json())["type"] == "event":
            pass
        return msg

    r = await call({"type": f"{DOMAIN}/update", "spool_id": a, "loaded": True, "printer_id": "mk3"})
    assert r["success"] and r["result"]["printer_id"] == "mk3"
    r = await call({"type": f"{DOMAIN}/settings", "printer_links": {op.entry_id: "mk3", "gone": ""}})
    assert r["success"] and m.settings["printer_links"] == {op.entry_id: "mk3"}
    await client.send_json_auto_id({"type": f"{DOMAIN}/subscribe"})
    await client.receive_json()
    first = (await client.receive_json())["event"]
    assert first["tracked_printers"] == [{"entry_id": op.entry_id, "title": "Old workhorse", "kind": "octoprint"}]
    assert first["prusalink_found"] is True
