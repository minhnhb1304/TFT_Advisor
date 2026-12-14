"""Client Gemini (P3), offline: `call` duoc tiem. JSON hong -> sua 1 lan; 429 -> model du phong; toi da 1 lan sua."""

from __future__ import annotations

import json

import pytest

from src.phrasing import cache
from src.phrasing.client import MAX_REPAIRS, Rephraser, build_prompt, parse
from tests.test_phrasing_gate import good, make_input


class Boom(Exception):
    def __init__(self, code: int) -> None:
        super().__init__(f"http {code}")
        self.code = code


def scripted(*steps):
    """call(model, prompt): moi buoc la chuoi tra ve hoac Exception de nem; ghi lai (model, prompt)."""
    calls: list[tuple[str, str]] = []
    queue = list(steps)

    def call(model: str, prompt: str) -> str:
        calls.append((model, prompt))
        step = queue.pop(0)
        if isinstance(step, Exception):
            raise step
        return step
    call.calls = calls  # type: ignore[attr-defined]
    return call


def test_first_try_pass_makes_one_call():
    call = scripted(json.dumps(good()))
    res = Rephraser("m1", call=call).run(make_input())
    assert res.passed and res.first_try and not res.repaired and len(call.calls) == 1
    assert res.output == good() and res.latency_ms >= 0


def test_bad_json_is_repaired_once_with_the_violation_list():
    call = scripted("khong phai json {", json.dumps(good()))
    res = Rephraser("m1", call=call).run(make_input())
    assert res.repaired and res.passed and not res.first_try
    assert len(call.calls) == 2 and "khong phai JSON" in call.calls[1][1] and "khong phai json {" in call.calls[1][1]


def test_gate_violation_is_listed_in_the_repair_prompt_then_passes():
    bad = good()
    bad["cards"][0]["text"] = bad["cards"][0]["text"].replace("1 vàng", "7 vàng")
    call = scripted(json.dumps(bad), json.dumps(good()))
    res = Rephraser("m1", call=call).run(make_input())
    assert res.first_violations and res.first_failed == ["c0"] and res.passed and res.failed == []
    assert "G2" in call.calls[1][1]


def test_at_most_one_repair_then_the_block_is_reported_failed():
    call = scripted("x", "y", "z")
    res = Rephraser("m1", call=call).run(make_input())
    assert MAX_REPAIRS == 1 and len(call.calls) == 2
    assert not res.passed and res.output is None and "-" in res.failed


@pytest.mark.parametrize("code", [429, 503])
def test_retryable_error_falls_back_to_the_next_model(code):
    call = scripted(Boom(code), json.dumps(good()))
    res = Rephraser("m1", ["m2", "m3"], call=call).run(make_input())
    assert [m for m, _ in call.calls] == ["m1", "m2"] and res.models == ["m2"] and res.passed


def test_other_errors_and_exhausted_models_raise():
    with pytest.raises(Boom):
        Rephraser("m1", ["m2"], call=scripted(Boom(400))).run(make_input())
    with pytest.raises(Boom):                       # het model du phong: nem loi cuoi
        Rephraser("m1", ["m2"], call=scripted(Boom(429), Boom(429))).run(make_input())


def test_prompt_carries_payload_and_rules_in_vietnamese():
    prompt = build_prompt(make_input())
    assert "c0i0" in prompt and "diễn đạt lại" in prompt.lower() and "Máu" in prompt and "max_words" in prompt
    assert parse('```json\n{"a": 1}\n```') == {"a": 1} and parse("oops") is None


def test_cache_key_depends_on_payload_prompt_version_and_model(tmp_path):
    p = make_input().payload()
    base = cache.cache_key(p, "v1", "m")
    assert base == cache.cache_key(json.loads(json.dumps(p)), "v1", "m")
    assert len({base, cache.cache_key(p, "v2", "m"), cache.cache_key(p, "v1", "n"),
                cache.cache_key({**p, "extra": 10}, "v1", "m")}) == 4
    cache.save("t", {base: {"output": {}}}, tmp_path)
    assert cache.load("t", tmp_path) == {base: {"output": {}}} and cache.load("missing", tmp_path) == {}
    assert not list(tmp_path.glob("*.tmp"))


def test_max_repairs_zero_makes_one_call_and_keeps_failed_blocks_failed():
    call = scripted(json.dumps({"cards": []}))
    res = Rephraser("m1", call=call, max_repairs=0).run(make_input())
    assert len(call.calls) == 1 and not res.repaired and not res.passed and res.failed


def test_default_max_repairs_is_one_and_settings_expose_live_options():
    from src.utils.settings import Settings
    assert Rephraser("m1").max_repairs == MAX_REPAIRS == 1
    cfg = Settings.load().phrasing
    assert cfg["live_max_repairs"] == 0 and cfg["live_cards"] == "top"


def test_prompt_is_v4_one_sentence_per_block_and_tells_the_model_to_copy_numbers():
    from src.phrasing.client import PROMPT_VERSION
    prompt = build_prompt(make_input())
    assert PROMPT_VERSION == "v4" and "NGUYÊN VĂN" in prompt and "MỘT câu" in prompt
    assert "TỐI ĐA 2 ý" not in prompt and "max_lines" not in prompt
    assert "RÚT GỌN" not in prompt and "TRÔI CHẢY" in prompt


# --- nhieu key (moi key 1 project, han muc ngay rieng) ------------------------


class _Quota(Exception):
    def __init__(self, msg: str) -> None:
        super().__init__(msg)
        self.code = 429


def test_daily_quota_moves_to_next_key_and_remembers_it(monkeypatch):
    from src.phrasing import client
    monkeypatch.setattr(client, "_spent", set())
    calls = []

    def ask(key):
        calls.append(key)
        if key == "k1":
            raise _Quota("429 RESOURCE_EXHAUSTED GenerateRequestsPerDayPerProjectPerModel-FreeTier")
        return "ok"

    assert client.with_keys(["k1", "k2"], "m", ask) == "ok"
    assert client.with_keys(["k1", "k2"], "m", ask) == "ok"
    assert calls == ["k1", "k2", "k2"]


def test_per_minute_quota_is_not_a_key_switch(monkeypatch):
    from src.phrasing import client
    monkeypatch.setattr(client, "_spent", set())

    def ask(key):
        raise _Quota("429 RESOURCE_EXHAUSTED GenerateRequestsPerMinutePerProjectPerModel")

    with pytest.raises(_Quota):
        client.with_keys(["k1", "k2"], "m", ask)


def test_keys_from_env_list_then_single(monkeypatch):
    from src.phrasing import client
    monkeypatch.setenv("GEMINI_API_KEYS", "a, b,,a")
    monkeypatch.setenv("GEMINI_API_KEY", "c, d")
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    assert client.api_keys() == ["a", "b", "c", "d"]
