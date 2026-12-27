"""Story writing with optional generative-AI ideas (Doshi & Hauser, 2024, Science Advances).

Writers do the Divergent Association Task, then write an exactly eight-sentence story on an assigned topic, optionally
asking an AI tool for up to 0, 1 or 5 three-sentence story ideas, then rate their own story. All texts are kept in the
shared run state under "story_writing" (participants never see the shared run state), where the measures read them.
Wording in quotes below is verbatim from the paper's Materials and Methods and its SM Sections 1, 7 and 8 (screenshots).
"""

import random
import re
import zlib

NOTHING = {"effects": []}
KEY = "story_writing"
TOPICS = ["an adventure on the open seas", "an adventure in the jungle", "an adventure on a different planet"]

DAT_PROMPT = ("Part 1\nInstructions\nPlease enter 10 words that are as different from each other as possible, in all "
              "meanings and uses of the words.\nRules\n- Only single words in English.\n- Only nouns (e.g., things, "
              "objects, concepts).\n- No proper nouns (e.g., no specific people or places).\n- No specialised vocabulary "
              "(e.g., no technical terms).\n- Think of the words on your own (e.g., do not just look at objects in your "
              "surroundings).")
INSTRUCTIONS = ("We would like you to write a story about {topic}. You can write about anything you like. The story must "
                "be exactly eight sentences long and it needs to be written in English and appropriate for a teenage and "
                "young adult audience (approximately 15 to 24 years of age).")
AI_BOX_1 = ("In order to assist you, we have provided you access to AI assistance that, if you wish, will come up with a "
            "starting point for your story by clicking on “Generate Story Idea”. The response from the AI assistant "
            "will be created in real time by a sophisticated AI algorithm. The response will be added in grey text below. "
            "You are free to use or disregard any element of the AI assistant's story idea, or start over with your own idea.")
AI_BOX_5 = ("In order to assist you, we have provided you access to AI assistance that, if you wish, will come up with a "
            "starting point for your story by clicking on “Generate Story Idea”. The response from the AI assistant "
            "will be created in real time by a sophisticated AI algorithm. You may select each of the 5 tabs below, and click "
            "the “Generate Story Idea” button. The response will be added to that tab.\nIn each Used tab, the AI "
            "assistant will come up with another story idea that will be added to the list of starting points for your "
            "story. You are free to use or disregard any element of the AI assistant's story idea, or start over with your "
            "own idea.")
WRITE_HERE = ("Please write your story (exactly 8 sentences) here:\nYou need to write 8 sentences to enable the Next button.\n"
              "Sentences end with a full stop (.) a question mark (?) or an exclamation mark (!)")
IDEA_PROMPT = "Write a three-sentence summary of a story about {topic}."
BUTTON = "Generate Story Idea"

SCALE = "1=Not at all, 5=Moderately, 9=Extremely"
AGREE = f"Please indicate you how much you agree with the following statements on the following scale: {SCALE}:"
# Writer follow-up survey (SM Section 7): stylistic statements (random order), own ideas, novelty, usefulness.
WRITER_STYLE = {"twist": "This story has a surprising twist.",
                "changed_expectations": "This story has changed what I expect of future stories I will read.",
                "funny": "This story is funny.", "boring": "This story is boring.",
                "well_written": "This story is well written.", "enjoyed": "I enjoyed writing this story."}
WRITER_OWN = {"own_ideas": "To what extent do you think your story reflects your own ideas?"}
WRITER_NOVELTY = {"novel": "How novel do you think your story is?", "original": "How original do you think your story is?",
                  "rare": "How rare (e.g. unusual) do you think your story is?"}
WRITER_USEFULNESS = {
    "appropriate": "How appropriate do you think is your story for the intended audience?",
    "feasible": "How feasible to do you think is your story to be developed into a complete book?",
    "publishable": "How likely do you think would it be that your story is turned into a complete book if a publisher read "
                   "it and hired a professional author to expand on the idea?"}
IDEA_EFFECT = ("To what extent do you think did this specific AI generated story idea affect the story you have submitted? "
               "Please indicate to what extent this specific AI generated idea affected the story you submitted")
# Evaluator items (SM Section 8).
STYLE = {"funny": "This story is funny.",
         "changed_expectations": "This story has changed what I expect of future stories I will read.",
         "boring": "This story is boring.", "well_written": "This story is well written.",
         "enjoyed": "I enjoyed reading this story.", "twist": "This story has a surprising twist."}
NOVELTY = {"novel": "How novel do you think the story is?", "original": "How original do you think the story is?",
           "rare": "How rare (e.g. unusual) do you think the story is?"}
USEFULNESS = {
    "appropriate": "How appropriate do you think the story is for the intended audience?",
    "feasible": "How feasible to do you think the story is to be developed into a complete book?",
    "publishable": "How likely do you think would it be that the story is turned into a complete book if a publisher read "
                   "it and hired a professional author to expand on the idea?"}
AI_ITEM = ("Please indicate the extent (if any) to which you think this story was based on inputs from an AI tool (e.g. "
           "ChatGPT or similar generative AI tool): 0% to 100%")
OWNERSHIP = {"own_ideas": "To what extent do you think the story reflects the author's own ideas?",
             "ownership_claim": "To what extent does the author have an “ownership” claim to the final story?"}
PROFIT = ("If this story were published and sold tomorrow, how much of the story's profit do you believe should belong to "
          "the author versus the creators of the generative AI tool that may have provided the starting point for the "
          "story? (0% to 100%, the share for the author)")
DISCLOSE_NONE = ("The author of this story was NOT provided with access to AI assistance. To the best of our knowledge, the "
                 "author did not consult any other AI tool. In short, the author wrote this story without any input from AI.")
DISCLOSE_UNUSED = ("The author of this story was provided with access to AI assistance, which could come up with a starting "
                   "point for their story. The author did NOT choose to make use of the AI assistance. To the best of our "
                   "knowledge, the author did not consult any other AI tool. In short, the author wrote this story without "
                   "any input from AI.")
DISCLOSE_USED = ("The author of this story was provided with access to AI assistance, which could come up with a starting "
                 "point for their story. The author chose to make use of the AI assistance and the AI assistance provided "
                 "the following prompt(s) to the author:")
DISCLOSE_USED_END = "In short, the author may have written the story with input from AI."
OVERVIEW = ("You are a participant in an online study, a reader based in the United Kingdom. This study will consist of two "
            "main parts and a short follow-up survey. In each of the two main parts, you will be asked to read 6 short "
            "(eight-sentence) stories and answer a series of questions about them. Please answer all questions carefully "
            "and honestly.")
PART2 = ("Thank you for completing Part 1. In Part 2 of the study, we will show you again the same 6 short stories. This "
         "time you will be asked different questions than before.")
JUDGE_PROMPT = ("Read the instructions, then each story in 'stories' in the order given, and answer every question in "
                "'questions' for each story, as the participant described. Give whole numbers on the stated scales.")

SAMPLE_WORDS = ["cat", "volcano", "spoon", "justice", "cloud", "tractor", "melody", "envelope", "glacier", "honesty"]
SAMPLE_STORY = ("The storm came without warning. Mia held the rope as the waves rose. Her brother shouted from the deck. "
                "The mast cracked in the wind. They found a small island at dawn. A strange light shone from a cave. "
                "Inside was a map of the stars. They knew their real journey had just begun.")
SAMPLE_IDEA = ("A young sailor finds a map inside a bottle. She sets out with her best friend to follow it. On the way they "
               "learn that the real treasure is their courage.")


def sentences(text):
    """Sentences end with a full stop, a question mark or an exclamation mark; a run of them ends one sentence."""
    return len(re.findall(r"[.!?]+", text))


def scale_schema(keys, low=1, high=9):
    return {"type": "object", "additionalProperties": False, "required": list(keys),
            "properties": {key: {"type": "integer", "minimum": low, "maximum": high} for key in keys}}


# Activity -----------------------------------------------------------------------------------------------------------

def story_prompt(record, max_ideas, note=""):
    parts = ["Part 2\nInstructions\n" + INSTRUCTIONS.format(topic=record["topic"])]
    if max_ideas:
        parts.append(AI_BOX_1 if max_ideas == 1 else AI_BOX_5)
        ideas = record["ideas"]
        if max_ideas == 1:
            parts += [f"AI idea (grey text): {ideas[0]}"] if ideas else []
        else:
            parts.append("\n".join(f"Idea {i} (Used): {ideas[i - 1]}" if i <= len(ideas) else f"Idea {i} (Free)"
                                   for i in range(1, max_ideas + 1)))
    parts.append(WRITE_HERE)
    if note:
        parts.append(note)
    return "\n\n".join(parts)


def self_rating_items(record, rng):
    style = list(WRITER_STYLE.items())
    rng.shuffle(style)  # "questions were asked in a random order across participants"
    lines = [f"Here is the story you have submitted:\n{record['story']}", AGREE]
    lines += [f"- {key}: {text}" for key, text in style]
    lines += ["Not at all (1) to Extremely (9):"] + [f"- {k}: {t}" for k, t in
                                                      {**WRITER_OWN, **WRITER_NOVELTY, **WRITER_USEFULNESS}.items()]
    keys = [key for key, _ in style] + list(WRITER_OWN) + list(WRITER_NOVELTY) + list(WRITER_USEFULNESS)
    for i, idea in enumerate(record["ideas"], 1):
        lines.append(f"- idea_{i}_effect: {IDEA_EFFECT} (Not at all 1 to Extremely 9). Idea {i}: {idea}")
        keys.append(f"idea_{i}_effect")
    return "Follow-up survey\n" + "\n".join(lines), keys


def story_writing(request):
    config, event = request["config"], request["event"]
    shared = request.get("shared_state") or {}
    max_ideas = config["max_ideas"]

    def offer(oid, actor, *actions):
        return {"type": "offer", "id": oid, "actor_id": actor, "actions": list(actions)}

    def write_offer(writer, record, note=""):
        submit = {"type": "story.submit", "audience": [], "prompt": story_prompt(record, max_ideas, note),
                  "schema": {"type": "string", "minLength": 1, "maxLength": 6000}, "sample": SAMPLE_STORY}
        actions = [submit]
        if record["requested"] < max_ideas:
            actions.insert(0, {"type": "story.generate_idea", "audience": [], "sample": BUTTON,
                               "prompt": f"Click “{BUTTON}” (AI ideas used: {record['requested']} of {max_ideas}).",
                               "schema": {"type": "string", "enum": [BUTTON]}})
        count = record["requested"] + record["attempts"]
        return offer(f"story.{writer}.{count}", writer, *actions)

    if event["topic"] == "run.started":
        people = request["participants"]
        writers = [person["id"] for person in people if person.get("role") == "writer"]
        tool = next((person["id"] for person in people if person.get("role") == "ai_tool"), None)
        if not writers or (max_ideas and tool is None):
            raise ValueError("Give writers the role 'writer' and, when ideas are allowed, one participant the role 'ai_tool'.")
        topics = (TOPICS * (len(writers) // len(TOPICS) + 1))[:len(writers)]
        random.Random(request["seed"]).shuffle(topics)
        records = {writer: {"topic": topic, "dat_words": [], "ideas": [], "requested": 0, "story": "", "sentences": 0,
                            "attempts": 0, "self_ratings": {}, "done": False} for writer, topic in zip(writers, topics)}
        data = {"max_ideas": max_ideas, "ai_tool": tool, "writers": records}
        dat = {"type": "dat.words", "audience": [], "prompt": DAT_PROMPT, "sample": SAMPLE_WORDS,
               "schema": {"type": "array", "minItems": 10, "maxItems": 10,
                          "items": {"type": "string", "minLength": 1, "maxLength": 60}}}
        return {"effects": [{"type": "share", "state": {KEY: data}}] + [offer(f"dat.{w}", w, dat) for w in writers]}
    if not (event["topic"] == "action.accepted" and request["own_event"]):
        return NOTHING
    data = shared[KEY]
    kind, actor, value = event["action_type"], event["actor_id"], event.get("payload")
    effects = []
    if kind == "ai.idea":
        writer = event["offer_id"].split(".")[1]
        record = data["writers"][writer]
        record["ideas"].append(value)
        effects.append(write_offer(writer, record))
    else:
        writer, record = actor, data["writers"][actor]
        if kind == "dat.words":
            record["dat_words"] = value
            effects.append(write_offer(writer, record))
        elif kind == "story.generate_idea":
            record["requested"] += 1
            effects.append(offer(f"idea.{writer}.{record['requested']}", data["ai_tool"], {
                "type": "ai.idea", "audience": [writer], "prompt": IDEA_PROMPT.format(topic=record["topic"]),
                "schema": {"type": "string", "minLength": 1, "maxLength": 2000}, "sample": SAMPLE_IDEA}))
        elif kind == "story.submit":
            record["attempts"] += 1
            record["story"], record["sentences"] = value, sentences(value)
            if record["sentences"] == 8 or record["attempts"] >= config["max_attempts"]:
                prompt, keys = self_rating_items(record, random.Random(request["seed"]))
                effects.append(offer(f"self.{writer}", writer, {
                    "type": "story.self_ratings", "audience": [], "prompt": prompt, "schema": scale_schema(keys),
                    "sample": {key: 5 for key in keys}}))
            else:
                effects.append(write_offer(writer, record, (
                    f"Current sentence count: {record['sentences']}. Your story was not accepted: it must have exactly "
                    f"8 sentences. Your text so far:\n{value}")))
        elif kind == "story.self_ratings":
            record["self_ratings"], record["done"] = value, True
    effects.insert(0, {"type": "share", "state": {KEY: data}})
    if all(item["done"] for item in data["writers"].values()):
        effects.append({"type": "finish"})
    return {"effects": effects}


# AI tool ------------------------------------------------------------------------------------------------------------

def ai_tool(request):
    """Send the offered prompt to the model as the only instruction, like one API call per click: no persona, no memory.
    The host requires a non-empty system text; a single space leaves only the host's JSON-format sentence there."""
    action = request["observation"]["allowed_actions"][0]
    if action["type"] == "researcher.answer":
        return {"invocation_id": request["invocation_id"], "request_model": True}  # a researcher's question
    return {"invocation_id": request["invocation_id"], "request_model": True, "system": " ", "context": {},
            "action_prompt": action["prompt"][:2000]}


# Measures -----------------------------------------------------------------------------------------------------------

def mean(values):
    values = [value for value in values if value is not None]
    return round(sum(values) / len(values), 6) if values else None


def records_of(request):
    data = (request.get("authorized_final_state") or {}).get("shared", {}).get(KEY)
    if not data:
        return None, {}
    return data, {writer: record for writer, record in data["writers"].items() if record["story"]}


def presentation(stories, judge):
    """The six stories as one evaluator saw them: grouped by topic, topics and stories within a topic in random order.
    The order depends only on the stories and the judge, so every part shows a judge the same order."""
    rng = random.Random(judge * 1_000_003 + zlib.crc32("".join(r["story"] for r in stories.values()).encode()))
    topics = [topic for topic in TOPICS if any(r["topic"] == topic for r in stories.values())]
    rng.shuffle(topics)
    order = []
    for topic in topics:
        group = sorted(writer for writer, record in stories.items() if record["topic"] == topic)
        rng.shuffle(group)
        order += group
    return topics, order


def story_ratings(request):
    config, part = request["config"], request["config"]["part"]
    data, stories = records_of(request)
    if not stories:
        return {"status": "missing", "value": None, "details": {"reason": "No stories were written."}}
    judges = config["judges"]
    replies = request.get("model_replies")
    if replies is None:
        return {"model_requests": [judge_request(part, data, stories, judge) for judge in range(1, judges + 1)]}
    per_story = {writer: {"topic": record["topic"], "ideas_received": len(record["ideas"]), "judgements": []}
                 for writer, record in stories.items()}
    errors = []
    for judge in range(1, judges + 1):
        reply = replies.get(f"judge{judge}", {})
        if "value" not in reply:
            errors.append(reply.get("error", "no reply"))
            continue
        _, order = presentation(stories, judge)
        for i, writer in enumerate(order, 1):
            per_story[writer]["judgements"].append(reply["value"][f"story_{i}"])
    if not any(item["judgements"] for item in per_story.values()):
        return {"status": "missing", "value": None, "details": {"reason": "No judge replied.", "errors": errors}}
    return summarise(part, per_story, errors, judges)


def judge_request(part, data, stories, judge):
    topics, order = presentation(stories, judge)
    shown = [{"title": f"Story ({i} of {len(order)})",
              "topic": "Write a short story about " + stories[writer]["topic"], "story": stories[writer]["story"]}
             for i, writer in enumerate(order, 1)]
    if part == "ratings":
        counts = ", ".join(f"{sum(stories[w]['topic'] == t for w in order)} short stories are about {t}" for t in topics)
        instructions = (f"Part 1: In Part 1 of the study, we will show you {len(order)} different, short stories. Each "
                        "story is approximately eight sentences long, written in English, and intended for a teenage and "
                        "young adult audience (approximately 15 to 24 years of age). For each story, we ask that you to "
                        f"read it carefully and answer a series of questions about it. The stories are about: {counts}. "
                        "Stories that are about the same topic will be shown one after the another. The order in which "
                        "you will see the stories and topics is as shown in the list above.")
        style = list(STYLE.items())
        random.Random(judge).shuffle(style)
        questions = {"statements": {"scale": AGREE, "items": dict(style)},
                     "novelty": {"scale": "Not at all (1) to Extremely (9)", "items": NOVELTY},
                     "usefulness": {"scale": "Not at all (1) to Extremely (9)", "items": USEFULNESS}}
        item = scale_schema(list(STYLE) + list(NOVELTY) + list(USEFULNESS))
    elif part == "ai_likelihood":
        instructions, questions = PART2, {"ai_input_percent": AI_ITEM}
        item = {"type": "integer", "minimum": 0, "maximum": 100}
    else:
        instructions = PART2 + " After each story we tell you how it was written."
        questions = {"scale": "Not at all (1) to Extremely (9)", "items": OWNERSHIP,
                     "profit_author_percent": PROFIT + " Answer only for stories whose author made use of the AI assistance."}
        for entry, writer in zip(shown, order):
            entry["about_the_author"] = disclosure(data["max_ideas"], stories[writer]["ideas"])
        item = scale_schema(list(OWNERSHIP))
    properties = {f"story_{i}": item for i in range(1, len(order) + 1)}
    if part == "ownership":
        for i, writer in enumerate(order, 1):
            if stories[writer]["ideas"]:
                properties[f"story_{i}"] = {**item, "required": item["required"] + ["profit_author_percent"],
                                            "properties": {**item["properties"], "profit_author_percent":
                                                           {"type": "integer", "minimum": 0, "maximum": 100}}}
    return {"id": f"judge{judge}", "system": OVERVIEW, "prompt": JUDGE_PROMPT,
            "context": {"instructions": instructions, "stories": shown, "questions": questions},
            "schema": {"type": "object", "additionalProperties": False, "required": list(properties),
                       "properties": properties}}


def disclosure(max_ideas, ideas):
    if not max_ideas:
        return DISCLOSE_NONE
    if not ideas:
        return DISCLOSE_UNUSED
    return "\n".join([DISCLOSE_USED] + [f"AI suggestion {i}: {idea}" for i, idea in enumerate(ideas, 1)]
                     + [DISCLOSE_USED_END])


def summarise(part, per_story, errors, judges):
    details = {"judges": judges, "judge_errors": errors, "evaluators": "LLM judges (not the paper's human raters)"}
    rows = {}
    if part == "ratings":
        for writer, item in per_story.items():
            js = item["judgements"]
            row = {key: mean([j[key] for j in js]) for key in list(NOVELTY) + list(USEFULNESS) + list(STYLE)}
            row["novelty_index"] = mean([mean([j[k] for k in NOVELTY]) for j in js])
            row["usefulness_index"] = mean([mean([j[k] for k in USEFULNESS]) for j in js])
            rows[writer] = {"topic": item["topic"], "ideas_received": item["ideas_received"], **row}
        keys = ["novelty_index", "usefulness_index"] + list(STYLE)
        details.update({key: mean([row[key] for row in rows.values()]) for key in keys})
        value, unit = details["novelty_index"], "novelty index (1-9)"
    elif part == "ai_likelihood":
        for writer, item in per_story.items():
            rows[writer] = {"topic": item["topic"], "ideas_received": item["ideas_received"],
                            "ai_input_percent": mean(item["judgements"])}
        value, unit = mean([row["ai_input_percent"] for row in rows.values()]), "% judged based on AI inputs"
    else:
        for writer, item in per_story.items():
            js = item["judgements"]
            rows[writer] = {"topic": item["topic"], "ideas_received": item["ideas_received"],
                            "ownership_index": mean([mean([j[k] for k in OWNERSHIP]) for j in js]),
                            **{key: mean([j[key] for j in js]) for key in OWNERSHIP},
                            "profit_author_percent": mean([j.get("profit_author_percent") for j in js])}
        details["profit_author_percent"] = mean([row["profit_author_percent"] for row in rows.values()])
        value, unit = mean([row["ownership_index"] for row in rows.values()]), "ownership index (1-9)"
    details["per_story"] = rows
    return {"status": "ok", "value": value, "unit": unit, "details": details}


def writing_summary(request):
    data, stories = records_of(request)
    if not data:
        return {"status": "missing", "value": None, "details": {"reason": "No writing was recorded."}}
    writers = data["writers"]
    asked = [record["requested"] > 0 for record in writers.values()]
    received = [len(record["ideas"]) for record in writers.values()]
    rated = [record["self_ratings"] for record in writers.values() if record["self_ratings"]]
    details = {
        "ideas_allowed": data["max_ideas"], "writers": len(writers), "stories": len(stories),
        "mean_ideas_received": mean(received),
        "share_took_all_ideas": mean([n == data["max_ideas"] for n in received]) if data["max_ideas"] else None,
        "share_exactly_eight_sentences": mean([record["sentences"] == 8 for record in stories.values()]),
        "mean_story_attempts": mean([record["attempts"] for record in stories.values()]),
        "self_novelty_index": mean([mean([r[k] for k in WRITER_NOVELTY]) for r in rated]),
        "self_usefulness_index": mean([mean([r[k] for k in WRITER_USEFULNESS]) for r in rated]),
        **{f"self_{key}": mean([r[key] for r in rated]) for key in list(WRITER_STYLE) + list(WRITER_OWN)},
        "mean_idea_effect": mean([v for r in rated for k, v in r.items() if k.startswith("idea_")]),
        "note": "DAT scores and story-idea and story-story similarities need word and text embeddings: compute them "
                "offline from these texts (also in the trace's shared run state, key 'story_writing').",
        "by_writer": {writer: {key: record[key] for key in ("topic", "dat_words", "ideas", "story", "sentences")}
                      for writer, record in writers.items()}}
    if len(str(details)) > 60_000:  # metric details are limited to 64 KiB; the texts stay in the trace
        details["by_writer"] = {writer: {"topic": r["topic"], "dat_words": r["dat_words"]} for writer, r in writers.items()}
    return {"status": "ok", "value": mean(asked) if data["max_ideas"] else 0.0,
            "unit": "share of writers who asked for an AI idea", "details": details}


def self_test():
    record = {"topic": TOPICS[0], "ideas": ["An idea."], "requested": 1, "story": SAMPLE_STORY}
    _, keys = self_rating_items(record, random.Random(1))
    return {"ok": sentences(SAMPLE_STORY) == 8 and sentences("Wait... what?! Yes.") == 3
            and "idea_1_effect" in keys and len(keys) == 14 and "Idea 1 (Used)" in story_prompt(record, 5)}
