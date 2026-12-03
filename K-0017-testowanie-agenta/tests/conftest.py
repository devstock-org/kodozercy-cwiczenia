"""Atrapy klienta API: zwracają przygotowane odpowiedzi, nie łączą się z siecią."""

from __future__ import annotations

import shutil
from datetime import date
from pathlib import Path
from types import SimpleNamespace

import pytest

from planner.tools import Constraints, ToolContext

ROOT = Path(__file__).resolve().parent.parent

GOOD_ITEMS = [
    {"task_id": "T08", "day": "2026-12-07"}, {"task_id": "T01", "day": "2026-12-07"},
    {"task_id": "T06", "day": "2026-12-07"}, {"task_id": "T10", "day": "2026-12-07"},
    {"task_id": "T02", "day": "2026-12-08"}, {"task_id": "T07", "day": "2026-12-08"},
    {"task_id": "T03", "day": "2026-12-09"}, {"task_id": "T13", "day": "2026-12-09"},
    {"task_id": "T04", "day": "2026-12-10"}, {"task_id": "T05", "day": "2026-12-10"},
]


def text(t):
    return SimpleNamespace(type="text", text=t)


def thinking():
    return SimpleNamespace(type="thinking", thinking="", signature="sig")


_counter = {"n": 0}


def tool_use(name, input_):
    _counter["n"] += 1
    return SimpleNamespace(type="tool_use", id=f"toolu_{_counter['n']}", name=name, input=input_)


def response(stop_reason, *blocks, inp=100, out=50):
    return SimpleNamespace(
        content=list(blocks), stop_reason=stop_reason, stop_details=None,
        usage=SimpleNamespace(input_tokens=inp, output_tokens=out),
    )


class FakeClient:
    """Odtwarza kolejne odpowiedzi i zapamiętuje wysłane żądania."""

    def __init__(self, responses):
        self._responses = list(responses)
        self.requests = []
        self.messages = self

    def create(self, **kwargs):
        # kopia listy wiadomości z chwili wywołania
        self.requests.append({**kwargs, "messages": list(kwargs["messages"])})
        if not self._responses:
            raise AssertionError("Atrapa: brak kolejnej odpowiedzi")
        return self._responses.pop(0)


@pytest.fixture
def data_dir(tmp_path):
    d = tmp_path / "data"
    d.mkdir()
    shutil.copy(ROOT / "data" / "tasks.json", d / "tasks.json")
    return d


@pytest.fixture
def ctx(data_dir):
    return ToolContext(
        data_dir=data_dir,
        tasks_file="tasks.json",
        allowed_files=["tasks.json"],
        constraints=Constraints(date(2026, 12, 7), 5, 6),
    )
