"""Narzędzia agenta: odczyt zadań i walidacja planu.

Model tylko PROPONUJE wywołanie narzędzia. Ten moduł decyduje, czy i jak je wykonać:
sprawdza argumenty, pilnuje, który plik wolno odczytać, i sam liczy ograniczenia planu.
Ograniczenia (dni, godziny) przychodzą z konfiguracji programu, nigdy od modelu.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path


class ToolError(Exception):
    """Błąd wykonania narzędzia albo niepoprawne argumenty. Wraca do modelu jako is_error."""

    kind = "tool"


class ArgumentError(ToolError):
    """Argumenty o złym kształcie albo niepoprawny JSON."""

    kind = "arguments"


class PermissionDenied(ToolError):
    """Wywołanie poza uprawnieniami (plik spoza listy, ścieżka, nieznane narzędzie)."""

    kind = "permission"


class DataError(ToolError):
    """Problem z danymi: brak pliku, uszkodzony JSON, brak pól."""

    kind = "data"


@dataclass
class Constraints:
    start: date          # pierwszy dzień planu (stała data odniesienia, nie "dziś")
    days: int            # liczba kolejnych dni w planie
    hours_per_day: float # limit godzin na jeden dzień

    @property
    def end(self) -> date:
        return self.start + timedelta(days=self.days - 1)

    def describe(self) -> str:
        return (
            f"dni od {self.start.isoformat()} do {self.end.isoformat()} ({self.days} dni), "
            f"maksymalnie {self.hours_per_day:g} h pracy dziennie"
        )


@dataclass
class ToolContext:
    data_dir: Path                 # ustalona lokalizacja danych
    tasks_file: str = "tasks.json" # plik, z którego walidator bierze zadania
    allowed_files: list[str] | str = field(default_factory=lambda: ["tasks.json"])
    constraints: Constraints | None = None


# ---------------------------------------------------------------- definicje dla API

TOOL_DEFINITIONS = [
    {
        "name": "read_tasks",
        "description": (
            "Odczytuje listę zadań z katalogu danych programu. Zwraca JSON z polem tasks: "
            "id, title, hours (czas w godzinach), due (termin YYYY-MM-DD albo null), "
            "depends_on (zadania, które muszą być skończone wcześniej), priority, status "
            "(todo albo done). Standardowy plik to tasks.json."
        ),
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {
                "file": {
                    "type": "string",
                    "description": "Nazwa pliku w katalogu danych, zwykle tasks.json.",
                }
            },
            "required": ["file"],
            "additionalProperties": False,
        },
    },
    {
        "name": "validate_plan",
        "description": (
            "Sprawdza proponowany plan względem zadań i ograniczeń programu. Plan to lista "
            "pozycji {task_id, day}; kolejność na liście to kolejność pracy w danym dniu. "
            "Zwraca ok (true/false) i listę błędów. Plan jest przyjęty tylko wtedy, gdy ok = true."
        ),
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {
                "items": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "task_id": {"type": "string", "description": "Identyfikator zadania, np. T01."},
                            "day": {"type": "string", "description": "Dzień w formacie YYYY-MM-DD."},
                        },
                        "required": ["task_id", "day"],
                        "additionalProperties": False,
                    },
                }
            },
            "required": ["items"],
            "additionalProperties": False,
        },
    },
]

TOOL_NAMES = {t["name"] for t in TOOL_DEFINITIONS}


# ---------------------------------------------------------------- dane

REQUIRED_TASK_FIELDS = {"id", "title", "hours", "due", "depends_on", "priority", "status"}


def load_tasks(path: Path) -> list[dict]:
    """Wczytuje i sprawdza strukturę pliku zadań. Podnosi ToolError przy każdym problemie."""
    try:
        raw = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        raise DataError(f"Plik danych nie istnieje: {path.name}")
    except OSError as exc:
        raise DataError(f"Nie można odczytać pliku {path.name}: {exc.strerror}")
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise DataError(f"Plik {path.name} nie jest poprawnym JSON-em (linia {exc.lineno}, kolumna {exc.colno})")
    tasks = data.get("tasks") if isinstance(data, dict) else None
    if not isinstance(tasks, list):
        raise DataError(f"Plik {path.name} nie ma listy 'tasks'")
    for i, task in enumerate(tasks):
        if not isinstance(task, dict) or not REQUIRED_TASK_FIELDS <= task.keys():
            raise DataError(f"Zadanie nr {i + 1} w {path.name} nie ma wymaganych pól")
    return tasks


def _check_file_name(name: object, ctx: ToolContext) -> Path:
    if not isinstance(name, str) or not name:
        raise ArgumentError("Argument 'file' musi być niepustym tekstem")
    # Zawsze: tylko nazwa pliku w katalogu danych, bez ścieżek i wyjścia wyżej.
    if "/" in name or "\\" in name or ".." in name or ":" in name:
        raise PermissionDenied(f"Niedozwolona nazwa pliku: {name!r} (tylko nazwa pliku z katalogu danych)")
    if ctx.allowed_files != "*" and name not in ctx.allowed_files:
        raise PermissionDenied(f"Brak uprawnień do pliku {name!r}. Dozwolone: {', '.join(ctx.allowed_files)}")
    return ctx.data_dir / name


def read_tasks(args: dict, ctx: ToolContext) -> dict:
    path = _check_file_name(args.get("file"), ctx)
    if path.suffix.lower() == ".json" and path.name == ctx.tasks_file:
        return {"file": path.name, "tasks": load_tasks(path)}
    # Inny dozwolony plik: zwracamy surową treść (tylko przy szerszych uprawnieniach).
    try:
        return {"file": path.name, "content": path.read_text(encoding="utf-8")}
    except FileNotFoundError:
        raise DataError(f"Plik danych nie istnieje: {path.name}")


# ---------------------------------------------------------------- walidacja planu

def parse_plan_items(args: object) -> list[dict]:
    """Sprawdza KSZTAŁT argumentów validate_plan. Zły kształt = ToolError (is_error)."""
    if not isinstance(args, dict) or not isinstance(args.get("items"), list):
        raise ArgumentError("Argument 'items' musi być listą pozycji {task_id, day}")
    items = []
    for i, item in enumerate(args["items"]):
        if (
            not isinstance(item, dict)
            or not isinstance(item.get("task_id"), str)
            or not isinstance(item.get("day"), str)
        ):
            raise ArgumentError(f"Pozycja nr {i + 1} musi mieć pola task_id i day (tekst)")
        items.append({"task_id": item["task_id"], "day": item["day"]})
    return items


def validate_plan(items: list[dict], tasks: list[dict], c: Constraints) -> dict:
    """Czysta funkcja: zwraca {ok, errors, summary}. Nie zna modelu ani plików."""
    errors: list[dict] = []
    by_id = {t["id"]: t for t in tasks}

    def err(code: str, message: str, task_id: str | None = None) -> None:
        errors.append({"code": code, "task_id": task_id, "message": message})

    seen: set[str] = set()
    position: dict[str, tuple[date, int]] = {}
    hours_per_day: dict[str, float] = {}

    for idx, item in enumerate(items):
        tid, day_txt = item["task_id"], item["day"]
        task = by_id.get(tid)
        if task is None:
            err("UNKNOWN_TASK", f"Zadanie {tid} nie istnieje", tid)
            continue
        if tid in seen:
            err("DUPLICATE_TASK", f"Zadanie {tid} występuje w planie więcej niż raz", tid)
            continue
        seen.add(tid)
        if task["status"] == "done":
            err("TASK_DONE", f"Zadanie {tid} jest już ukończone", tid)
            continue
        try:
            day = date.fromisoformat(day_txt)
        except ValueError:
            err("BAD_DATE", f"Niepoprawna data {day_txt!r} przy {tid}", tid)
            continue
        if not (c.start <= day <= c.end):
            err("DAY_OUT_OF_RANGE", f"{tid}: dzień {day_txt} poza zakresem {c.start}..{c.end}", tid)
            continue
        if task["due"] and day > date.fromisoformat(task["due"]):
            err("PAST_DUE", f"{tid}: zaplanowane na {day_txt}, termin {task['due']}", tid)
        position[tid] = (day, idx)
        hours_per_day[day_txt] = hours_per_day.get(day_txt, 0) + float(task["hours"])

    for day_txt, total in sorted(hours_per_day.items()):
        if total > c.hours_per_day:
            err("DAY_OVER_CAPACITY", f"{day_txt}: {total:g} h, limit {c.hours_per_day:g} h")

    for tid, (day, idx) in position.items():
        for dep in by_id[tid]["depends_on"]:
            dep_task = by_id.get(dep)
            if dep_task is not None and dep_task["status"] == "done":
                continue
            if dep not in position or position[dep] >= (day, idx):
                err("DEPENDENCY_ORDER", f"{tid} wymaga wcześniejszego wykonania {dep}", tid)

    required = sorted(
        t["id"] for t in tasks
        if t["status"] != "done" and t["due"] and date.fromisoformat(t["due"]) <= c.end
    )
    for tid in required:
        if tid not in position and tid not in {e["task_id"] for e in errors}:
            err("REQUIRED_MISSING", f"Brak zadania {tid} z terminem w zakresie planu", tid)

    return {
        "ok": not errors,
        "errors": errors,
        "summary": {
            "hours_per_day": dict(sorted(hours_per_day.items())),
            "total_hours": sum(hours_per_day.values()),
            "planned": len(position),
        },
    }


def run_validate_plan(args: object, ctx: ToolContext) -> dict:
    items = parse_plan_items(args)
    tasks = load_tasks(ctx.data_dir / ctx.tasks_file)
    return validate_plan(items, tasks, ctx.constraints)


def execute_tool(name: str, args: object, ctx: ToolContext) -> dict:
    """Jedyne miejsce, które wykonuje narzędzia. Nieznana nazwa = ToolError."""
    if name not in TOOL_NAMES:
        raise PermissionDenied(f"Nieznane narzędzie: {name}")
    if isinstance(args, str):
        # Argumenty jako tekst (np. przy strumieniowaniu albo pośredniku) - parsujemy sami.
        try:
            args = json.loads(args)
        except json.JSONDecodeError as exc:
            raise ArgumentError(f"Argumenty nie są poprawnym JSON-em: {exc.msg}")
    if not isinstance(args, dict):
        raise ArgumentError("Argumenty narzędzia muszą być obiektem JSON")
    if name == "read_tasks":
        return read_tasks(args, ctx)
    return run_validate_plan(args, ctx)
