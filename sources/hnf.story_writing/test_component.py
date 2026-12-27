"""Tests for story writing. Run: python -m pytest -q (from this folder)."""

import component as mod

PEOPLE = [{"id": f"p{i}", "role": "writer"} for i in range(1, 7)] + [{"id": "ai", "role": "ai_tool"}]


def react(event, shared=None, max_ideas=1, seed=7):
    return mod.story_writing({"config": {"max_ideas": max_ideas, "max_attempts": 2}, "event": event, "seed": seed,
                              "participants": PEOPLE, "shared_state": shared or {}, "own_event": True, "state": {}})


def accepted(actor, kind, value, offer="x"):
    return {"topic": "action.accepted", "actor_id": actor, "action_type": kind, "payload": value, "offer_id": offer}


def shared_of(result):
    return next(e["state"] for e in result["effects"] if e["type"] == "share")


def test_self_test():
    assert mod.self_test()["ok"]


def test_topics_balanced_and_flow():
    start = react({"topic": "run.started"})
    shared = shared_of(start)
    topics = [r["topic"] for r in shared["story_writing"]["writers"].values()]
    assert sorted(topics) == sorted(mod.TOPICS * 2)
    shared = shared_of(react(accepted("p1", "dat.words", mod.SAMPLE_WORDS), shared))
    asked = react(accepted("p1", "story.generate_idea", mod.BUTTON), shared)
    idea_offer = next(e for e in asked["effects"] if e["type"] == "offer")
    assert idea_offer["actor_id"] == "ai" and idea_offer["actions"][0]["audience"] == ["p1"]
    assert idea_offer["actions"][0]["prompt"].startswith("Write a three-sentence summary of a story about an adventure")
    shared = shared_of(asked)
    got = react(accepted("ai", "ai.idea", "An idea.", idea_offer["id"]), shared)
    story_offer = next(e for e in got["effects"] if e["type"] == "offer")
    assert [a["type"] for a in story_offer["actions"]] == ["story.submit"]  # the one idea is used up
    assert "An idea." in story_offer["actions"][0]["prompt"]
    shared = shared_of(got)
    short = react(accepted("p1", "story.submit", "Too short."), shared)
    assert "Current sentence count: 1" in next(e for e in short["effects"] if e["type"] == "offer")["actions"][0]["prompt"]
    kept = react(accepted("p1", "story.submit", "Still short."), shared_of(short))  # max_attempts reached
    rating = next(e for e in kept["effects"] if e["type"] == "offer")["actions"][0]
    assert "idea_1_effect" in rating["schema"]["required"]


def test_ratings_round_trip_and_disclosure():
    writers = {f"p{i}": {"topic": mod.TOPICS[i % 3], "ideas": ["Idea."] if i == 1 else [], "requested": 0,
                         "story": f"Story {i}.", "sentences": 8, "attempts": 1, "self_ratings": {}, "dat_words": []}
               for i in range(1, 7)}
    request = {"config": {"part": "ownership", "judges": 2, "model_ref": "default"},
               "authorized_final_state": {"shared": {"story_writing": {"max_ideas": 1, "writers": writers}}}}
    asks = mod.story_ratings(request)["model_requests"]
    assert len(asks) == 2 and sum("profit_author_percent" in s["properties"] for s in
                                  asks[0]["schema"]["properties"].values()) == 1
    replies = {}
    for ask in asks:
        replies[ask["id"]] = {"value": {key: {"own_ideas": 4, "ownership_claim": 6, **(
            {"profit_author_percent": 70} if "profit_author_percent" in s["properties"] else {})}
                                        for key, s in ask["schema"]["properties"].items()}}
    result = mod.story_ratings({**request, "model_replies": replies, "round": 1})
    assert result["value"] == 5.0 and result["details"]["profit_author_percent"] == 70.0
    assert mod.disclosure(0, []) == mod.DISCLOSE_NONE and mod.disclosure(1, []) == mod.DISCLOSE_UNUSED
