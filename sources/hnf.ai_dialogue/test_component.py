"""Tests for the AI dialogue package. Run: python -m pytest -q (from this folder)."""

import json
from pathlib import Path

import component as mod

CONFIG = {s["id"]: {k: v.get("default") for k, v in s["config_schema"]["properties"].items()}
          for s in json.loads((Path(__file__).parent / "manifest.json").read_text())["components"]}
PEOPLE = [{"id": "p1", "role": "participant"}, {"id": "ai", "role": "ai"}]


def react(state, topic, **event):
    return mod.dialogue({"config": CONFIG["hnf.ai_dialogue.dialogue"], "participants": PEOPLE, "state": state,
                         "own_event": True, "event": {"topic": topic, **event}})


def apply(result, state):
    offers = [e for e in result["effects"] if e["type"] == "offer"]
    contexts = [e["payload"] for e in result["effects"] if e["type"] == "emit"]
    state = next((e["state"] for e in result["effects"] if e["type"] == "update"), state)
    return state, offers, contexts


def test_self_test():
    assert mod.self_test()["ok"]


def test_full_dialogue_order_and_context():
    state, offers, _ = apply(react({}, "run.started"), {})
    seen, finished = [], False
    replies = {"elicit.theory": "T", "elicit.evidence": "E", "dialogue.summary": "Claim X.",
               "belief.pre": {"confidence": 80, "accurate": "Yes"}, "belief.post": 40}
    last_context = None
    while offers:
        o = offers[0]
        kind = o["actions"][0]["type"]
        seen.append((o["actor_id"], kind))
        value = replies.get(kind, f"msg{len(seen)}")
        result = react(state, "action.accepted", actor_id=o["actor_id"], action_type=kind, payload=value)
        finished = any(e["type"] == "finish" for e in result["effects"])
        state, offers, contexts = apply(result, state)
        last_context = contexts[-1] if contexts else last_context
        if kind == "elicit.theory":
            assert '"T"' in offers[0]["actions"][0]["prompt"]
    assert finished
    assert [k for _, k in seen] == ["elicit.theory", "elicit.evidence", "dialogue.summary", "belief.pre",
                                    "dialogue.message", "dialogue.message", "dialogue.message", "dialogue.message",
                                    "dialogue.message", "belief.post"]
    assert [a for a, k in seen if k == "dialogue.message"] == ["ai", "p1", "ai", "p1", "ai"]
    assert last_context["conspiracy"] == "Claim X." and last_context["belief"] == 80
    assert last_context["conversation"][0] == {"role": "user", "content": "T\n\nE"}
    assert [m["role"] for m in last_context["conversation"]] == ["user", "assistant", "user", "assistant", "user"]


def test_partner_fills_paper_prompt_and_skips_questionnaires():
    config = {"model_ref": "default", **{k: v for k, v in CONFIG["hnf.ai_dialogue.partner"].items() if k != "model_ref"}}
    memory = [{"topic": "dialogue.context", "payload": {"passage": "P", "conspiracy": "The moon landing was staged.",
                                                         "belief": 85, "conversation": [{"role": "user", "content": "P"}]}}]
    obs = {"memory": memory, "allowed_actions": [{"type": "dialogue.message", "schema": mod.TEXT}]}
    reply = mod.partner({"invocation_id": "i", "config": config, "observation": obs})
    assert "conspiracy theory that The moon landing was staged. You will" in reply["system"]
    assert "endorsed this conspiracy as 85 out of 100" in reply["system"]
    assert "research study" not in reply["system"] and reply["context"]["conversation"][0]["content"] == "P"
    schema = {"type": "object", "required": ["q"], "properties": {"q": {"type": "integer", "minimum": 0, "maximum": 100}}}
    filled = mod.partner({"invocation_id": "i", "config": config,
                          "observation": {"memory": [], "allowed_actions": [{"type": "questionnaire.answers", "schema": schema}]}})
    assert filled["payload"] == {"q": 0} and "request_model" not in filled


def said(actor, kind, value, step="dialogue"):
    return {"event_type": "action_applied", "step_id": step, "actor_id": actor,
            "payload": {"action_type": kind, "value": value}}


EVENTS = [said("p1", "belief.pre", {"confidence": 80, "accurate": "Yes"}), said("p1", "belief.post", 40),
          said("p2", "belief.pre", {"confidence": 40, "accurate": "Yes"}), said("p2", "belief.post", 30),
          said("p3", "belief.pre", {"confidence": 90, "accurate": "No"}), said("p3", "belief.post", 90),
          said("p1", "questionnaire.answers", {"a": 60, "b": 40}, "pre"), said("p1", "questionnaire.answers", {"a": 50, "b": 30}, "post"),
          said("ai", "questionnaire.answers", {"a": 0, "b": 0}, "pre"), said("ai", "questionnaire.answers", {"a": 100, "b": 100}, "post")]


def measure(output, exclusions=True):
    return mod.belief_change({"config": {"output": output, "exclusions": exclusions}, "authorized_events": EVENTS})


def test_belief_change_outputs_and_exclusions():
    assert measure("retained")["value"] == 1 and measure("retained", False)["value"] == 3
    assert measure("change")["value"] == -40 and measure("percent_change")["value"] == -50
    assert measure("below_50")["value"] == 1
    assert measure("change", False)["value"] == round((-40 - 10 + 0) / 3, 6)


def test_bcti_change_leaves_out_ai():
    request = {"config": {"before_step": "pre", "after_step": "post", "exclusions": True}, "authorized_events": EVENTS,
               "experiment": {"participants": [{"id": "p1", "role": "participant"}, {"id": "ai", "role": "ai"}]}}
    assert mod.bcti_change(request)["value"] == -10


def test_unfinished_conversation_is_missing_not_zero_retained():
    result = mod.belief_change({"config": {"output": "retained", "exclusions": True}, "authorized_events": []})
    assert result["status"] == "missing"
