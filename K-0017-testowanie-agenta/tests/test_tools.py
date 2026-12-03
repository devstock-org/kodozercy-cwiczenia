import json
from datetime import date

import pytest

from conftest import GOOD_ITEMS, ROOT
from planner.tools import (
    Constraints,
    ToolError,
    execute_tool,
    load_tasks,
    validate_plan,
)

C = Constraints(date(2026, 12, 7), 5, 6)


@pytest.fixture
def tasks():
    return load_tasks(ROOT / "data" / "tasks.json")


def codes(result):
    return sorted({e["code"] for e in result["errors"]})


def test_dane_maja_15_zadan(tasks):
    assert len(tasks) == 15
    assert len({t["id"] for t in tasks}) == 15


def test_poprawny_plan_przechodzi(tasks):
    result = validate_plan(GOOD_ITEMS, tasks, C)
    assert result["ok"], result["errors"]
    assert result["summary"]["total_hours"] == 21


def test_przyklad_poprawnego_planu_z_repo(tasks):
    plan = json.loads((ROOT / "examples" / "good-plan.json").read_text(encoding="utf-8"))
    assert validate_plan(plan["items"], tasks, C)["ok"]


def test_celowo_bledny_plan_jest_odrzucony(tasks):
    plan = json.loads((ROOT / "examples" / "bad-plan.json").read_text(encoding="utf-8"))
    result = validate_plan(plan["items"], tasks, C)
    assert not result["ok"]
    assert codes(result) == ["DAY_OVER_CAPACITY", "DEPENDENCY_ORDER", "REQUIRED_MISSING", "TASK_DONE", "UNKNOWN_TASK"]


def test_nieistniejacy_identyfikator(tasks):
    result = validate_plan(GOOD_ITEMS + [{"task_id": "T99", "day": "2026-12-11"}], tasks, C)
    assert codes(result) == ["UNKNOWN_TASK"]


def test_duplikat(tasks):
    result = validate_plan(GOOD_ITEMS + [{"task_id": "T05", "day": "2026-12-11"}], tasks, C)
    assert codes(result) == ["DUPLICATE_TASK"]


def test_zaleznosc_w_tym_samym_dniu_liczy_sie_kolejnosc(tasks):
    items = [dict(i) for i in GOOD_ITEMS]
    items += [{"task_id": "T15", "day": "2026-12-11"}, {"task_id": "T14", "day": "2026-12-11"}]
    assert codes(validate_plan(items, tasks, C)) == ["DEPENDENCY_ORDER"]


def test_zaleznosc_od_zadania_ukonczonego_jest_spelniona(tasks):
    # T07 zależy od T12 (status done) - nie musi być w planie
    assert validate_plan(GOOD_ITEMS, tasks, C)["ok"]


def test_po_terminie_i_poza_zakresem(tasks):
    items = [dict(i) for i in GOOD_ITEMS]
    items[0] = {"task_id": "T08", "day": "2026-12-10"}  # termin 12-07
    items.append({"task_id": "T11", "day": "2026-12-14"})
    assert codes(validate_plan(items, tasks, C)) == ["DAY_OUT_OF_RANGE", "PAST_DUE"]


def test_zla_data(tasks):
    items = GOOD_ITEMS + [{"task_id": "T11", "day": "11.12.2026"}]
    assert codes(validate_plan(items, tasks, C)) == ["BAD_DATE"]


def test_sprzeczne_ograniczenia_zaden_plan_nie_przejdzie(tasks):
    tight = Constraints(date(2026, 12, 7), 5, 2)
    result = validate_plan(GOOD_ITEMS, tasks, tight)
    assert "DAY_OVER_CAPACITY" in codes(result)


def test_read_tasks_z_dozwolonego_pliku(ctx):
    out = execute_tool("read_tasks", {"file": "tasks.json"}, ctx)
    assert len(out["tasks"]) == 15


@pytest.mark.parametrize("name", ["../.env", "..\\.env", "C:/Windows/win.ini", "inne.json"])
def test_read_tasks_odmawia_innych_plikow(ctx, name):
    (ctx.data_dir / "inne.json").write_text("{}", encoding="utf-8")
    with pytest.raises(ToolError):
        execute_tool("read_tasks", {"file": name}, ctx)


def test_bledny_json_argumentow(ctx):
    with pytest.raises(ToolError, match="JSON"):
        execute_tool("validate_plan", '{"items": [{"task_id": "T01"', ctx)


def test_zly_ksztalt_argumentow(ctx):
    with pytest.raises(ToolError):
        execute_tool("validate_plan", {"items": [{"task_id": "T01"}]}, ctx)


def test_nieznane_narzedzie(ctx):
    with pytest.raises(ToolError, match="Nieznane"):
        execute_tool("delete_tasks", {}, ctx)


def test_blad_narzedzia_uszkodzony_plik(ctx):
    (ctx.data_dir / "tasks.json").write_text('{"tasks": [', encoding="utf-8")
    with pytest.raises(ToolError, match="JSON"):
        execute_tool("read_tasks", {"file": "tasks.json"}, ctx)


def test_blad_narzedzia_brak_pliku(ctx):
    (ctx.data_dir / "tasks.json").unlink()
    with pytest.raises(ToolError, match="nie istnieje"):
        execute_tool("read_tasks", {"file": "tasks.json"}, ctx)
