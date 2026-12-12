"""Read scheduled tasks for the documentation guards, even without PyYAML."""
from __future__ import annotations

import re
from pathlib import Path


TASK_NAME = re.compile(r"^\s*-\s+name:\s*(.+?)\s*$")
TASK_FIELD = re.compile(r"^\s*(script|trigger):\s*(.+?)\s*$")
# PyYAML resolves these plain YAML 1.1 scalars as False. A quoted value or an
# unseparated '#' is part of the scalar, so neither counts as disabled.
TASK_DISABLED = re.compile(
    r"^\s*enabled:[ \t]+(?:false|False|FALSE|no|No|NO|off|Off|OFF)(?:[ \t]+#.*)?[ \t]*$"
)


def read_registry_tasks(path: Path) -> list[dict]:
    text = path.read_text(encoding="utf-8")
    try:
        import yaml
        return [task for task in yaml.safe_load(text)["tasks"] if isinstance(task, dict)]
    except Exception:
        # The shipped registry has one task or field per line. The separate
        # registry schema guard validates the full document when PyYAML is present.
        tasks: list[dict] = []
        for line in text.splitlines():
            if name := TASK_NAME.match(line):
                tasks.append({"name": name[1].strip().strip("'\""), "script": "",
                              "trigger": "", "enabled": True})
                continue
            if not tasks:
                continue
            if field := TASK_FIELD.match(line):
                tasks[-1][field[1]] = field[2].strip().strip("'\"")
            if TASK_DISABLED.match(line):
                tasks[-1]["enabled"] = False
        return tasks
