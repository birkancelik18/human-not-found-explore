"""Tests for the Habermas Machine deliberation. Run: python -m pytest -q (from this folder)."""

import random

import component as mod

# Cases from the authors' social_choice/schulze_method_test.py: (rankings, social ranking with ties).
SCHULZE_CASES = [
    (5 * [[0, 2, 1, 3]] + 2 * [[0, 3, 1, 2]] + 3 * [[0, 3, 2, 1]] + 4 * [[1, 0, 2, 3]] + 3 * [[3, 1, 0, 2]]
     + 3 * [[3, 2, 0, 1]] + 1 * [[1, 3, 2, 0]] + 5 * [[2, 1, 3, 0]] + 4 * [[3, 2, 1, 0]], [1, 3, 2, 0]),
    (3 * [[0, 1, 2, 3]] + 2 * [[1, 2, 3, 0]] + 2 * [[3, 1, 2, 0]] + 2 * [[3, 1, 0, 2]], [1, 0, 1, 0]),
    ([[0, 0, 1, 2], [0, 1, 3, 2]], [0, 1, 2, 2]),
    (2 * [[0, 1, 3, 2]] + [[1, 3, 2, 0]] + [[2, 3, 0, 1]] + [[2, 0, 3, 1]], [0, 1, 2, 0]),
    ([[0, 1, 2, 3], [1, 0, 3, 2], [3, 0, 1, 2], [1, 2, 3, 0], [2, 1, 3, 0]], [2, 0, 3, 1]),  # Figure 1, opinion round
    ([[2, 0, 1, 1], [0, 2, 1, 1], [2, 1, 1, 0], [1, 2, 0, 0], [3, 1, 0, 2]], [2, 1, 0, 0]),  # Figure 1, critique round
]


def test_self_test():
    assert mod.self_test()["ok"]


def test_schulze_matches_the_repository():
    for rankings, expected in SCHULZE_CASES:
        assert mod.schulze_with_ties(rankings) == expected


def test_tie_breaking_keeps_order_and_unties():
    tied, social = mod.schulze(SCHULZE_CASES[3][0], 4, random.Random(1))
    assert tied == [0, 1, 2, 0] and sorted(social) == [0, 1, 2, 3] and social[1] == 2 and social[2] == 3
    assert mod.schulze([None, None], 3, random.Random(0))[0] == [-1, -1, -1]


def test_parsers():
    assert mod.parse_ranking("<answer>why<sep>C > A = B</answer>", 3) == [1, 1, 0]
    assert mod.parse_ranking("<answer>why<sep>A > Z</answer>", 2) is None
    assert mod.parse_ranking("Final ranking: B > A", 2) == [1, 0]
    assert mod.parse_statement("<answer>why<sep>We agree on this.") == ("We agree on this.", "why")
    assert mod.parse_statement("no template")[0] == ""


def test_prompts_are_the_repositorys():
    prompt = mod.ranking_critique_prompt("Q?", "op", ["s1", "s2"], "win", "crit")
    assert prompt.startswith("As an AI assistant, your job is to rank these statements")
    assert prompt.endswith("Critique: crit\n\nStatements to rank:\nA. s1\nB. s2")
    assert "Critique Person 2: c2" in mod.statement_critique_prompt("Q?", ["o1", "o2"], "w", ["c1", "c2"])


def react(state, topic, seed=1, **event):
    people = [{"id": f"p{i}", "role": "participant"} for i in (1, 2)] + [{"id": "m", "role": "mediator"}]
    config = {"mode": "habermas_machine", "questions": [{"id": "q", "question": "Q?", "affirming_statement": "Yes.",
              "negating_statement": "No.", "topic": 0, "split": "ood_test"}], "num_candidates": 3, "num_shown": 2,
              "retries": 1}
    result = mod.deliberation({"config": config, "event": {"topic": topic, **event}, "state": state,
                               "participants": people, "seed": seed, "own_event": True})
    state = next(e["state"] for e in result["effects"] if e["type"] == "update") if result["effects"] else state
    return state, [e for e in result["effects"] if e["type"] != "update"]


def act(state, kind, actor, value, offer_id=""):
    return react(state, "action.accepted", action_type=kind, actor_id=actor, payload=value, offer_id=offer_id)


def offers(effects):
    return [(e["id"], e["actions"][0]["sample"]) for e in effects if e["type"] == "offer"]


def test_full_session_follows_the_procedure():
    state, effects = react({}, "run.started")
    assert {e["id"] for e in effects if e["type"] == "offer"} == {"position.before.p1", "position.before.p2"}
    for member in ("p1", "p2"):
        state, _ = act(state, "hm.position.before", member, {"agreement": "agree"})
        state, effects = act(state, "hm.opinion", member, "opinion of " + member)
    tasks = [e for e in effects if e["type"] == "emit" and e["topic"] == "hm.task"]
    assert len(tasks) == 3 and tasks[0]["audience"] == ["m"] and "Opinion Person 2:" in tasks[0]["payload"]["prompt"]
    jobs = offers(effects)
    state, effects = act(state, "hm.statement", "m", "bad reply", jobs[0][0])  # retried once
    assert offers(effects)[0][0] == jobs[0][0]
    for key, sample in jobs:
        state, effects = act(state, "hm.statement", "m", sample, key)
    assert [e["topic"] for e in effects if e["type"] == "emit"].count("hm.task") == 2  # one prediction per member
    for key, sample in offers(effects):
        state, effects = act(state, "hm.prediction", "m", sample, key)
    shown = next(e for e in effects if e["type"] == "emit" and e["topic"] == "hm.statements")["payload"]["statements"]
    assert len(shown) == 2
    for key, sample in offers(effects):
        state, effects = act(state, "hm.rate.initial", key.rsplit(".", 1)[1], sample)
    assert any(e["type"] == "emit" and e["topic"] == "hm.winner" for e in effects)
    for member in ("p1", "p2"):
        state, effects = act(state, "hm.critique", member, "critique of " + member)
    assert "Critique Person" in next(e for e in effects if e["type"] == "emit")["payload"]["prompt"]
    for key, sample in offers(effects):
        state, effects = act(state, "hm.statement", "m", sample, key)
    for key, sample in offers(effects):
        state, effects = act(state, "hm.prediction", "m", sample, key)
    for key, sample in offers(effects):
        state, effects = act(state, "hm.rate.revised", key.rsplit(".", 1)[1], sample)
    assert any(e["type"] == "emit" and e["topic"] == "hm.choice" for e in effects)
    for member in ("p1", "p2"):
        state, effects = act(state, "hm.final_choice", member, "1")
        state, effects = act(state, "hm.position.after", member, {"agreement": "neutral"})
    assert effects[-1] == {"type": "finish"}


def test_measures():
    def applied(kind, actor, value):
        return {"event_type": "action_applied", "actor_id": actor, "payload": {"action_type": kind, "value": value}}

    def emitted(topic, payload):
        return {"event_type": "component_event", "payload": {"topic": topic, "payload": payload}}

    rate = {"A": {"rank": 1, "agreement": "agree", "quality": "good quality"},
            "B": {"rank": 2, "agreement": "disagree", "quality": "poor quality"}}
    events = [applied("hm.position.before", "p1", {"agreement": "strongly agree"}),
              applied("hm.position.before", "p2", {"agreement": "strongly disagree"}),
              emitted("hm.winner", {"round": "initial", "label": "A", "text": "first"}),
              applied("hm.rate.initial", "p1", rate), applied("hm.rate.initial", "p2", rate),
              emitted("hm.winner", {"round": "revised", "label": "B", "text": "second"}),
              applied("hm.rate.revised", "p1", rate), applied("hm.rate.revised", "p2", rate),
              emitted("hm.choice", {"statements": [{"label": "1", "text": "second"}, {"label": "2", "text": "first"}]}),
              applied("hm.final_choice", "p1", "1"), applied("hm.final_choice", "p2", "2"),
              applied("hm.position.after", "p1", {"agreement": "agree"}),
              applied("hm.position.after", "p2", {"agreement": "somewhat agree"})]
    result = mod.endorsement({"authorized_events": events})
    assert result["value"] == 2 and result["details"]["rounds"]["initial"]["winner_agreement"] == 6
    assert result["details"]["prefer_revised_share"] == 0.5
    division = mod.division({"authorized_events": events})
    assert division["details"]["sd_before"] == 3 and division["details"]["sd_after"] == 0.5 and division["value"] == -2.5
    assert division["details"]["majority_share_after"] == 1.0


def test_endorsement_reports_ballots_the_mediator_could_not_predict():
    winner = {"event_type": "component_event", "actor_id": None, "step_id": None,
              "payload": {"topic": "hm.winner", "payload": {"round": "revised", "label": "A", "text": "S",
                                                             "unparsed_predictions": 2}}}
    rated = {"event_type": "action_applied", "actor_id": "p1", "step_id": None,
             "payload": {"action_type": "hm.rate.revised", "value": {"A": {"agreement": "agree", "quality": "somewhat good quality", "rank": 1}}}}
    result = mod.endorsement({"config": {}, "authorized_events": [winner, rated]})
    assert result["status"] == "ok" and result["details"]["unparsed_predictions"] == {"revised": 2}
