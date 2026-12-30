"""Compatibility imports for private upstream symbols.

``_messages_delta_reducer`` is a private symbol that moved between releases:

* deepagents <= 0.7.40 ships it in ``deepagents._messages_reducer``.
* deepagents >= 0.7.41 deleted that module; the reducer lives in
  ``langgraph.graph.message``.

Keep every such lookup here so a future upstream move needs a one-file change.
"""

from __future__ import annotations

import importlib
from collections.abc import Callable
from importlib import metadata
from typing import Any, cast

_REDUCER_SOURCES = ("deepagents._messages_reducer", "langgraph.graph.message")


def _installed_version(dist: str) -> str:
    try:
        return metadata.version(dist)
    except metadata.PackageNotFoundError:
        return "not installed"


def load_messages_delta_reducer() -> Callable[..., Any]:
    """Return ``_messages_delta_reducer``, preferring the deepagents copy.

    The deepagents copy is tried first so older deepagents releases keep the
    exact reducer they were built with; newer ones fall back to langgraph.
    """
    for module_name in _REDUCER_SOURCES:
        try:
            module = importlib.import_module(module_name)
        except ImportError:
            continue
        reducer = getattr(module, "_messages_delta_reducer", None)
        if reducer is not None:
            return cast("Callable[..., Any]", reducer)
    raise ImportError(
        "Cannot locate `_messages_delta_reducer` in any of "
        f"{', '.join(_REDUCER_SOURCES)} "
        f"(installed: deepagents {_installed_version('deepagents')}, "
        f"langgraph {_installed_version('langgraph')}). "
        "This octop-harness version does not support that deepagents/langgraph combination."
    )


_messages_delta_reducer = load_messages_delta_reducer()
