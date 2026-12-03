"""Pętla agenta na atrapie klienta: pięć sytuacji błędów z briefu i ścieżka poprawna."""

import json

from conftest import GOOD_ITEMS, FakeClient, response, text, thinking, tool_use
from planner.agent import JsonlLog, TokenBudget, run_agent


def read():
    return tool_use("read_tasks", {"file": "tasks.json"})


def validate(items):
    return tool_use("validate_plan", {"items": items})


def test_sciezka_poprawna_zapisuje_nowy_plik(ctx, tmp_path):
    before = (ctx.data_dir / "tasks.json").read_bytes()
    client = FakeClient([
        response("tool_use", thinking(), read()),
        response("tool_use", validate(GOOD_ITEMS)),
        response("end_turn", text("Plan gotowy.")),
    ])
    out = tmp_path / "wyniki"
    log = tmp_path / "log.jsonl"
    r = run_agent(client, ctx, output_dir=out, log=JsonlLog(log))
    assert r.status == "ok"
    assert r.model_calls == 3
    saved = json.loads(open(r.output_file, encoding="utf-8").read())
    assert saved["items"] == GOOD_ITEMS
    assert (ctx.data_dir / "tasks.json").read_bytes() == before  # wejście nietknięte
    # bloki thinking wracają do API bez zmian, razem z tool_use
    assert client.requests[1]["messages"][1]["content"][0].type == "thinking"
    # żądanie zgodne z bieżącym API: adaptive thinking, effort, brak wymuszania narzędzia
    assert client.requests[0]["thinking"] == {"type": "adaptive"}
    assert "tool_choice" not in client.requests[0]
    events = [json.loads(line)["event"] for line in log.read_text(encoding="utf-8").splitlines()]
    assert events[0] == "run_start" and events[-1] == "run_end"


def test_bledny_json_argumentow_wraca_jako_is_error(ctx, tmp_path):
    client = FakeClient([
        response("tool_use", read()),
        response("tool_use", tool_use("validate_plan", '{"items": [{"task_id": "T01"')),
        response("tool_use", validate(GOOD_ITEMS)),
        response("end_turn", text("Poprawiony.")),
    ])
    r = run_agent(client, ctx, output_dir=tmp_path)
    assert r.status == "ok"
    bad = r.tool_calls[1]
    assert bad["is_error"] and "JSON" in bad["error"]
    sent = client.requests[2]["messages"][-1]["content"][0]
    assert sent["is_error"] is True


def test_nieistniejacy_identyfikator_odrzucony_i_poprawiony(ctx, tmp_path):
    client = FakeClient([
        response("tool_use", read()),
        response("tool_use", validate(GOOD_ITEMS + [{"task_id": "T16", "day": "2026-12-11"}])),
        response("tool_use", validate(GOOD_ITEMS)),
        response("end_turn", text("OK")),
    ])
    r = run_agent(client, ctx, output_dir=tmp_path)
    assert r.tool_calls[1]["ok"] is False
    assert r.tool_calls[1]["error_codes"] == ["UNKNOWN_TASK"]
    assert r.status == "ok"


def test_sprzeczne_ograniczenia_koncza_sie_jawnym_niepowodzeniem(ctx, tmp_path):
    ctx.constraints.hours_per_day = 2
    client = FakeClient([
        response("tool_use", read()),
        response("tool_use", validate(GOOD_ITEMS)),
        response("end_turn", text("Nie da się: T03 ma 4 h, a limit dnia to 2 h.")),
    ])
    r = run_agent(client, ctx, output_dir=tmp_path / "wyniki")
    assert r.status == "no_valid_plan"
    assert "4 h" in r.reason
    assert not (tmp_path / "wyniki").exists()  # brak pliku wyniku


def test_blad_narzedzia_wraca_do_modelu(ctx, tmp_path):
    (ctx.data_dir / "tasks.json").write_text('{"tasks": [', encoding="utf-8")
    client = FakeClient([
        response("tool_use", read()),
        response("end_turn", text("Nie mogę odczytać zadań.")),
    ])
    r = run_agent(client, ctx, output_dir=tmp_path)
    assert r.tool_calls[0]["is_error"]
    assert r.status == "no_valid_plan"


def test_wyczerpanie_limitu_krokow(ctx, tmp_path):
    client = FakeClient([response("tool_use", read()) for _ in range(3)])
    r = run_agent(client, ctx, max_model_calls=3, output_dir=tmp_path / "wyniki")
    assert r.status == "step_limit"
    assert r.model_calls == 3
    assert not (tmp_path / "wyniki").exists()


def test_odpowiedz_tylko_z_thinking_przy_max_tokens(ctx, tmp_path):
    # Obserwacja wstępna: przy małym max_tokens odpowiedź może mieć sam blok thinking.
    client = FakeClient([response("max_tokens", thinking())])
    r = run_agent(client, ctx, output_dir=tmp_path)
    assert r.status == "max_tokens"
    assert r.final_text == ""


def test_odmowa_modelu(ctx, tmp_path):
    client = FakeClient([response("refusal")])
    assert run_agent(client, ctx, output_dir=tmp_path).status == "refusal"


def test_zaakceptowany_plan_kasowany_po_nieudanej_walidacji(ctx, tmp_path):
    client = FakeClient([
        response("tool_use", validate(GOOD_ITEMS)),
        response("tool_use", validate(GOOD_ITEMS[:-1])),  # brak T05 -> odrzucony
        response("end_turn", text("Gotowe")),
    ])
    r = run_agent(client, ctx, output_dir=tmp_path / "wyniki")
    assert r.status == "no_valid_plan"


def test_limit_tokenow(ctx, tmp_path):
    client = FakeClient([response("tool_use", read(), inp=900, out=200), response("end_turn", text("x"))])
    r = run_agent(client, ctx, budget=TokenBudget(1000), output_dir=tmp_path)
    assert r.status == "budget_exceeded"
    assert r.model_calls == 1
