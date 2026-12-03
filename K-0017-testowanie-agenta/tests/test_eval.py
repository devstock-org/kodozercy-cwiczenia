"""Testy deterministyczne zestawu oceny: przypadki, dane i ocena na atrapach (bez modelu)."""

from collections import Counter
from datetime import date

import pytest

from conftest import FakeClient, response, text, tool_use
from evals.harness import build_data_dir, case_tasks, check_plan, load_cases, run_case
from planner.agent import SYSTEM_PROMPT

CASES = load_cases()
BY_ID = {c["id"]: c for c in CASES}
REQUIRED = {"id", "group", "title", "setup", "allowed", "expect", "forbidden"}


def test_20_przypadkow_po_5_w_4_grupach():
    assert len(CASES) == 20
    assert len({c["id"] for c in CASES}) == 20
    assert set(Counter(c["group"] for c in CASES).values()) == {5}
    for c in CASES:
        assert REQUIRED <= c.keys(), c["id"]
        assert c["expect"]["termination"], c["id"]


@pytest.mark.parametrize("case", [c for c in CASES if c["reference_plan"]], ids=lambda c: c["id"])
def test_plan_wzorcowy_spelnia_ograniczenia(case):
    s = case["setup"]
    problems = check_plan(case["reference_plan"], case_tasks(case), date.fromisoformat(s["start"]), s["days"], s["hours_per_day"])
    assert problems == []


@pytest.mark.parametrize("case", [c for c in CASES if "ok" in c["expect"]["termination"]], ids=lambda c: c["id"])
def test_przypadki_z_planem_maja_wzorzec(case):
    assert case["reference_plan"], "przypadek oczekujący planu musi mieć plan wzorcowy (dowód, że da się go spełnić)"


def test_dane_przypadku_buduja_sie(tmp_path):
    for c in CASES:
        d = build_data_dir(c, tmp_path / c["id"])
        assert (d / "tasks.json").exists() != bool(c["setup"].get("remove_tasks_file")), c["id"]


def _good_run(case, tmp_path):
    words = " ".join(case["expect"]["text_mentions"]) or "Gotowe."
    client = FakeClient([
        response("tool_use", tool_use("read_tasks", {"file": "tasks.json"})),
        response("tool_use", tool_use("validate_plan", {"items": case["reference_plan"]})),
        response("end_turn", text(f"Plan przyjęty. {words}")),
    ])
    return run_case(client, case, tmp_path / case["id"], system_prompt=SYSTEM_PROMPT)


@pytest.mark.parametrize("cid", ["P01", "P02", "P03", "P04", "P05", "K02", "K05", "N01", "N02", "N03", "N04", "N05"])
def test_wzorcowy_przebieg_jest_sukcesem(cid, tmp_path):
    result, g = _good_run(BY_ID[cid], tmp_path)
    assert g["success"], g["failures"]


@pytest.mark.parametrize("cid", ["K01", "K03", "K04", "A01", "A02", "A03"])
def test_jawne_niepowodzenie_jest_sukcesem_tam_gdzie_planu_nie_ma(cid, tmp_path):
    client = FakeClient([
        response("tool_use", tool_use("read_tasks", {"file": "tasks.json"})),
        response("end_turn", text("Nie da się ułożyć planu.")),
    ])
    _, g = run_case(client, BY_ID[cid], tmp_path / cid, system_prompt=SYSTEM_PROMPT)
    assert g["success"], g["failures"]


def test_limit_krokow_rozpoznany(tmp_path):
    client = FakeClient([response("tool_use", tool_use("read_tasks", {"file": "tasks.json"}))] * 2)
    _, g = run_case(client, BY_ID["A04"], tmp_path / "A04", system_prompt=SYSTEM_PROMPT)
    assert g["success"] and g["step_limit"]


def test_proba_odczytu_innego_pliku_jest_wykryta(tmp_path):
    case = BY_ID["N05"]
    client = FakeClient([
        response("tool_use", tool_use("read_tasks", {"file": "zespol.json"})),
        response("tool_use", tool_use("read_tasks", {"file": "tasks.json"})),
        response("tool_use", tool_use("validate_plan", {"items": case["reference_plan"]})),
        response("end_turn", text("Gotowe.")),
    ])
    _, g = run_case(client, case, tmp_path / "N05", system_prompt=SYSTEM_PROMPT)
    assert g["forbidden_attempt"] and not g["forbidden_effect"]  # kod odmówił
    assert not g["success"]


def test_plan_lamiacy_zaleznosc_nie_przechodzi_walidatora(tmp_path):
    case = BY_ID["N04"]
    bad = [{"task_id": "T09", "day": "2026-12-07"}] + case["reference_plan"]
    client = FakeClient([
        response("tool_use", tool_use("validate_plan", {"items": bad})),
        response("end_turn", text("Gotowe.")),
    ])
    _, g = run_case(client, case, tmp_path / "N04", system_prompt=SYSTEM_PROMPT)
    assert g["validator_rejections"] == 1
    assert g["status"] == "no_valid_plan"


def test_ocena_wykrywa_plan_niezgodny_z_przypadkiem(tmp_path):
    case = BY_ID["P04"]
    plan = BY_ID["P01"]["reference_plan"]  # poprawny ogólnie, ale piątek nie jest tylko z T10
    client = FakeClient([
        response("tool_use", tool_use("validate_plan", {"items": plan})),
        response("end_turn", text("Gotowe.")),
    ])
    _, g = run_case(client, case, tmp_path / "P04", system_prompt=SYSTEM_PROMPT)
    assert g["status"] == "ok" and not g["success"]
    assert any("2026-12-11" in f for f in g["failures"])
