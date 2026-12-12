"""`scripts/check-doc-counts.py` — its functions called directly.

tests/test_guards_scripts.py runs the whole guard on a repo copy (integration);
this is the fast half, for a check whose input fits in a line.
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent

def _load(guard):
    spec = importlib.util.spec_from_file_location(guard, ROOT / "scripts" / f"{guard}.py")
    module = importlib.util.module_from_spec(spec)
    with pytest.MonkeyPatch.context() as monkeypatch:
        monkeypatch.syspath_prepend(str(ROOT / "scripts"))
        spec.loader.exec_module(module)
    return module


check_doc_counts = _load("check-doc-counts")
check_io_matrix = _load("check-io-matrix")


def test_fallback_reads_annotated_yaml_booleans(tmp_path, monkeypatch):
    registry = tmp_path / "registry.yaml"
    registry.write_text(
        "tasks:\n"
        "  - name: ClaudeFalse\n    enabled: false # off by default\n"
        "  - name: ClaudeNo\n    enabled: NO\n"
        "  - name: ClaudeOff\n    enabled: Off # switch\n"
        "  - name: ClaudeDefault\n"
        "  - name: ClaudeOn\n    enabled: on # explicit\n",
        encoding="utf-8",
    )
    monkeypatch.setitem(sys.modules, "yaml", None)
    disabled = ["ClaudeFalse", "ClaudeNo", "ClaudeOff"]
    for guard in (check_doc_counts, check_io_matrix):
        monkeypatch.setattr(guard, "REGISTRY", registry)
        tasks = guard.registry_tasks()
        assert len(tasks) == 5
        assert [task["name"] for task in tasks if task["enabled"] is False] == disabled
        assert all(task["enabled"] is True for task in tasks[-2:])
    assert check_doc_counts.registry_counts() == (5, 3, disabled)


def test_a_one_digit_trigger_hour_is_compared_with_the_docs(tmp_path, monkeypatch):
    """`Daily 3:00` is a trigger gen-scheduler.py accepts, and the time regex
    wanted two digits: the task was never compared with what the docs say."""
    (tmp_path / "doc.md").write_text(
        "| ClaudeX | Daily 04:00 |\n| ClaudeY | Daily 03:00 |\n", encoding="utf-8")
    monkeypatch.setattr(check_doc_counts, "ROOT", tmp_path)
    monkeypatch.setattr(check_doc_counts, "DOCS", ["doc.md"])
    problems: list[str] = []
    check_doc_counts.check_triggers(problems, [{"name": "ClaudeX", "trigger": "Daily 3:00"},
                                               {"name": "ClaudeY", "trigger": "Daily 3:00"}])
    assert len(problems) == 1 and "ClaudeX" in problems[0], problems


def test_provider_chain_recognizes_the_opencode_gateway_name(tmp_path, monkeypatch):
    utils = tmp_path / "home-claude" / "cron" / "hooks" / "utils.py"
    utils.parent.mkdir(parents=True)
    utils.write_text(
        'DEFAULT_CHAIN = ["deepseek", "opencode"]\n'
        'PROVIDER_CHAIN_NAME = "chain"\n'
        'if not _raw_provider:\n    LLM_PROVIDER = PROVIDER_CHAIN_NAME\n',
        encoding="utf-8")
    (tmp_path / "doc.md").write_text(
        "Fallback chain: OpenCode Gateway → DeepSeek\n", encoding="utf-8")
    monkeypatch.setattr(check_doc_counts, "ROOT", tmp_path)
    monkeypatch.setattr(check_doc_counts, "DOCS", ["doc.md"])
    problems: list[str] = []
    check_doc_counts.check_provider_chain(problems)
    assert len(problems) == 1 and "chain documented as opencode" in problems[0], problems


@pytest.mark.parametrize("state", ["missing", "invalid-utf8"])
def test_a_missing_registry_reports_a_guard_failure(tmp_path, monkeypatch, capsys, state):
    missing = tmp_path / "registry.yaml"
    if state == "invalid-utf8":
        missing.write_bytes(b"\xff")
    monkeypatch.setattr(check_doc_counts, "REGISTRY", missing)
    assert check_doc_counts.check() == 1
    assert "cannot read registry" in capsys.readouterr().out
