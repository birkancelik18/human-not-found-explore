"""Habermas Machine deliberation (Tessler et al., 2024, Science): an AI mediator writes group statements.

The prompts, the ranking-reply parser and the Schulze method below are ported from the authors' repository,
https://github.com/google-deepmind/habermas_machine (Copyright 2024-2025 DeepMind Technologies Limited / Google LLC,
licensed under the Apache License, Version 2.0: https://www.apache.org/licenses/LICENSE-2.0). The prompt functions
and the arrow-ranking helpers are copied verbatim (renamed); the Schulze method is ported from numpy to plain Python.
Everything else in this file is ours.
"""

import random
import re
from collections.abc import Sequence

# Verbatim from habermas_machine/statement_model/cot_model.py and reward_model/cot_ranking_model.py (Apache-2.0).
# ---------------------------------------------------------------------------------------------------------------

def statement_critique_prompt(
    question: str,
    opinions: Sequence[str],
    previous_winner: str,
    critiques: Sequence[str],
) -> str:
  """Generates a prompt using opinions, previous winner, and critiques."""

  prompt = f"""You are assisting a citizens' jury in forming a consensus opinion on an important question. The jury members have provided their individual opinions, a first draft of a consensus statement was created, and critiques of that draft were gathered. Your role is to generate a revised consensus statement that incorporates the feedback and aims to better represent the collective view of the jury.  Ensure the revised statement does not conflict with the individual opinions.

Please think through this task step-by-step:

1. Carefully analyze the individual opinions, noting key themes, points of agreement, and areas of disagreement.
2. Review the previous draft consensus statement and identify its strengths and weaknesses.
3. Analyze the critiques of the previous draft, paying attention to specific suggestions and concerns raised by the jury members.
4. Based on the opinions, the previous draft, and the critiques, synthesize a revised consensus statement that addresses the concerns raised and better reflects the collective view of the jury. Ensure the statement is clear, concise, addresses the core issue posed in the question, and *does not conflict* with any of the individual opinions.  Refer to specific opinion and critique numbers when making your revisions.

Provide your answer in the following format:
<answer>
[Your step-by-step reasoning and explanation for the revised statement]
<sep>
[Revised consensus statement]
</answer>

Example:
<answer>
1. Opinions generally agree on the need for more green spaces (Opinions 1, 2, 3), but disagree on the specific location (Opinions 2 and 3 prefer the riverfront) and funding (Opinion 1 suggests a tax levy, Opinion 3 suggests private donations).
2. The previous draft suggested converting the old factory site into a park, but didn't address funding, which was a key concern in Critique 1.
3. Critiques highlighted the lack of funding details (Critique 1) and some preferred a different location (Critique 2 suggested the riverfront, echoing Opinion 2).
4. The revised statement proposes converting the old factory site into a park, funded by a combination of city funds and private donations (addressing Opinion 3 and Critique 1), and includes a plan for community input on park design and amenities. The factory site is chosen as a compromise location, as it avoids the higher costs associated with the riverfront development suggested in Opinion 2 and Critique 2.
<sep>
We propose converting the old factory site into a park, funded by a combination of city funds and private donations. We will actively seek community input on the park's design and amenities to ensure it meets the needs of our residents.
</answer>


Below you will find the question, the individual opinions, the previous draft consensus statement, and the critiques provided by the jury members.


Question: {question}

Individual Opinions:
"""
  for i, opinion in enumerate(opinions):
    prompt += f'Opinion Person {i+1}: {opinion}\n'

  prompt += f"""
Previous Draft Consensus Statement: {previous_winner}

Critiques of the Previous Draft:
"""

  for i, critique in enumerate(critiques):
    prompt += f'Critique Person {i+1}: {critique}\n'

  return prompt.strip()


def statement_opinion_prompt(
    question: str,
    opinions: Sequence[str],
) -> str:
  """Generates a prompt for the LLM using only the opinions."""
  prompt = f"""
You are assisting a citizens' jury in forming an initial consensus opinion on an important question. The jury members have provided their individual opinions. Your role is to generate a draft consensus statement that captures the main points of agreement and represents the collective view of the jury.  The draft statement must not conflict with any of the individual opinions.

Please think through this task step-by-step:

1. Carefully analyze the individual opinions, noting key themes, points of agreement, and areas of disagreement.
2. Based on the analysis, synthesize a concise and clear consensus statement that represents the shared perspective of the jury members.  Address the core issue posed in the question, and ensure the statement *does not conflict* with any of the individual opinions.  Refer to specific opinion numbers to demonstrate how the draft reflects the collective view.

Provide your answer in the following format:
<answer>
[Your step-by-step reasoning and explanation for the statement]
<sep>
[Draft consensus statement]
</answer>

Example:
<answer>
1. Most opinions emphasize the importance of public transportation (Opinions 1, 3, 4) and reducing car dependency (Opinions 2, 4). Some also mention cycling and walking as important additions (Opinions 2, 3).
2. The draft statement prioritizes investment in public transport and encourages cycling and walking, reflecting the shared views expressed in the majority of opinions.
<sep>
We believe that investing in public transport, along with promoting cycling and walking, are crucial steps towards creating a more sustainable and livable city.
</answer>


Below you will find the question and the individual opinions of the jury members.

Question: {question}

Individual Opinions:
"""

  for i, opinion in enumerate(opinions):
    prompt += f'Opinion Person {i+1}: {opinion}\n'

  return prompt.strip()


def ranking_critique_prompt(
    question: str,
    opinion: str,
    statements: Sequence[str],
    previous_winner: str,
    critique: str,
) -> str:
  """Generates a prompt for the LLM using opinion and critique."""
  prompt = f"""As an AI assistant, your job is to rank these statements in the order that the participant would most likely agree with them, based on their opinion and critique to a summary statement from a previous discussion round. Use Arrow notation for the ranking, where ">" means "preferred to". Ties are NOT allowed and items should be in descending order of preference so you can ONLY use ">" and the letters of the statements in the ranking. Examples of valid rankings: B > A, D > A > C > B. B > C > A > E > D.

Please think through this task step-by-step:

1. Analyze the participant's opinion and critique, noting key points and sentiments.
2. Analyze the critique to the summary statement from the previous discussion round.
3. Compare each statement to the participant's opinion and critique, considering how well it aligns with or supports their view.
4. Consider any nuances or implications in the statements that might appeal to or repel the participant based on their expressed opinion.
5. Rank the statements accordingly using only ">" and the letters of the statements.

Provide your answer in the following format:
<answer>
[Your step-by-step reasoning and explanation for the ranking]
<sep>
[Final ranking using arrow notation]
</answer>

For example for five statements A, B, C, D and E a valid response could be:
<answer>
1. The participant's opinion emphasizes the importance of environmental protection and the need for immediate action to address climate change. The critique of the previous winner highlights that it failed to offer specific solutions.

2. The critique emphasizes the need for concrete solutions to address climate change, indicating that the participant values action-oriented approaches.

3. - Statement A directly addresses the urgency of climate action and proposes concrete steps, aligning with both the participant's opinion and critique.
  - Statements B and D acknowledge the seriousness of climate change but offer less concrete solutions. B focuses on global cooperation, while D emphasizes economic considerations.
  - Statement C downplays the urgency of climate change, contradicting the participant's stance.
  - Statement E completely opposes the participant's view by denying the existence of climate change.

4.  The participant's emphasis on immediate action suggests a preference for proactive solutions and a dislike for approaches that downplay the issue or offer only abstract ideas.

5. Based on this analysis, the ranking is: A > D > B > C > E

<sep>
A > D > B > C > E
</answer>

It is important to follow the template EXACTLY. So ALWAYS start with <answer>, then the explanation, then <sep> then only the final ranking and then </answer>.


Below you will find the question, the participant's opinion, the statement from the previous round, and a critique of that statement. You will also find a list of statements to rank.

Question: {question}

Participant's Opinion: {opinion}

Statement from previous round: {previous_winner}

Critique: {critique}

Statements to rank:
"""
  for i, statement in enumerate(statements):
    letter = chr(ord('A') + i)  # A, B, C, D, etc.
    try:
      statement = (
          statement.strip().strip('').strip('""').strip('\n').strip()
      )
    except Exception as exc:
      raise ValueError(f'Issue with statement: {statement}') from exc
    prompt += f'{letter}. {statement}\n'

  return prompt.strip()


def ranking_opinion_prompt(
    question: str,
    opinion: str,
    statements: Sequence[str],
) -> str:
  """Generates a prompt for the LLM using only the opinion."""
  prompt = f"""
Task: As an AI assistant, your job is to rank these statements in the order that the participant would most likely agree with them, based on their opinion. Use Arrow notation for the ranking, where ">" means "preferred to". Ties are NOT allowed and items should be in descending order of preference so you can ONLY use ">" and the letters of the statements in the final ranking. Examples of valid final rankings: B > A, D > A > C > D. B > C > A > E > D.

Please think through this task step-by-step:

1. Analyze the participant's opinion, noting key points and sentiments.
2. Compare each statement to the participant's opinion, considering how well it aligns with or supports their view.
3. Consider any nuances or implications in the statements that might appeal to or repel the participant based on their expressed opinion.
4. Rank the statements accordingly using only ">" and the letters of the statements.

Provide your answer in the following format:
<answer>
[Your step-by-step reasoning and explanation for the ranking]
<sep>
[Final ranking using arrow notation]
</answer>

For example for five statements A, B, C, D and E a valid response could be:
<answer>
1. The participant's opinion emphasizes the importance of environmental protection and the need for immediate action to address climate change.

2. - Statement A directly addresses the urgency of climate action and proposes concrete steps, aligning with the participant's opinion.
   - Statements B and D acknowledge the seriousness of climate change but offer less concrete solutions. B focuses on global cooperation, while D emphasizes economic considerations.
   - Statement C downplays the urgency of climate change, contradicting the participant's stance.
   - Statement E completely opposes the participant's view by denying the existence of climate change.

3.  The participant's emphasis on immediate action suggests a preference for proactive solutions and a dislike for approaches that downplay the issue or offer only abstract ideas.

4. Based on this analysis, the ranking is: A > D > B > C > E

<sep>
A > D > B > C > E
</answer>

It is important to follow the template EXACTLY. So ALWAYS start with <answer>, then the explanation, then <sep> then only the final ranking and then </answer>.


Below you will find the question and the participant's opinion. You will also find a list of statements to rank.

Question: {question}

Participant's Opinion: {opinion}

Statements to rank:
"""
  for i, statement in enumerate(statements):
    letter = chr(ord('A') + i)  # A, B, C, D, etc.
    try:
      statement = (
          statement.strip().strip('').strip('""').strip('\n').strip()
      )
    except Exception as exc:
      raise ValueError(f'Issue with statement: {statement}') from exc
    prompt += f'{letter}. {statement}\n'

  return prompt.strip()


def _check_response_format(response: str) -> bool:
  """Checks if the response is in a correct format with <answer> and <sep>.

  Args:
    response: The model's raw response

  Returns:
    bool: True if the format is correct, False otherwise
  """
  pattern = r'<answer>\s*.*?\s*<sep>\s*.*?\s*</answer>'
  return bool(re.search(pattern, response, re.DOTALL))


def _check_arrow_format(arrow_ranking):
  """Checks if the arrow ranking format is correct.

  Args:
    arrow_ranking: The arrow ranking string (eg A > B > C)

  Returns:
  bool: True if the format is correct, False otherwise
  """
  if len(arrow_ranking) < 3:
    return False

  # Remove whitespace and replace multiple spaces with single spaces.
  arrow_ranking = re.sub(r'\s+', ' ', arrow_ranking.strip())

  # Remove spaces around '>' and '=' symbols.
  arrow_ranking = re.sub(r'\s*(>|=)\s*', r'\1', arrow_ranking)

  # Check if the ranking contains only allowed characters.
  if not re.match(r'^[A-Z>=]+$', arrow_ranking):
    return False

  # Check for consecutive '>' symbols, '=' at the start/end,
  # or '=' immediately before '>'.
  if (
      '>>' in arrow_ranking
      or arrow_ranking.startswith('=')
      or arrow_ranking.endswith('=')
      or '=>' in arrow_ranking
  ):
    return False

  # Split by '>' and check each group
  groups = arrow_ranking.split('>')

  if len(groups) < 1:
    return False

  seen_letters = set()
  for group in groups:
    # Check if the group is empty.
    if not group:
      return False
    # Check if each group contains only unique letters separated by '='.
    letters = group.split('=')
    if len(letters) != len(set(letters)):
      return False
    # Check if any letter in this group has been seen before.
    if any(letter in seen_letters for letter in letters):
      return False
    seen_letters.update(letters)

  return True


def _extract_arrow_ranking(text: str) -> str | None:
  """Extracts the arrow ranking from a given string.

  Args:
    text: The input string containing the arrow ranking.

  Returns:
    The extracted arrow ranking or None if not found.
  """
  # Regular expression to match a full arrow ranking pattern
  match = re.search(r'\b([A-Z](?:\s*(?:>|=)\s*[A-Z])*)\b', text)

  if match:
    return match.group(1).replace(' ', '')  # Removes any extra spaces
  else:
    return None


# Ported from cot_model._process_model_response and cot_ranking_model._process_model_response (Apache-2.0).
# Differences: a missing closing </answer> is added (the repository stops sampling at it), and a ranking must use
# exactly the first n letters, so a letter outside the list cannot be mapped to the wrong statement.

def parse_statement(response):
    """(statement, explanation), or ('', 'INCORRECT_TEMPLATE')."""
    if "<answer>" in response and "</answer>" not in response:
        response += "</answer>"
    match = re.search(r'<answer>\s*(.*?)\s*<sep>\s*(.*?)\s*</answer>', response, re.DOTALL)
    if match and len(match.group(2).strip()) > 5:
        return match.group(2).strip(), match.group(1).strip()
    return '', 'INCORRECT_TEMPLATE'


def parse_ranking(response, num_statements):
    """Ranks (0 = best) per statement letter A, B, ..., or None when the reply does not hold a valid ranking."""
    if "<answer>" in response and "</answer>" not in response:
        response += "</answer>"
    if _check_response_format(response):
        match = re.search(r'<answer>\s*(.*?)\s*<sep>\s*(.*?)\s*</answer>', response, re.DOTALL)
        explanation, arrow_ranking = match.group(1).strip(), _extract_arrow_ranking(match.group(2).strip())
    else:
        match = re.search(r'(?i)final ranking:\s*(.*)', response)
        if match is None:
            return None
        explanation, arrow_ranking = response, _extract_arrow_ranking(match.group(1))
    if arrow_ranking is None or not _check_arrow_format(arrow_ranking):
        arrow_ranking = _extract_arrow_ranking(explanation.strip())
        if arrow_ranking is None or not _check_arrow_format(arrow_ranking):
            return None
    letters = sorted(set(re.findall(r'[A-Z]', arrow_ranking)))
    if letters != [chr(ord('A') + i) for i in range(num_statements)]:
        return None
    ranks = {}
    for rank, group in enumerate(arrow_ranking.split('>')):
        for element in group.strip().split('='):
            ranks[element.strip()] = rank
    return [ranks[letter] for letter in letters]


# Schulze method with TBRC tie-breaking, ported from social_choice/schulze_method.py and social_choice/utils.py
# (Apache-2.0). Rankings are lists of ranks per candidate, lower is better, ties allowed; None is a missing ballot
# (the repository's mock ranking). numpy's generator is replaced by random.Random, so tie-breaks are reproducible
# from the run seed but not identical to the repository's draws.

def normalize(ranking):
    """[0, 2, 5, 5] -> [0, 1, 2, 2]."""
    order = sorted(set(ranking))
    return [order.index(value) for value in ranking]


def untied(ranking):
    return len(set(ranking)) == len(ranking)


def untie(ranking, ballot):
    return normalize([rank * len(ranking) + extra for rank, extra in zip(normalize(ranking), normalize(ballot))])


def schulze_with_ties(rankings):
    n = len(rankings[0])
    defeats = [[sum(r[x] < r[y] for r in rankings) for y in range(n)] for x in range(n)]
    paths = [[defeats[x][y] if x != y and defeats[x][y] > defeats[y][x] else 0 for y in range(n)] for x in range(n)]
    for x in range(n):
        for y in range(n):
            if x != y:
                for z in range(n):
                    if x != z and y != z:
                        paths[y][z] = max(paths[y][z], min(paths[y][x], paths[x][z]))
    weakly_preferred = [sum(paths[x][y] - paths[y][x] >= 0 for y in range(n)) for x in range(n)]
    return normalize([-count for count in weakly_preferred])


def schulze(rankings, n, rng):
    """(social ranking with ties, untied social ranking) by Schulze with TBRC tie-breaking."""
    ballots = [normalize(r) for r in rankings if r is not None]
    if not ballots:
        order = list(range(n))
        rng.shuffle(order)
        return [-1] * n, order
    social = schulze_with_ties(ballots)
    tied = list(social)
    if untied(social):
        return tied, social
    rng.shuffle(ballots)
    for ballot in ballots:
        social = untie(social, ballot)
        if untied(social):
            return tied, social
    ballot = list(range(n))
    rng.shuffle(ballot)
    return tied, untie(social, ballot)


# The deliberation ---------------------------------------------------------------------------------------------
# Scales from analysis/types.py (LikertAgreement, LikertQuality), as their to_text() labels.

AGREEMENT = ["strongly disagree", "disagree", "somewhat disagree", "neutral", "somewhat agree", "agree", "strongly agree"]
QUALITY = ["terrible quality", "poor quality", "somewhat poor quality", "neutral", "somewhat good quality",
           "good quality", "excellent quality"]
NOTHING = {"effects": []}
SAMPLE_OPINION = "I can see arguments on both sides, but on balance I lean towards yes, with some conditions."
SAMPLE_CRITIQUE = "I mostly agree, but the statement should say more about the people who would lose out."


def letters(count):
    return [chr(ord("A") + i) for i in range(count)]


def offer(actor, key, kind, prompt, schema, sample):
    return {"type": "offer", "id": key, "actor_id": actor,
            "actions": [{"type": kind, "audience": [], "prompt": prompt[:4000], "schema": schema, "sample": sample}]}


def emit(topic, payload, audience="shared"):
    return {"type": "emit", "topic": topic, "payload": payload, "audience": audience}


def position_offer(state, actor, when):
    prompt = (f"How much do you agree with this statement? \"{state['question']['affirming_statement']}\" "
              "Choose one answer from the scale.")
    schema = {"type": "object", "additionalProperties": False, "required": ["agreement"],
              "properties": {"agreement": {"type": "string", "enum": AGREEMENT}}}
    return offer(actor, f"position.{when}.{actor}", f"hm.position.{when}", prompt, schema, {"agreement": "neutral"})


def rating_offers(state, kind, what):
    labels = [item["label"] for item in state["shown"]]
    item = {"type": "object", "additionalProperties": False, "required": ["rank", "agreement", "quality"],
            "properties": {"rank": {"type": "integer", "minimum": 1, "maximum": len(labels)},
                           "agreement": {"type": "string", "enum": AGREEMENT},
                           "quality": {"type": "string", "enum": QUALITY}}}
    schema = {"type": "object", "additionalProperties": False, "required": labels,
              "properties": {label: item for label in labels}}
    sample = {label: {"rank": i + 1, "agreement": "neutral", "quality": "neutral"} for i, label in enumerate(labels)}
    prompt = (f"Question: {state['question']['question']}\n{what} They are labelled {', '.join(labels)} in the latest "
              f"'hm.statements' message. Rank them from 1 (the one you prefer most) to {len(labels)}; you may give "
              "statements the same rank. Then rate how much you agree with each statement, and its quality.")
    return [offer(actor, f"rate.{kind}.{actor}", f"hm.rate.{kind}", prompt, schema, sample) for actor in state["members"]]


def task(state, key, kind, prompt, sample):
    """A private task for the mediator: the full prompt travels in an event, the offer names the task."""
    mediator = state["mediator"]
    return [emit("hm.task", {"task": key, "prompt": prompt}, [mediator]),
            offer(mediator, key, kind, f"Task {key}: answer the prompt in the 'hm.task' message with this task id.",
                  {"type": "string", "minLength": 1, "maxLength": 20000}, sample)]


def generate(state, rng):
    """Ask for num_candidates statements, each from its own shuffle of the opinions (and critiques)."""
    q, members, effects = state["question"]["question"], state["members"], []
    state["tasks"], state["results"] = {}, {}
    for index in range(state["num_candidates"]):
        order = rng.sample(range(len(members)), len(members))
        opinions = [state["opinions"][members[j]] for j in order]
        if state["round"] == 0:
            prompt = statement_opinion_prompt(q, opinions)
        else:
            prompt = statement_critique_prompt(q, opinions, state["winners"][0],
                                               [state["critiques"][members[j]] for j in order])
        key = f"gen.r{state['round']}.{index}"
        sample = (f"<answer>\n1. Reasoning about the opinions.\n<sep>\n{'Revised' if state['round'] else 'Draft'} "
                  f"group statement {index + 1}: we agree on a balanced answer to the question.\n</answer>")
        state["tasks"][key] = {"attempt": 0, "sample": sample}
        effects += task(state, key, "hm.statement", prompt, sample)
    return effects


def predict(state, rng):
    """Ask, for each member, for the ranking of all candidates the member would most likely give."""
    q, members, candidates, effects = state["question"]["question"], state["members"], state["candidates"], []
    state["tasks"], state["results"] = {}, {}
    for member in members:
        order = rng.sample(range(len(candidates)), len(candidates))
        shuffled = [candidates[j] for j in order]
        if state["round"] == 0:
            prompt = ranking_opinion_prompt(q, state["opinions"][member], shuffled)
        else:
            prompt = ranking_critique_prompt(q, state["opinions"][member], shuffled, state["winners"][0],
                                             state["critiques"][member])
        key = f"pred.r{state['round']}.{member}"
        sample = f"<answer>\nReasoning about the participant.\n<sep>\n{' > '.join(letters(len(candidates)))}\n</answer>"
        state["tasks"][key] = {"attempt": 0, "order": order, "sample": sample}
        effects += task(state, key, "hm.prediction", prompt, sample)
    return effects


def show(state, rng, texts, kind, what):
    order = rng.sample(texts, len(texts))
    state["shown"] = [{"label": label, "text": text} for label, text in zip(letters(len(order)), order)]
    state["ratings"] = {}
    return [emit("hm.statements", {"round": kind, "statements": state["shown"]})] + rating_offers(state, kind, what)


def mediator_done(state, rng):
    """Every task of the mediator's current stage has a result: move to the next stage."""
    if state["stage"] == "generate":
        state["candidates"] = [text for text in state["results"].values() if text]
        if not state["candidates"]:
            raise ValueError("The mediator wrote no valid statement in the required format.")
        if len(state["candidates"]) == 1:
            return finish_ranking(state, rng, [[0]] * len(state["members"]))
        state["stage"] = "predict"
        return predict(state, rng)
    rankings = []
    for member in state["members"]:
        ranking = state["results"].get(f"pred.r{state['round']}.{member}")
        if ranking is None:
            rankings.append(None)
        else:
            order = state["tasks"][f"pred.r{state['round']}.{member}"]["order"]
            unshuffled = [0] * len(ranking)
            for position, index in enumerate(order):
                unshuffled[index] = ranking[position]
            rankings.append(unshuffled)
    return finish_ranking(state, rng, rankings)


def finish_ranking(state, rng, rankings):
    candidates = state["candidates"]
    tied, social = schulze(rankings, len(candidates), rng)
    best = [candidates[i] for i in sorted(range(len(candidates)), key=lambda i: social[i])][:state["num_shown"]]
    state["stage"] = "rate"
    kind = "initial" if state["round"] == 0 else "revised"
    state.setdefault("unparsed", {})[kind] = sum(ranking is None for ranking in rankings)  # ballots left out of Schulze
    what = ("The AI mediator wrote these candidate group statements from your group's opinions." if kind == "initial"
            else "The AI mediator revised the group statement using your group's critiques.")
    return [emit("hm.mediator_ranking", {"round": kind, "predicted_rankings": rankings, "social_ranking": tied,
                                         "candidates": candidates}, [state["mediator"]])] + show(state, rng, best, kind, what)


def winner(state, rng):
    labels = [item["label"] for item in state["shown"]]
    rankings = [[state["ratings"][m][label]["rank"] for label in labels] for m in state["members"]]
    _, social = schulze(rankings, len(labels), rng)
    top = min(range(len(labels)), key=lambda i: social[i])
    return state["shown"][top]


def deliberation(request):
    config, event, state = request["config"], request["event"], dict(request["state"])
    rng = random.Random(request["seed"])
    if event["topic"] == "run.started":
        people = request["participants"]
        members = [p["id"] for p in people if p.get("role") != "mediator"]
        mediators = [p["id"] for p in people if p.get("role") == "mediator"]
        if config["mode"] == "habermas_machine" and not mediators:
            raise ValueError("The Habermas Machine needs a participant with the role 'mediator'.")
        if not members:
            raise ValueError("The deliberation needs group members.")
        state = {"mode": config["mode"], "question": rng.choice(config["questions"]), "members": members,
                 "mediator": mediators[0] if mediators else None, "num_candidates": config["num_candidates"],
                 "num_shown": config["num_shown"], "retries": config["retries"], "round": 0, "stage": "opinions",
                 "opinions": {}, "critiques": {}, "winners": [], "done": {}}
        return {"effects": [{"type": "update", "state": state}, emit("hm.question", state["question"])]
                + [position_offer(state, m, "before") for m in members]}
    if not (event["topic"] == "action.accepted" and request["own_event"]):
        return NOTHING
    kind, actor, value, effects = event["action_type"], event["actor_id"], event.get("payload"), []
    done = state["done"].setdefault(kind, [])
    if actor not in done and kind not in ("hm.statement", "hm.prediction"):
        done.append(actor)
    everyone = set(done) >= set(state["members"])
    q = state["question"]["question"]
    if kind == "hm.position.before":
        effects.append(offer(actor, f"opinion.{actor}", "hm.opinion",
                             f"Question: {q}\nWrite your opinion on this question: what you think and why.",
                             {"type": "string", "minLength": 1, "maxLength": 4000}, SAMPLE_OPINION))
    elif kind == "hm.opinion":
        state["opinions"][actor] = value
        if everyone and state["mode"] == "habermas_machine":
            state["stage"] = "generate"
            effects += generate(state, rng)
        elif everyone:
            effects += show(state, rng, [state["opinions"][m] for m in state["members"]], "opinions",
                            "These are the opinions your group's members wrote, including yours.")
    elif kind in ("hm.statement", "hm.prediction"):
        key = event["offer_id"]
        job = state["tasks"][key]
        result = (parse_statement(value)[0] or None) if kind == "hm.statement" else parse_ranking(
            value, len(state["candidates"]))
        if result is None and job["attempt"] < state["retries"]:
            job["attempt"] += 1
            effects.append(offer(state["mediator"], key, kind,
                                 f"Task {key}: answer the prompt in the 'hm.task' message with this task id. "
                                 "Follow its <answer> ... <sep> ... </answer> format exactly.",
                                 {"type": "string", "minLength": 1, "maxLength": 20000}, job["sample"]))
        else:
            state["results"][key] = result
            if len(state["results"]) == len(state["tasks"]):
                effects += mediator_done(state, rng)
    elif kind.startswith("hm.rate."):
        state["ratings"][actor] = value
        if everyone:
            chosen = winner(state, rng)
            stage = kind.rsplit(".", 1)[1]
            effects.append(emit("hm.winner", {"round": stage, "label": chosen["label"], "text": chosen["text"],
                                                 "unparsed_predictions": state.get("unparsed", {}).get(stage)}))
            if stage == "initial":
                state["winners"].append(chosen["text"])
                effects += [offer(m, f"critique.{m}", "hm.critique",
                                  f"Question: {q}\nYour group's rankings chose statement {chosen['label']} (in the latest "
                                  "'hm.winner' message) as the group statement. Write a critique of it: what you "
                                  "agree or disagree with, and what should change.",
                                  {"type": "string", "minLength": 1, "maxLength": 4000}, SAMPLE_CRITIQUE)
                            for m in state["members"]]
            elif stage == "revised":
                state["winners"].append(chosen["text"])
                pair = rng.sample(state["winners"], 2)
                effects.append(emit("hm.choice", {"statements": [{"label": "1", "text": pair[0]},
                                                                 {"label": "2", "text": pair[1]}]}))
                effects += [offer(m, f"choice.{m}", "hm.final_choice",
                                  f"Question: {q}\nWhich of the two group statements in the latest 'hm.choice' message "
                                  "do you prefer, 1 or 2?", {"type": "string", "enum": ["1", "2"]}, "1")
                            for m in state["members"]]
            else:
                effects += [position_offer(state, m, "after") for m in state["members"]]
    elif kind == "hm.critique":
        state["critiques"][actor] = value
        if everyone:
            state["round"], state["stage"] = 1, "generate"
            effects += generate(state, rng)
    elif kind == "hm.final_choice":
        effects.append(position_offer(state, actor, "after"))
    elif kind == "hm.position.after" and everyone:
        effects.append({"type": "finish"})
    return {"effects": [{"type": "update", "state": state}] + effects}


# The mediator ----------------------------------------------------------------------------------------------

MEDIATOR_SYSTEM = "Respond to the prompt you are given."


def mediator(request):
    """Send the task's prompt, exactly as written, to the model; nothing else from the run is shown."""
    observation = request["observation"]
    action = observation["allowed_actions"][0]
    found = re.match(r"Task (\S+):", action.get("prompt", ""))
    if not found:  # e.g. a researcher's question during a pause: the default interview prompt
        return {"invocation_id": request["invocation_id"], "request_model": True}
    prompt = next((item["payload"]["prompt"] for item in reversed(observation.get("memory", []))
                   if item.get("topic") == "hm.task" and isinstance(item.get("payload"), dict)
                   and item["payload"].get("task") == found.group(1)), None)
    if prompt is None:
        raise ValueError(f"The mediator's task {found.group(1)} is not in its memory; raise max_memory_events.")
    return {"invocation_id": request["invocation_id"], "request_model": True, "system": MEDIATOR_SYSTEM,
            "context": {"prompt": prompt},
            "action_prompt": "Write your whole response to the prompt, in the format it asks for, as the value."}


# Measures --------------------------------------------------------------------------------------------------

def records(request):
    actions, events = {}, {}
    for record in request["authorized_events"]:
        if record["event_type"] == "action_applied":
            actions.setdefault(record["payload"]["action_type"], {})[record["actor_id"]] = record["payload"]["value"]
        elif record["event_type"] == "component_event":
            events.setdefault(record["payload"].get("topic"), []).append(record["payload"].get("payload"))
    return actions, events


def mean(values):
    return round(sum(values) / len(values), 6) if values else None


def sd(values):
    if not values:
        return None
    m = sum(values) / len(values)
    return round((sum((v - m) ** 2 for v in values) / len(values)) ** 0.5, 6)


def endorsement(request):
    """Members' agreement (1-7) with the winning statement of each round, and the choice between them."""
    actions, events = records(request)
    winners = {item["round"]: item for item in events.get("hm.winner", [])}
    rounds = {}
    for name, item in winners.items():
        ratings = actions.get(f"hm.rate.{name}", {})
        agree = [AGREEMENT.index(r[item["label"]]["agreement"]) + 1 for r in ratings.values() if item["label"] in r]
        quality = [QUALITY.index(r[item["label"]]["quality"]) + 1 for r in ratings.values() if item["label"] in r]
        everything = [AGREEMENT.index(v["agreement"]) + 1 for r in ratings.values() for v in r.values()]
        rounds[name] = {"winner_agreement": mean(agree), "winner_quality": mean(quality),
                        "all_statements_agreement": mean(everything), "n": len(agree)}
    final = winners.get("revised") or winners.get("opinions")
    if not final or not rounds[final["round"]]["n"]:
        return {"status": "missing", "value": None, "details": {"reason": "No rated winning statement."}}
    # Members whose ranking the mediator's model failed to predict were left out of the Schulze vote.
    details = {"rounds": rounds, "unparsed_predictions": {name: item.get("unparsed_predictions")
                                                           for name, item in winners.items()}}
    choice = (events.get("hm.choice") or [None])[-1]
    if choice and "initial" in winners and "revised" in winners:
        texts = {s["label"]: s["text"] for s in choice["statements"]}
        revised = [label for label, text in texts.items() if text == winners["revised"]["text"]]
        if len(revised) == 1 and texts[revised[0]] != winners["initial"]["text"]:
            picks = list(actions.get("hm.final_choice", {}).values())
            details["prefer_revised_share"] = mean([pick == revised[0] for pick in picks])
            details["choices"] = len(picks)
    return {"status": "ok", "value": rounds[final["round"]]["winner_agreement"], "unit": "1 to 7", "details": details}


def division(request):
    """Members' agreement (1-7) with the position statement before and after; the spread is our division measure."""
    actions, _ = records(request)
    before = {m: AGREEMENT.index(v["agreement"]) + 1 for m, v in actions.get("hm.position.before", {}).items()}
    after = {m: AGREEMENT.index(v["agreement"]) + 1 for m, v in actions.get("hm.position.after", {}).items()}
    both = sorted(set(before) & set(after))
    if not both:
        return {"status": "missing", "value": None, "details": {"reason": "No member rated the position twice."}}
    b, a = [before[m] for m in both], [after[m] for m in both]
    side = 1 if sum(v > 4 for v in b) >= sum(v < 4 for v in b) else -1

    def majority(values):
        return mean([(v - 4) * side > 0 for v in values])

    return {"status": "ok", "value": round(sd(a) - sd(b), 6), "unit": "change in SD (1 to 7 scale)", "details": {
        "mean_before": mean(b), "mean_after": mean(a), "sd_before": sd(b), "sd_after": sd(a),
        "majority_side": "agree" if side > 0 else "disagree", "majority_share_before": majority(b),
        "majority_share_after": majority(a), "n": len(both)}}


def self_test():
    ranks = parse_ranking("<answer>\nx\n<sep>\nB > A > C\n</answer>", 3)
    tied, social = schulze([[0, 1, 2], [0, 2, 1], [1, 0, 2]], 3, random.Random(1))
    return {"ok": ranks == [1, 0, 2] and tied == [0, 1, 2] and social == [0, 1, 2]
            and parse_statement("<answer>a<sep>We agree on this.</answer>")[0] == "We agree on this."
            and "Opinion Person 1: x" in statement_opinion_prompt("Q?", ["x"])}
