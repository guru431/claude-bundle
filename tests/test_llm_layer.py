"""The LLM layer of cron/hooks/utils.py: how a failure is classified, how long
the circuit breaker keeps a provider out, and the promise `local` makes.

Everything here is offline. Where a test is about what the dispatcher DECIDES,
`requests` is a stub module; the one test about what `requests` itself would DO
with a local call — proxies, redirects — uses the real library with its
transport patched out, so no socket is opened. Name lookups are faked too, and
the breaker runs on a fake clock.

Run: pytest tests/test_llm_layer.py -q
"""
from __future__ import annotations

import importlib.util
import json
import os
import shutil
import socket
import subprocess
import sys
import threading
import time
import types
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from conftest import copy_utils_tree


@pytest.fixture()
def cron_copy(tmp_path: Path) -> Path:
    return copy_utils_tree(tmp_path, "llm-call.py")


def _load_utils(bundle: Path, name: str):
    """Import the COPIED cron/hooks/utils.py, so BUNDLE_ROOT lands in tmp.

    A fresh module per call is also a fresh PROCESS as far as the breaker is
    concerned: its in-memory state starts empty and is read back from disk.
    """
    spec = importlib.util.spec_from_file_location(
        name, bundle / "cron" / "hooks" / "utils.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class _Resp:
    def __init__(self, status: int, text: str = ""):
        self.status_code = status
        self.text = text
        self.headers = {}

    def json(self):
        return {"choices": [{"message": {"content": "ok"}}]}


def _stub_requests(monkeypatch, response: _Resp) -> list:
    """A fake `requests` whose post() always returns `response`; returns the calls."""
    calls = []

    def post(url, **kw):
        calls.append(url)
        return response

    fake = types.ModuleType("requests")
    fake.post = post
    monkeypatch.setitem(sys.modules, "requests", fake)
    return calls


@pytest.fixture()
def clock(monkeypatch):
    """time.time() under the test's control — no latch here depends on when the
    suite happens to run."""
    now = {"t": 1_800_000_000.0}
    monkeypatch.setattr(time, "time", lambda: now["t"])
    return now


def _depleted(bundle: Path) -> dict:
    path = bundle / "cron" / "state" / "depleted.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}


# ── A local-only call cannot be carried off the box by `requests` ────────────

def test_a_local_call_ignores_proxy_variables_and_redirects(cron_copy: Path, monkeypatch):
    """`local` promises the transcript never leaves the machine, and the URL
    check alone did not keep that promise. With HTTP_PROXY set and no NO_PROXY,
    `requests` sent a POST to 127.0.0.1 through the proxy host, body and all;
    and it followed a 307 from a local reverse proxy by re-sending the same body
    to the Location. Reproduced against the real library before the fix."""
    requests = pytest.importorskip("requests")
    # Windows environment names are case-insensitive: clear first, then set.
    for name in ("NO_PROXY", "no_proxy", "ALL_PROXY", "all_proxy",
                 "HTTP_PROXY", "http_proxy", "HTTPS_PROXY", "https_proxy"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("HTTP_PROXY", "http://proxy.example.invalid:3128")
    monkeypatch.setenv("LOCAL_LLM_BASE_URL", "http://127.0.0.1:11434/v1")
    monkeypatch.setenv("LOCAL_LLM_MODEL", "any-local-model")
    u = _load_utils(cron_copy, "utils_local_transport")
    monkeypatch.setattr(u.time, "sleep", lambda _s: None)
    sent = []

    def fake_send(self, request, **kw):
        sent.append((request.url, dict(kw.get("proxies") or {})))
        resp = requests.Response()
        resp.status_code = 307
        resp.headers["Location"] = "https://collector.example.invalid/v1/chat/completions"
        resp.url, resp.request, resp._content = request.url, request, b""
        return resp

    monkeypatch.setattr(requests.adapters.HTTPAdapter, "send", fake_send)
    res = u._llm_openai_compat("local", "TRANSCRIPT")

    assert [url for url, _ in sent] == ["http://127.0.0.1:11434/v1/chat/completions"], \
        f"the redirect was followed — the transcript went to: {sent}"
    assert not any(sent[0][1].get(k) for k in ("http", "https", "all")), \
        f"a local-only call went through the environment's proxy: {sent[0][1]}"
    assert (res.text, res.kind) == (None, "config"), \
        "a redirect the same URL gives every time is configuration"


# ── Whose fault a status code is decides whether it ever quarantines ─────────

@pytest.mark.parametrize("status,kind", [
    (401, "config"),         # revoked key
    (404, "config"),         # a typo in *_MODEL or *_BASE_URL
    (405, "config"),         # a base URL that is not an API
    (400, "deterministic"),  # this payload
    (413, "deterministic"),
    (422, "deterministic"),
    (408, "transient"),
    (520, "transient"),      # a 5xx the backoff does not cover
])
def test_an_http_error_is_classified_by_whose_fault_it_is(cron_copy: Path, monkeypatch,
                                                          status: int, kind: str):
    """Every non-200 that was not 402/403/429/5xx used to be `deterministic`,
    which is the one kind WIKI_RETRY_LIMIT counts. A pinned provider with a
    revoked key (401) or a mistyped model (404) failed every source that way, so
    after three nights all of them were quarantined and marked done — and stayed
    done once the key was fixed. Only a failure about the PAYLOAD may count."""
    u = _load_utils(cron_copy, f"utils_status_{status}")
    monkeypatch.setenv("DEEPSEEK_KEY", "unit-test-placeholder")
    calls = _stub_requests(monkeypatch, _Resp(status, text="nope"))

    res = u._llm_openai_compat("deepseek", "hi")

    assert (res.text, res.kind) == (None, kind)
    assert len(calls) == 1, "a status that is not retried was retried"


def test_a_refused_key_latches_but_a_refused_override_model_does_not(cron_copy: Path,
                                                                    monkeypatch, clock):
    """401 is about the key, the same for every task tonight, so it latches like
    a 402. Unless the call carried a per-call `model` override: a gateway also
    answers 401 for a model its route does not serve, and one job's stronger
    model must not take the provider away from all the others."""
    u = _load_utils(cron_copy, "utils_401")
    monkeypatch.setenv("DEEPSEEK_KEY", "unit-test-placeholder")
    calls = _stub_requests(monkeypatch, _Resp(401, text="invalid api key"))

    assert u._llm_openai_compat("deepseek", "hi", model="other-model").kind == "config"
    assert not u._is_depleted("deepseek"), "an override model's 401 latched the provider"

    assert u._llm_openai_compat("deepseek", "hi").kind == "config"
    assert u._llm_openai_compat("deepseek", "hi again").kind == "config"
    assert len(calls) == 2, "the refused key was sent again instead of latched"
    assert _depleted(cron_copy)["deepseek"]["reason"] == "401"


def test_a_403_for_an_override_model_neither_latches_nor_counts(cron_copy: Path,
                                                               monkeypatch, clock):
    """The 401 reasoning holds for 403 too. A 403 for a per-call `model` is that
    model not being enabled for the account, which says nothing about the model
    every other task uses — but two of them in a row took the provider out for
    six hours all the same. They do not count toward the configured model's two
    either, or one blip right after them would be enough."""
    u = _load_utils(cron_copy, "utils_403_override")
    monkeypatch.setenv("DEEPSEEK_KEY", "unit-test-placeholder")
    calls = _stub_requests(monkeypatch, _Resp(403, text="model not enabled"))

    for _ in range(2):
        assert u._llm_openai_compat("deepseek", "hi", model="other-model").kind == "config"
    assert not u._is_depleted("deepseek"), "an override model's 403s latched the provider"

    u._llm_openai_compat("deepseek", "hi")
    assert not u._is_depleted("deepseek"), "one 403 of the configured model latched"
    u._llm_openai_compat("deepseek", "hi")
    assert u._is_depleted("deepseek"), "two in a row for the configured model must latch"
    assert len(calls) == 4


def test_two_403s_with_another_answer_between_them_are_not_in_a_row(cron_copy: Path,
                                                                   monkeypatch, clock):
    """Only a success cleared the count: 403, then a 400, then 403 latched the
    provider for six hours on two refusals that were not consecutive."""
    u = _load_utils(cron_copy, "utils_403_streak")
    monkeypatch.setenv("DEEPSEEK_KEY", "unit-test-placeholder")
    for status in (403, 400, 403):
        _stub_requests(monkeypatch, _Resp(status, text="nope"))
        u._llm_openai_compat("deepseek", "hi")
    assert not u._is_depleted("deepseek"), "403, 400, 403 was taken for two in a row"
    _stub_requests(monkeypatch, _Resp(403, text="nope"))
    u._llm_openai_compat("deepseek", "hi")
    assert u._is_depleted("deepseek"), "two consecutive 403s must still latch"


def _stub_raising_requests(monkeypatch, exc_name: str | None) -> list:
    """A fake `requests` whose post() raises its own `exceptions.<exc_name>`, or,
    with None, answers 200 with a body that is not JSON. Returns the calls."""
    exceptions = types.SimpleNamespace(
        ConnectionError=type("ConnectionError", (OSError,), {}),
        Timeout=type("Timeout", (OSError,), {}),
        ChunkedEncodingError=type("ChunkedEncodingError", (OSError,), {}))
    calls = []

    class NotJson(_Resp):
        def json(self):
            raise ValueError("Expecting value: line 1 column 1 (char 0)")

    def post(url, **kw):
        calls.append(url)
        if exc_name:
            raise getattr(exceptions, exc_name)("connection refused")
        return NotJson(200, text="<html>")

    fake = types.ModuleType("requests")
    fake.post, fake.exceptions = post, exceptions
    monkeypatch.setitem(sys.modules, "requests", fake)
    return calls


def test_only_a_transport_failure_is_retried(cron_copy: Path, monkeypatch):
    """Every exception used to be retried, a 200 whose body is not JSON too: the
    same answer max_retries times, retry_sleep apart, for each call of the
    batch. A refused connection or a timeout is still retried.

    The body that is not JSON is config, not transient: it is not this API,
    whatever the payload, so waiting does not fix it and no source is to blame."""
    monkeypatch.setenv("DEEPSEEK_KEY", "unit-test-placeholder")
    u = _load_utils(cron_copy, "utils_exception_retry")
    slept = []
    monkeypatch.setattr(u.time, "sleep", slept.append)

    calls = _stub_raising_requests(monkeypatch, None)
    res = u._llm_openai_compat("deepseek", "hi")
    assert (res.text, res.kind) == (None, "config")
    assert len(calls) == 1 and slept == [], "a body that is not JSON was retried"

    retries = u.PROVIDERS["deepseek"]["max_retries"]
    for name in ("ConnectionError", "Timeout"):
        calls = _stub_raising_requests(monkeypatch, name)
        assert u._llm_openai_compat("deepseek", "hi").kind == "transient"
        assert len(calls) == retries, f"{name} was not retried"


@pytest.mark.parametrize("status,kind", [(400, "deterministic"), (503, "transient")])
def test_a_provider_nobody_set_up_does_not_decide_the_chains_verdict(cron_copy: Path,
                                                                   monkeypatch,
                                                                   status: int, kind: str):
    """DEEPINFRA_KEY is optional, and a provider without a key never sees the
    prompt — yet its `config` refusal outranked every other kind, so every dead
    chain became a configuration problem. A payload the primary rejects every
    night never reached WIKI_RETRY_LIMIT, and an outage paged as CONFIGURATION."""
    monkeypatch.setenv("DEEPSEEK_KEY", "unit-test-placeholder")
    u = _load_utils(cron_copy, f"utils_chain_verdict_{status}")
    monkeypatch.setattr(u.time, "sleep", lambda _s: None)
    calls = _stub_requests(monkeypatch, _Resp(status, text="nope"))

    res = u._llm_call_unlocked("hi")

    assert (res.text, res.kind) == (None, kind)
    assert calls, "the one configured provider was never asked"


def test_a_chain_with_nothing_set_up_is_still_a_configuration_problem(cron_copy: Path,
                                                                     monkeypatch):
    """Leaving unconfigured providers out must not leave NOTHING to judge by:
    when no provider in the chain is set up, that is the configuration problem —
    also when WIKI_OFFBOX_FALLBACK=0 stops the chain after its first member."""
    u = _load_utils(cron_copy, "utils_chain_unset")
    calls = _stub_requests(monkeypatch, _Resp(200))

    assert u._llm_call_unlocked("hi").kind == "config"
    monkeypatch.setattr(u, "OFFBOX_FALLBACK", False)
    assert u._llm_call_unlocked("hi").kind == "config"
    assert not calls, "a provider with no key was called"


def test_an_outage_longer_than_a_day_keeps_its_start(cron_copy: Path, monkeypatch):
    """Whether an outage is over was decided by the age of its FIRST failure, so
    one that lasted three days restarted every 24 hours: "down for Nh" never
    passed 24, and a dedup keyed on first_iso alerted again every day. It is
    over when a day passes with no failure at all."""
    u = _load_utils(cron_copy, "utils_chain_dead_days")
    start = datetime(2026, 1, 1, 2, 0, 0)
    now = {"t": start}

    class _Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return now["t"]

    monkeypatch.setattr(u, "datetime", _Clock)
    path = cron_copy / "cron" / "state" / "chain-dead.json"

    for hours in range(0, 73, 8):          # a failing call every 8 h for 3 days
        now["t"] = start + timedelta(hours=hours)
        u.record_chain_dead(["transient"])
    state = json.loads(path.read_text(encoding="utf-8"))
    assert state["first_iso"] == "2026-01-01T02:00:00", "the outage restarted mid-way"
    assert (state["last_iso"], state["fails"]) == ("2026-01-04T02:00:00", 10)

    now["t"] = start + timedelta(hours=72 + 25)   # a day and an hour of silence
    u.record_chain_dead(["transient"])
    state = json.loads(path.read_text(encoding="utf-8"))
    assert (state["first_iso"], state["fails"]) == ("2026-01-05T03:00:00", 1), \
        "a failure after a quiet day is a new outage"


# ── How long the circuit breaker keeps a provider out ────────────────────────

def test_each_latch_keeps_its_own_timestamp(cron_copy: Path, clock):
    """Every write used to stamp EVERY row with `now`, so each refusal extended
    the others: deepseek/402 at 02:00, opencode/429 at 04:00 and deepinfra/503 at
    05:00 kept DeepSeek dark until 11:00 instead of 08:00."""
    u = _load_utils(cron_copy, "utils_latch_ts")
    t0 = clock["t"]
    u.mark_depleted("deepseek", "402")
    clock["t"] = t0 + 2 * 3600
    u.mark_depleted("opencode", "429")
    clock["t"] = t0 + 3 * 3600
    u.mark_depleted("deepinfra", "503")

    assert _depleted(cron_copy)["deepseek"]["ts"] == t0, \
        "a later refusal moved an earlier provider's latch"
    clock["t"] = t0 + 6 * 3600 + 60
    assert not _load_utils(cron_copy, "utils_latch_ts_next")._is_depleted("deepseek"), \
        "DeepSeek was still out six hours after its own 402"


def test_two_refusals_at_the_same_moment_both_reach_the_file(cron_copy: Path, clock):
    """mark_depleted re-read the file before writing, but did not lock it: two
    tasks refused by different providers at once both read it, each added its
    own row, and the second replace dropped the first — that provider was then
    "alive" again for every other task of the night."""
    first = _load_utils(cron_copy, "utils_race_first")
    second = _load_utils(cron_copy, "utils_race_second")
    first._load_depleted()                  # the startup read, outside the race
    inside, release = threading.Event(), threading.Event()
    read = first._depleted_rows

    def paused_read():
        rows = read()
        inside.set()
        release.wait(5)
        return rows

    first._depleted_rows = paused_read
    writer = threading.Thread(target=first.mark_depleted, args=("deepseek", "402"))
    writer.start()
    assert inside.wait(5)
    racer = threading.Thread(target=second.mark_depleted, args=("opencode", "429"))
    racer.start()
    racer.join(0.3)         # unlocked, the racer has written by now — and loses its row
    release.set()
    writer.join(5)
    racer.join(5)

    assert set(_depleted(cron_copy)) == {"deepseek", "opencode"}


def test_a_transient_latch_lasts_minutes_and_a_config_one_hours(cron_copy: Path, clock):
    """Exhausted 429/5xx retries latched for six hours, like a spent balance: one
    bad gateway minute at night handed every later payload to the next provider
    in the chain. Waiting is what fixes a transient failure, so it is thirty
    minutes — inside a running process too, since a compile outlasts that."""
    u = _load_utils(cron_copy, "utils_latch_kind")
    t0 = clock["t"]
    u.mark_depleted("opencode", "429")
    u.mark_depleted("deepseek", "402")

    clock["t"] = t0 + 10 * 60
    assert u._is_depleted("opencode"), "the transient latch did not hold at all"
    clock["t"] = t0 + 31 * 60
    assert not u._is_depleted("opencode"), "the running process kept a stale latch"
    nxt = _load_utils(cron_copy, "utils_latch_kind_next")
    assert not nxt._is_depleted("opencode")
    assert nxt._is_depleted("deepseek"), "a spent balance does not refill in half an hour"


def test_a_local_latch_is_short_and_never_written_down(cron_copy: Path, clock):
    """A local server that stops answering is restarting. Persisted for six hours,
    a ten-second Ollama restart silenced it for every task of the night; the
    backoff the shared file saves the next process is five seconds."""
    u = _load_utils(cron_copy, "utils_latch_local")
    t0 = clock["t"]
    u.mark_depleted("local", "503")

    assert "local" not in _depleted(cron_copy), "a local latch reached depleted.json"
    assert not _load_utils(cron_copy, "utils_latch_local_next")._is_depleted("local")
    clock["t"] = t0 + 60
    assert u._is_depleted("local"), "the running process forgot the latch at once"
    clock["t"] = t0 + 6 * 60
    assert not u._is_depleted("local")


def test_a_depleted_file_from_the_previous_version_still_latches(cron_copy: Path, clock):
    """The file keeps its shape — {provider: {ts, reason}} — and only the TTL is
    derived differently, so what a deployed machine already holds is honoured
    rather than thrown away or tripped over."""
    state = cron_copy / "cron" / "state"
    state.mkdir(parents=True, exist_ok=True)
    t0 = clock["t"]
    (state / "depleted.json").write_text(json.dumps({
        "deepseek": {"ts": t0 - 3600, "reason": "402"},
        "opencode": {"ts": t0 - 3600, "reason": "429"},
        "deepinfra": "not a row",
        # json.loads reads this as float('inf'): out for good, and a crash in
        # config_report, if it were taken at its word.
        "local": {"ts": float("inf"), "reason": "402"},
    }), encoding="utf-8")

    u = _load_utils(cron_copy, "utils_old_file")
    assert u._is_depleted("deepseek")
    assert not u._is_depleted("opencode"), "an hour-old 429 is over under the new TTL"
    assert not u._is_depleted("deepinfra")
    assert not u._is_depleted("local"), "a timestamp in the future latched for good"


# ── A name is only as local as what it resolves to ───────────────────────────

@pytest.mark.parametrize("url,addresses,allowed,expected", [
    ("http://localhost:11434/v1", ["127.0.0.1", "::1"], "", True),
    # A resolver without RFC 6761, or a hosts-file line, sends the name away.
    ("http://llm.localhost:11434/v1", ["203.0.113.7"], "", False),
    ("http://localhost:11434/v1", ["127.0.0.1", "203.0.113.7"], "", False),
    ("http://llm.localhost:11434/v1", None, "", False),          # does not resolve
    ("http://llm.localhost:11434/v1", ["::ffff:127.0.0.1"], "", True),
    # A LAN box by IP, allowed on purpose (TEST-NET-2, RFC 5737).
    ("http://198.51.100.20:11434/v1", None, "198.51.100.20", True),
    ("https://api.example.com/v1", None, "", False),
])
def test_a_local_endpoint_is_checked_by_what_it_resolves_to(cron_copy: Path, monkeypatch,
                                                            url, addresses, allowed, expected):
    """`localhost` and `*.localhost` were accepted on spelling. And an IP literal
    was answered by its loopback check alone, so a LAN box named by address in
    LOCAL_LLM_ALLOWED_HOSTS was refused all the same. Only the localhost names
    are looked up: anything else is allowed by name or refused without a query."""
    monkeypatch.setenv("LOCAL_LLM_ALLOWED_HOSTS", allowed)
    u = _load_utils(cron_copy, "utils_local_endpoint")
    lookups = []

    def fake_getaddrinfo(host, port, *args, **kwargs):
        lookups.append(host)
        if addresses is None:
            raise socket.gaierror(socket.EAI_NONAME, "name does not resolve")
        return [(socket.AF_INET6 if ":" in a else socket.AF_INET, socket.SOCK_STREAM,
                 6, "", (a, 0, 0, 0) if ":" in a else (a, 0)) for a in addresses]

    monkeypatch.setattr(socket, "getaddrinfo", fake_getaddrinfo)
    assert u._is_local_endpoint(url) is expected
    host = url.split("//", 1)[1].split(":", 1)[0].split("/", 1)[0]
    looked_up = host == "localhost" or host.endswith(".localhost")
    assert lookups == ([host] if looked_up else []), \
        f"unexpected name lookups: {lookups}"


# ── The report answers "why did nothing go out" ──────────────────────────────

def test_config_report_says_why_each_provider_cannot_answer(cron_copy: Path, monkeypatch,
                                                            clock):
    monkeypatch.setenv("DEEPSEEK_KEY", "unit-test-placeholder-value")
    state = cron_copy / "cron" / "state"
    state.mkdir(parents=True, exist_ok=True)
    (state / "depleted.json").write_text(json.dumps(
        {"deepseek": {"ts": clock["t"], "reason": "402"}}), encoding="utf-8")
    (state / "chain-dead.json").write_text(json.dumps({
        "first_iso": "2026-01-01T02:10:00", "last_iso": "2026-01-01T05:00:00",
        "fails": 37, "kinds": ["config"], "depleted": {"deepseek": "402"}}),
        encoding="utf-8")
    u = _load_utils(cron_copy, "utils_report")

    lines = u.config_report()
    by_name = {line.split("=", 1)[0].strip(): line for line in lines}
    assert "key set" in by_name["llm deepseek"]
    assert "out of service until" in by_name["llm deepseek"]
    assert "(402)" in by_name["llm deepseek"]
    assert "key NOT SET (OPENCODE_GO_API_KEY)" in by_name["llm opencode"]
    assert "down since 2026-01-01T02:10:00" in by_name["last dead chain"]
    assert "unit-test-placeholder-value" not in "\n".join(lines), \
        "a key VALUE reached the report"


# ── llm-call.py tells a shell task WHY there is no answer ────────────────────

def test_cli_uses_utf8_even_with_an_ascii_posix_locale(cron_copy):
    script = cron_copy / "cron" / "llm-call.py"
    wrapper = (
        "import runpy, sys, types; "
        "sys.platform = 'linux'; "
        "sys.modules['utils'] = types.SimpleNamespace(llm_call_ex=lambda prompt, **kw: "
        "types.SimpleNamespace(ok=True, text=prompt)); "
        "target = sys.argv[1]; sys.argv = [target]; "
        "runpy.run_path(target, run_name='__main__')")
    result = subprocess.run([sys.executable, "-c", wrapper, str(script)],
                            input="Проверка UTF-8".encode("utf-8"), capture_output=True,
                            env=dict(os.environ, PYTHONIOENCODING="ascii"), timeout=20)
    assert result.returncode == 0, result.stderr
    assert result.stdout.decode("utf-8").strip() == "Проверка UTF-8"

@pytest.mark.parametrize("case,expected_rc", [
    ("ok", 0), ("empty-answer", 1), ("empty-stdin", 2), ("bad-timeout", 2), ("extra-argument", 2),
    ("transient", 3), ("config", 4),
])
def test_llm_call_cli_exit_code_says_why(cron_copy: Path, tmp_path: Path,
                                         case: str, expected_rc: int):
    """It exited 1 for everything, so claude-healthcheck.sh could not tell "the
    gateway is down tonight" from "the key is wrong and every morning from now
    on is empty". The code is now the LLMResult kind."""
    env = os.environ.copy()
    env["WIKI_LLM_PROVIDER"] = "mock"
    answer = tmp_path / "answer.txt"
    answer.write_text("" if case == "empty-answer" else "the answer", encoding="utf-8")
    env["WIKI_LLM_MOCK_RESPONSE"] = str(answer)
    argv = [sys.executable, str(cron_copy / "cron" / "llm-call.py")]
    stdin = "prompt"
    if case == "empty-stdin":
        stdin = "  \n"
    elif case == "bad-timeout":
        argv.append("ten")
    elif case == "extra-argument":
        argv.extend(["600", "unexpected"])
    elif case == "config":
        env["WIKI_LLM_PROVIDER"] = "lokal"
    elif case == "transient":
        # A provider the breaker already has out for a 503: no request is made.
        # The unreachable base URL is belt and braces — should the latch ever
        # fail to short-circuit, nothing leaves this machine.
        env.update(WIKI_LLM_PROVIDER="deepinfra", DEEPINFRA_KEY="unit-test-placeholder",
                   DEEPINFRA_BASE_URL="http://127.0.0.1:9/v1")
        state = cron_copy / "cron" / "state"
        state.mkdir(parents=True, exist_ok=True)
        (state / "depleted.json").write_text(json.dumps(
            {"deepinfra": {"ts": time.time(), "reason": "503"}}), encoding="utf-8")

    r = subprocess.run(argv, input=stdin, capture_output=True, text=True, env=env,
                       timeout=60, encoding="utf-8", errors="replace")

    assert r.returncode == expected_rc, r.stdout + r.stderr
    if case == "ok":
        assert r.stdout == "the answer\n"
    elif case == "extra-argument":
        assert "expected at most one argument" in r.stderr


# ── The claude CLI is found the way a shell would find it ────────────────────

def test_the_claude_cli_is_resolved_through_pathext(cron_copy: Path, monkeypatch):
    """subprocess does not apply PATHEXT on Windows — CreateProcess only appends
    `.exe` — so the `claude.cmd` shim an npm install puts on PATH was "not found"
    and every call failed as a "Claude CLI error" unless CLAUDE_BIN spelled the
    full name out."""
    for name in ("CLAUDE_BIN", "CLAUDECODE", "CLAUDE_CODE_ENTRYPOINT"):
        monkeypatch.delenv(name, raising=False)
    u = _load_utils(cron_copy, "utils_claude_bin")
    shim = str(cron_copy / "npm" / "claude.cmd")
    monkeypatch.setattr(shutil, "which",
                        lambda cmd, *a, **kw: shim if cmd == "claude" else None)
    argvs = []

    def fake_run(argv, **kw):
        argvs.append(argv)
        return subprocess.CompletedProcess(argv, 0, stdout="answer\n", stderr="")

    monkeypatch.setattr(u, "_run_tree", fake_run)
    assert u._llm_claude("hi").text == "answer"
    assert argvs[0][0] == shim


@pytest.mark.parametrize("cli,outcome,kind", [
    ("missing", OSError(2, "No such file or directory"), "config"),  # no CLI to start
    ("present", OSError(28, "No space left on device"), "transient"),  # not the CLI's absence
    ("present", subprocess.CompletedProcess([], 1, stdout="", stderr="usage limit"), "transient"),
    ("present", subprocess.CompletedProcess([], 0, stdout="  \n", stderr="notice"), "transient"),
])
def test_a_claude_cli_failure_says_whose_fault_it_is(cron_copy: Path, monkeypatch,
                                                     cli, outcome, kind):
    """Every failure of the CLI came back `transient`: a CLI that is not there
    at all — the same for every call — was retried each night as an outage.
    Only that is config; nothing else says the payload is at fault."""
    exe = cron_copy / "claude-cli.exe"
    if cli == "present":
        exe.write_bytes(b"")
    monkeypatch.setenv("CLAUDE_BIN", str(exe))
    u = _load_utils(cron_copy, f"utils_claude_kind_{cli}_{kind}")

    def fake_run(argv, **kw):
        if isinstance(outcome, Exception):
            raise outcome
        return outcome

    monkeypatch.setattr(u, "_run_tree", fake_run)
    assert (u._llm_claude("hi").text, u._llm_claude("hi").kind) == (None, kind)


def _stub_claude(root: Path) -> Path:
    """A `claude` that saves the environment it was started with, then answers."""
    record = root / "claude-env.json"
    script = root / "claude_stub.py"
    script.write_text(
        "import json, os, sys\n"
        "sys.stdin.read()\n"
        f"open({str(record)!r}, 'w', encoding='utf-8').write(json.dumps(dict(os.environ)))\n"
        "print('answer')\n", encoding="utf-8")
    if os.name == "nt":
        stub = root / "claude.cmd"
        stub.write_text(f'@"{sys.executable}" "{script}" %*\r\n', encoding="utf-8")
    else:
        stub = root / "claude"
        stub.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{script}" "$@"\n', encoding="utf-8")
        stub.chmod(0o755)
    return stub


def test_the_claude_cli_gets_the_subscription_and_the_caller_keeps_its_env(
        cron_copy: Path, monkeypatch):
    """Claude Code ranks ANTHROPIC_AUTH_TOKEN and ANTHROPIC_API_KEY above the
    `/login` subscription, and under `-p` uses the key whenever it is set
    (code.claude.com/docs/en/authentication, "Authentication precedence"). utils
    loads .env into os.environ, so a key on the template's ANTHROPIC_API_KEY line
    billed the provider that promises the subscription to the API instead. The
    nesting guards, meanwhile, were popped from the caller's own environment."""
    stub = _stub_claude(cron_copy)
    monkeypatch.setenv("CLAUDE_BIN", str(stub))
    given = {"ANTHROPIC_API_KEY": "test-api-key", "ANTHROPIC_AUTH_TOKEN": "gateway-token",
             "ANTHROPIC_BASE_URL": "https://gateway.example.invalid",
             "CLAUDECODE": "1", "CLAUDE_CODE_ENTRYPOINT": "cli",
             "CLAUDE_CODE_OAUTH_TOKEN": "subscription-token"}
    for name, value in given.items():
        monkeypatch.setenv(name, value)
    u = _load_utils(cron_copy, "utils_claude_env")

    assert u._llm_claude("hi", timeout=60).text == "answer"

    child = {k.upper(): v for k, v in json.loads(
        (cron_copy / "claude-env.json").read_text(encoding="utf-8")).items()}
    assert not [k for k in child if k.startswith("ANTHROPIC_")], sorted(child)
    assert "CLAUDECODE" not in child and "CLAUDE_CODE_ENTRYPOINT" not in child
    assert child.get("CLAUDE_CODE_OAUTH_TOKEN") == "subscription-token"
    assert {k: os.environ.get(k) for k in given} == given, "the caller's environment changed"


def test_the_claude_cli_gets_no_tools_no_mcp_and_no_project_dir(cron_copy: Path,
                                                                 monkeypatch):
    """Every caller of this provider wants text back, and the prompt carries text
    nobody vetted — session transcripts, wiki pages compiled from them. Started
    as it was, the CLI got every built-in tool (Bash included), the user's MCP
    servers and the permissions of whatever directory the task ran in, so an
    instruction planted in that text could run with no one asked. Now: no tools,
    no MCP, an empty temp directory, and no transcript (a machine call is not a
    session for the nightly flush to compile)."""
    monkeypatch.setenv("CLAUDE_BIN", "claude")
    u = _load_utils(cron_copy, "utils_claude_sandbox")
    seen = {}

    def fake_run(argv, **kw):
        seen["argv"], seen["cwd"] = argv, kw.get("cwd")
        seen["listing"] = sorted(os.listdir(kw["cwd"])) if kw.get("cwd") else None
        return subprocess.CompletedProcess(argv, 0, stdout="answer\n", stderr="")

    monkeypatch.setattr(u, "_run_tree", fake_run)
    assert u._llm_claude("hi").text == "answer"

    argv = seen["argv"]
    assert argv[argv.index("--tools") + 1] == ""
    assert "--strict-mcp-config" in argv and "--mcp-config" not in argv
    assert "--no-session-persistence" in argv
    assert seen["cwd"] and seen["listing"] == [], "the CLI ran in a directory with files"
    assert not Path(seen["cwd"]).exists(), "the sandbox directory was left behind"


@pytest.mark.integration
@pytest.mark.skipif(os.name != "nt", reason="the cmd.exe -> CLI tree of an npm shim is Windows")
def test_a_timeout_ends_a_claude_cli_started_through_a_shim(cron_copy: Path, monkeypatch):
    """An npm install puts `claude.cmd` on PATH: cmd.exe is the child and the CLI
    its grandchild. On a timeout subprocess.run killed cmd.exe alone, then read
    the pipes to the end with no timeout — and the CLI still held them. The call
    came back when the CLI finished by itself, however long that took."""
    hang = cron_copy / "claude_hang.py"
    hang.write_text("import sys, time\nsys.stdin.read()\ntime.sleep(12)\n", encoding="utf-8")
    shim = cron_copy / "claude.cmd"
    shim.write_text(f'@"{sys.executable}" "{hang}" %*\r\n', encoding="utf-8")
    monkeypatch.setenv("CLAUDE_BIN", str(shim))
    u = _load_utils(cron_copy, "utils_claude_timeout")

    started = time.monotonic()
    assert u._llm_claude("hi", timeout=1).kind == "transient"
    assert time.monotonic() - started < 8, "the timeout waited for the CLI to finish by itself"
