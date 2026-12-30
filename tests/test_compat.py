"""Tests for ``octop_harness._compat`` (messages delta reducer import shim)."""

from __future__ import annotations

import sys
import types

import pytest

from octop_harness import _compat

_DEEPAGENTS_MOD = "deepagents._messages_reducer"
_LANGGRAPH_MOD = "langgraph.graph.message"


def _fake_module(name: str, reducer: object | None) -> types.ModuleType:
    module = types.ModuleType(name)
    if reducer is not None:
        module._messages_delta_reducer = reducer  # type: ignore[attr-defined]
    return module


def _deepagents_reducer(state: object, writes: object) -> str:
    return "deepagents"


def _langgraph_reducer(state: object, writes: object) -> str:
    return "langgraph"


class TestLoadMessagesDeltaReducer:
    def test_prefers_deepagents_when_both_available(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setitem(sys.modules, _DEEPAGENTS_MOD, _fake_module(_DEEPAGENTS_MOD, _deepagents_reducer))
        monkeypatch.setitem(sys.modules, _LANGGRAPH_MOD, _fake_module(_LANGGRAPH_MOD, _langgraph_reducer))

        assert _compat.load_messages_delta_reducer() is _deepagents_reducer

    def test_falls_back_to_langgraph_when_deepagents_module_removed(self, monkeypatch: pytest.MonkeyPatch) -> None:
        # deepagents >= 0.7.41 no longer ships ``_messages_reducer``.
        monkeypatch.setitem(sys.modules, _DEEPAGENTS_MOD, None)
        monkeypatch.setitem(sys.modules, _LANGGRAPH_MOD, _fake_module(_LANGGRAPH_MOD, _langgraph_reducer))

        assert _compat.load_messages_delta_reducer() is _langgraph_reducer

    def test_falls_back_when_deepagents_module_lacks_symbol(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setitem(sys.modules, _DEEPAGENTS_MOD, _fake_module(_DEEPAGENTS_MOD, None))
        monkeypatch.setitem(sys.modules, _LANGGRAPH_MOD, _fake_module(_LANGGRAPH_MOD, _langgraph_reducer))

        assert _compat.load_messages_delta_reducer() is _langgraph_reducer

    def test_raises_import_error_with_versions_when_nothing_available(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setitem(sys.modules, _DEEPAGENTS_MOD, None)
        monkeypatch.setitem(sys.modules, _LANGGRAPH_MOD, _fake_module(_LANGGRAPH_MOD, None))

        with pytest.raises(ImportError, match=r"_messages_delta_reducer.*installed: deepagents .*langgraph "):
            _compat.load_messages_delta_reducer()


def test_memory_runtime_importable() -> None:
    from octop_harness.memory import MemoryRuntime

    assert MemoryRuntime is not None
