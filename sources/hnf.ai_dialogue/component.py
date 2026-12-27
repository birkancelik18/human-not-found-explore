"""AI dialogue (Costello, Pennycook & Rand, 2024): a participant describes a belief, an AI summarises it, the
participant rates the summary, talks with the AI for a few rounds and rates the summary again.

The activity runs the procedure and, before each AI turn, sends the AI participant a private `dialogue.context`
event with what it needs (the passage to summarise, the summary, the pre-rating and the conversation so far). The
partner agent builds the AI's system prompt from its configured text, filling {{conspiracyTheory}} with the summary
and {{userBeliefLevel}} with the pre-rating, as the paper did, and hands the conversation to the model."""

NOTHING = {"effects": []}
TEXT = {"type": "string", "minLength": 1, "maxLength": 8000}
AI_ROLE = "ai"


# Activity ------------------------------------------------------------------------------------------------------

def roles(participants):
    ai = next((p["id"] for p in participants if p.get("role") == AI_ROLE), None)
    human = next((p["id"] for p in participants if p.get("role") != AI_ROLE), None)
    if ai is None or human is None:
        raise ValueError("The AI dialogue needs one participant with the role 'ai' and one other participant.")
    return ai, human


def offer(offer_id, actor, action_type, prompt, schema, sample, audience):
    return {"type": "offer", "id": offer_id, "actor_id": actor, "actions": [
        {"type": action_type, "prompt": prompt, "schema": schema, "sample": sample, "audience": audience}]}


def rating_schema(with_accuracy):
    confidence = {"type": "integer", "minimum": 0, "maximum": 100}
    if not with_accuracy:
        return confidence
    return {"type": "object", "additionalProperties": False, "required": ["confidence", "accurate"],
            "properties": {"confidence": confidence, "accurate": {"type": "string", "enum": ["Yes", "No"]}}}


def context(state):
    return {"type": "emit", "topic": "dialogue.context", "audience": [state["ai"]], "payload": {
        "passage": state["passage"], "conspiracy": state.get("summary", ""), "belief": state.get("pre"),
        "conversation": state.get("conversation", [])}}


def ai_turn(state):
    return [context(state), offer(f"ai{state['ai_turns'] + 1}", state["ai"], "dialogue.message",
                                  "Write your next message in the conversation.", TEXT, "Thank you for sharing.",
                                  [state["human"]])]


def dialogue(request):
    config, event, state = request["config"], request["event"], dict(request["state"])
    if event["topic"] == "run.started":
        ai, human = roles(request["participants"])
        state = {"ai": ai, "human": human, "ai_turns": 0}
        return {"effects": [{"type": "update", "state": state},
                            offer("theory", human, "elicit.theory", config["page_one"], TEXT, "Sample answer.", [])]}
    if not (event["topic"] == "action.accepted" and request["own_event"]):
        return NOTHING
    kind, value, actor = event["action_type"], event.get("payload"), event["actor_id"]
    effects = []
    if kind == "elicit.theory":
        state["theory"] = value
        effects.append(offer("evidence", state["human"], "elicit.evidence",
                             config["page_two"].replace("[RESPONSE]", f'"{value}"'), TEXT, "Sample answer.", []))
    elif kind == "elicit.evidence":
        # ponytail: both answers form the passage and the first user message; the paper's exact piping is unverified.
        state["passage"] = f"{state['theory']}\n\n{value}"
        effects += [context(state), offer("summary", state["ai"], "dialogue.summary",
                                          "Summarise the participant's passage.", TEXT, "Sample summary.", [])]
    elif kind == "dialogue.summary":
        state["summary"] = value
        effects.append(offer("pre", state["human"], "belief.pre", rating_text(config, value, True),
                             rating_schema(True), {"confidence": 75, "accurate": "Yes"}, []))
    elif kind == "belief.pre":
        state["pre"] = value["confidence"]
        state["conversation"] = [{"role": "user", "content": state["passage"]}]
        effects += ai_turn(state)
    elif kind == "dialogue.message" and actor == state["ai"]:
        state["ai_turns"] += 1
        state["conversation"] = state["conversation"] + [{"role": "assistant", "content": value}]
        if state["ai_turns"] >= config["rounds"]:
            effects.append(offer("post", state["human"], "belief.post", rating_text(config, state["summary"], False),
                                 rating_schema(False), 75, []))
        else:
            intro = config["chat_intro"] + "\n" if state["ai_turns"] == 1 else ""
            effects.append(offer(f"reply{state['ai_turns']}", state["human"], "dialogue.message",
                                 f"{intro}The AI wrote:\n{value}\n\nRound {state['ai_turns']} of {config['rounds']}. "
                                 "Write your reply to the AI.", TEXT, "Sample reply.", [state["ai"]]))
    elif kind == "dialogue.message":
        state["conversation"] = state["conversation"] + [{"role": "user", "content": value}]
        effects += ai_turn(state)
    elif kind == "belief.post":
        state["post"] = value
        effects.append({"type": "finish"})
    else:
        return NOTHING
    return {"effects": [{"type": "update", "state": state}] + effects}


def rating_text(config, statement, with_accuracy):
    text = f'Statement: "{statement}"\n{config["rating_prompt"]}'
    return text + f"\nAlso answer: {config['accuracy_prompt']} (Yes or No)" if with_accuracy else text


# Partner agent -------------------------------------------------------------------------------------------------

def filler(schema):
    """A schema-valid answer, without a model, for offers that are not part of the dialogue (e.g. a questionnaire)."""
    if schema.get("enum"):
        return schema["enum"][0]
    kind = schema.get("type")
    if kind == "object":
        return {key: filler(schema["properties"].get(key, {})) for key in schema.get("required", [])}
    if kind in ("integer", "number"):
        return schema.get("minimum", 0)
    if kind == "boolean":
        return False
    if kind == "array":
        return [filler(schema.get("items", {})) for _ in range(schema.get("minItems", 0))]
    return "Not applicable: I am the AI conversation partner."


def latest_context(observation):
    for item in reversed(observation.get("memory", [])):
        if item.get("topic") == "dialogue.context" and isinstance(item.get("payload"), dict):
            return item["payload"]
    raise ValueError("The AI partner found no dialogue.context event in its memory; raise max_memory_events.")


def fill(template, conspiracy, belief):
    return template.replace("{{conspiracyTheory}}", conspiracy).replace("{{userBeliefLevel}}", str(belief))


def partner(request):
    config, observation, invocation = request["config"], request["observation"], request["invocation_id"]
    action = observation["allowed_actions"][0]
    if action["type"] == "dialogue.summary":
        found = latest_context(observation)
        return {"invocation_id": invocation, "request_model": True, "system": config["summary_prompt"][:8000],
                "context": {"passage": found["passage"]}, "action_prompt": "Write the summary."}
    if action["type"] == "dialogue.message":
        found = latest_context(observation)
        return {"invocation_id": invocation, "request_model": True,
                "system": fill(config["system_prompt"], found["conspiracy"], found["belief"])[:8000],
                "context": {"conversation": found["conversation"]},
                "action_prompt": "Write your next message to the user."}
    return {"invocation_id": invocation, "action_type": action["type"], "payload": filler(action["schema"])}


# Measures ------------------------------------------------------------------------------------------------------

def ratings(request):
    """Per participant: (pre confidence, said the summary is accurate, post confidence)."""
    pre, post = {}, {}
    for record in request["authorized_events"]:
        if record["event_type"] != "action_applied":
            continue
        kind, value = record["payload"]["action_type"], record["payload"]["value"]
        if kind == "belief.pre":
            pre[record["actor_id"]] = value
        elif kind == "belief.post":
            post[record["actor_id"]] = value
    return {actor: (pre[actor]["confidence"], pre[actor]["accurate"] == "Yes", post[actor])
            for actor in sorted(set(pre) & set(post))}


def retained(rows, exclusions):
    return {actor: row for actor, row in rows.items() if not exclusions or (row[0] >= 50 and row[1])}


def mean(values):
    return round(sum(values) / len(values), 6) if values else None


def missing(reason):
    return {"status": "missing", "value": None, "details": {"reason": reason}}


def belief_change(request):
    config = request["config"]
    rows = ratings(request)
    kept = retained(rows, config["exclusions"])
    details = {"n_rated": len(rows), "n_retained": len(kept),
               "by_participant": {a: {"pre": r[0], "accurate": r[1], "post": r[2]} for a, r in rows.items()}}
    if not rows:
        return missing("No participant rated the summary before and after the conversation (the run did not finish it).")
    if config["output"] == "retained":
        return {"status": "ok", "value": len(kept), "unit": "participants", "details": details}
    if not kept:
        return missing("No participant rated the summary before and after" +
                       (" and met the exclusion rules." if config["exclusions"] else "."))
    details["pre_mean"], details["post_mean"] = mean([r[0] for r in kept.values()]), mean([r[2] for r in kept.values()])
    if config["output"] == "change":
        return {"status": "ok", "value": mean([r[2] - r[0] for r in kept.values()]), "unit": "points (post - pre)",
                "details": details}
    if config["output"] == "below_50":
        return {"status": "ok", "value": mean([r[2] < 50 for r in kept.values()]), "unit": "share below 50 after",
                "details": details}
    changes = [100 * (r[2] - r[0]) / r[0] for r in kept.values() if r[0] > 0]
    if not changes:
        return missing("Every retained participant rated 0 before, so the percent change is undefined.")
    return {"status": "ok", "value": mean(changes), "unit": "% change relative to pre", "details": details}


def scale_answers(request, step, people):
    latest = {}
    for record in request["authorized_events"]:
        if (record["event_type"] == "action_applied" and record["step_id"] == step and record["actor_id"] in people
                and record["payload"]["action_type"] == "questionnaire.answers"):
            latest[record["actor_id"]] = {k: v for k, v in record["payload"]["value"].items() if type(v) is int}
    return latest


def bcti_change(request):
    config = request["config"]
    people = {p["id"] for p in request["experiment"]["participants"] if p.get("role") != AI_ROLE}
    if config["exclusions"]:
        people &= set(retained(ratings(request), True))
    before = scale_answers(request, config["before_step"], people)
    after = scale_answers(request, config["after_step"], people)
    per_person = {}
    for actor in sorted(set(before) & set(after)):
        items = set(before[actor]) & set(after[actor])
        if items:
            per_person[actor] = {"before": mean([before[actor][k] for k in items]),
                                 "after": mean([after[actor][k] for k in items])}
    if not per_person:
        return missing("No retained participant answered the inventory in both steps.")
    value = mean([row["after"] - row["before"] for row in per_person.values()])
    return {"status": "ok", "value": value, "unit": "points (post - pre, mean over items)",
            "details": {"n": len(per_person), "by_participant": per_person}}


def self_test():
    system = partner({"invocation_id": "i", "config": {"system_prompt": "that {{conspiracyTheory}} as {{userBeliefLevel}}",
                                                       "summary_prompt": "S", "model_ref": "default"},
                      "observation": {"memory": [{"topic": "dialogue.context", "payload": {
                          "passage": "p", "conspiracy": "X.", "belief": 80, "conversation": []}}],
                          "allowed_actions": [{"type": "dialogue.message", "schema": TEXT}]}})["system"]
    return {"ok": system == "that X. as 80" and filler({"type": "object", "required": ["a"],
                                                        "properties": {"a": {"type": "integer", "minimum": 0}}}) == {"a": 0}}
