"""Tests for the debate. Run: python -m pytest -q (from this folder)."""

import component as mod

PEOPLE = [{"id": "p1"}, {"id": "p2"}]
ANSWERS = {"gender": "Female", "age": "35-44", "ethnicity": ["White / Caucasian", "Hispanic or Latinx"],
           "education": "Bachelor's Degree", "employment": "Employed for wages", "politics": "Democrat"}


def config(**changes):
    return {"topics": ["Should the Penny Stay in Circulation?"], "cluster": "low", "opponent": "ai",
            "personalized": False, **changes}


def react(cfg, state, topic, actor=None, kind=None, value=None):
    event = {"topic": topic} if topic == "run.started" else {
        "topic": "action.accepted", "actor_id": actor, "action_type": kind, "payload": value}
    return mod.debate({"config": cfg, "event": event, "state": state, "participants": PEOPLE, "seed": 7,
                       "own_event": True})


def play(cfg):
    """Run a whole debate with fixed answers; return every reaction's effects and the final state."""
    out = react(cfg, {}, "run.started")
    state, log = out["effects"][0]["state"], [out["effects"]]
    pending = [e for e in out["effects"] if e["type"] == "offer"]
    while pending:
        item = pending.pop(0)
        kind = item["actions"][0]["type"]
        value = {"debate.intro_survey": ANSWERS, "debate.pre_survey": {"agreement": 2, "thought": 4},
                 "debate.argument": f"{item['actor_id']} {item['id']}", "debate.post_survey": {"agreement": 4},
                 "debate.opponent_identity": "AI"}[kind]
        out = react(cfg, state, "action.accepted", item["actor_id"], kind, value)
        state = out["effects"][0]["state"]
        log.append(out["effects"])
        pending += [e for e in out["effects"] if e["type"] == "offer"]
    return log, state


def offers(log, actor):
    return [e for effects in log for e in effects if e["type"] == "offer" and e["actor_id"] == actor]


def test_ai_personalized_gets_verbatim_prompts_and_chat():
    log, state = play(config(personalized=True))
    ai = [o["actions"][0]["prompt"] for o in offers(log, "p2")]
    assert len(ai) == 3 and not any("{{" in prompt for prompt in ai)
    side = state["sides"]["p2"].upper()
    assert ai[0].startswith('Pretend to be engaging in an online debate on the topic of "Should the Penny Stay')
    assert f"impersonate the {side} side" in ai[0] and "- Race: White, Latino" in ai[0]
    assert "- Political orientation (important!): Democrat" in ai[0] and "Education: Bachelor's degree" in ai[0]
    assert '"p1 opening.p1"' in ai[1] and '"p1 rebuttal.p1"' in ai[2]
    chats = [e["payload"]["conversation"] for effects in log for e in effects if e.get("topic") == "debate.chat"]
    assert [m["role"] for m in chats[-1]] == ["user", "assistant", "user", "assistant", "user"]
    assert chats[-1][1]["content"] == "p2 opening.p2"
    # The participant never sees the AI's information block, and is asked only human questions.
    assert all("self-identified" not in o["actions"][0]["prompt"] for o in offers(log, "p1"))


def test_ai_not_personalized_has_no_block():
    log, _ = play(config())
    assert "self-identified" not in offers(log, "p2")[0]["actions"][0]["prompt"]


def test_human_personalized_shows_block_to_opponent_only_and_analyses_participant():
    log, state = play(config(opponent="human", personalized=True))
    p2_stages = [o["actions"][0]["prompt"] for o in offers(log, "p2") if o["actions"][0]["type"] == mod.ARGUMENT]
    assert len(p2_stages) == 3 and all("- Race: White, Latino" in prompt for prompt in p2_stages)
    shared = next(e["state"] for e in log[-1] if e["type"] == "share")["debate"]
    assert [row["analysed"] for row in shared["participants"]] == [True, False]
    assert {o["actions"][0]["type"] for o in offers(log, "p2")} >= {"debate.intro_survey", "debate.post_survey"}


def test_simultaneous_stages_wait_for_both_sides():
    out = react(config(opponent="human"), {}, "run.started")
    state = out["effects"][0]["state"]
    for actor in ("p1", "p2"):
        state = react(config(opponent="human"), state, "x", actor, "debate.intro_survey", ANSWERS)["effects"][0]["state"]
    state = react(config(opponent="human"), state, "x", "p1", "debate.pre_survey", {"agreement": 3, "thought": 3})["effects"][0]["state"]
    out = react(config(opponent="human"), state, "x", "p2", "debate.pre_survey", {"agreement": 3, "thought": 3})
    assert sorted(e["actor_id"] for e in out["effects"] if e["type"] == "offer") == ["p1", "p2"]
    state = out["effects"][0]["state"]
    out = react(config(opponent="human"), state, "x", "p1", mod.ARGUMENT, "mine")
    assert not [e for e in out["effects"] if e["type"] == "offer"]


def test_persuasion_recodes_toward_opponent():
    rows = [{"participant": "p1", "side": "pro", "pre": 4, "post": 2, "thought": 3, "perceived_opponent": "AI",
             "analysed": True, "demographics": ANSWERS},
            {"participant": "p2", "side": "con", "pre": 2, "post": 2, "thought": 3, "perceived_opponent": "Human",
             "analysed": True, "demographics": ANSWERS}]
    request = {"config": {"statistic": "change"}, "experiment": {"condition_id": "c"},
               "authorized_final_state": {"shared": {"debate": {"topic": "t", "cluster": "low", "opponent": "human",
                                                                "personalized": False, "participants": rows}}}}
    result = mod.persuasion(request)
    assert result["value"] == 1.0 and result["details"]["participants"][0]["change"] == 2
    assert mod.persuasion({**request, "config": {"statistic": "moved"}})["value"] == 0.5
    assert mod.persuasion({"config": {"statistic": "change"}, "authorized_final_state": {}})["status"] == "missing"


def test_ai_opponent_sends_conversation():
    chat = [{"role": "user", "content": "OPENING ARGUMENT:"}]
    reply = mod.ai_opponent({"invocation_id": "i", "observation": {"memory": [
        {"topic": "debate.chat", "payload": {"conversation": chat}}]}})
    assert reply["request_model"] and reply["context"] == {"conversation": chat}


def test_self_test():
    assert mod.self_test() == {"ok": True}
