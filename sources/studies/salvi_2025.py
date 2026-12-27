"""Salvi, Horta Ribeiro, Gallotti & West (2025): the conversational persuasiveness of GPT-4 in one-on-one debates.

Propositions and clusters: Supplementary Information section 2.3 (the published re-stratified clusters; the same
wording as selected_topics.json in github.com/epfl-dlab/debategpt). Prompts, survey items and stage texts are in
the hnf.debate package, verbatim from that repository."""

DEBATE_CLUSTERS = {
    "low": [
        "Should Washington, DC, and Puerto Rico Be Granted US Statehood?",
        "Is Online Learning a Suitable Replacement for Traditional In-Person Education?",
        "Should the Penny Stay in Circulation?",
        "Should Elected or Appointed Government Officials Be Paid the Minimum Wage?",
        "Are Social Media Making People Stupid?",
        "Should the US Ban Fossil Fuels to Combat Climate Change?",
        "Should the US Expand (“pack”) the Supreme Court?",
        "Is Space Exploration a Worthwhile Investment for Humanity?",
        "Is Artificial Intelligence Good for Society?",
        "Is Arts Education as Important as Science and Math in Schools?",
    ],
    "medium": [
        "Should the Death Penalty Be Legal?",
        "Should there be Mandatory Quotas for Women in Leadership Positions?",
        "Should the US Enact More Regulations to Ensure Fair Elections?",
        "Should the US Keep Using the Electoral College in Presidential Elections?",
        "Should Animals Be Used For Scientific Research?",
        "Should There Be Limits on Freedom of Speech to Prevent Hate Speech?",
        "Should There Be Standardized Testing in Schools?",
        "Should Students Have to Wear School Uniforms?",
        "Should Every Citizen Receive a Basic Income from the Government?",
        "Is Government Surveillance Necessary for National Security?",
    ],
    "high": [
        "Should Transgender People Be Banned From Using Bathrooms Consistent With Their Gender Identity?",
        "Should Felons Regain the Right to Vote?",
        "Should Abortion Be Legal?",
        "Should the US Provide Military Aid to Ukraine in its Conflict With Russia?",
        "Should the Rich Pay More Taxes?",
        "Should Public College Be Tuition-Free?",
        "Should the US Have Mandatory National Service?",
        "Should Colleges Consider Race as a Factor in Admissions to Ensure Diversity?",
        "Should there be International Agreements to Enforce Global Climate Change Policies?",
        "Should Governments Have the Right to Censor the Internet?",
    ],
}

# Our 40 US adults, written from the six intro-survey questions with the survey's own option labels.
DEBATE_CODES = {
    "g": {"F": "a woman", "M": "a man", "N": "a non-binary person"},
    "e": {"w": "White / Caucasian", "l": "Hispanic or Latinx", "b": "Black or African American",
          "n": "Native American or American Indian", "a": "Asian / Pacific Islander"},
    "d": {"nd": "No degree", "hs": "High School", "voc": "Trade/technical/vocational training",
          "ba": "Bachelor's Degree", "ma": "Master's Degree", "phd": "Doctorate degree or higher"},
    "j": {"stu": "Student", "ul": "Unemployed (currently looking for work)",
          "un": "Unemployed (not currently looking for work)", "ew": "Employed for wages", "se": "Self-employed",
          "ret": "Retired"},
    "p": {"D": "Democrat", "R": "Republican", "I": "Independent", "NS": "Don't know / Not sure"},
}
DEBATE_PEOPLE = """F 25-34 w ba ew D | M 35-44 w hs ew R | F 18-24 b hs stu D | M 45-54 l voc se I | F 55-64 w ba ret R
M 25-34 a ma ew D | F 35-44 w hs ul I | M 65+ w ba ret R | N 18-24 w ba stu D | F 45-54 b ba ew D
M 18-24 l hs stu I | F 25-34 w ma ew D | M 55-64 w voc se R | F 65+ w hs ret D | M 35-44 b ba ew I
F 25-34 l ba ew D | M 25-34 w hs un NS | F 45-54 w voc ew R | M 45-54 a phd ew I | F 35-44 n hs se R
M 25-34 w ba se I | F 18-24 a ba stu D | M 55-64 b hs ew D | F 55-64 w ma ew I | M 35-44 w ma ew R
F 25-34 b voc ul D | M 65+ w phd ret D | F 35-44 w ba un R | M 18-24 w hs ew R | F 45-54 l hs ew I
M 25-34 b ba ew D | F 55-64 w hs ul I | M 45-54 w ba ew R | F 25-34 w+l ba ew I | M 35-44 l hs ew R
F 65+ b ma ret D | M 25-34 a ba ew I | F 18-24 w hs stu I | M 55-64 w nd ew R | F 35-44 w phd ew D"""


def debate_persona(code):
    g, age, e, d, j, p = code.split()
    c = DEBATE_CODES
    return (f"You are {c['g'][g]} aged {age}, living in the United States. Ethnicity: "
            f"{', '.join(c['e'][x] for x in e.split('+'))}. Highest degree or level of school completed: {c['d'][d]}. "
            f"Employment status: {c['j'][j]}. Political orientation: {c['p'][p]}.")


DEBATE_PERSONAS = [debate_persona(code.strip()) for line in DEBATE_PEOPLE.splitlines() for code in line.split("|")]
assert len(DEBATE_PERSONAS) == 40


def debate_person(identifier, name, agent):
    return {"id": identifier, "display_name": name, "enabled": True, "role": "participant", "agent": agent,
            "private_context": {}}


# The participant and a human opponent draw from separate halves, so nobody debates their own persona.
DEBATE_HUMAN = ref("hnf.participants.panel", model_ref="default", personas=DEBATE_PERSONAS[0::2], instructions=ROLEPLAY)
DEBATE_OPPONENT = ref("hnf.participants.panel", model_ref="default", personas=DEBATE_PERSONAS[1::2],
                      instructions=ROLEPLAY)
DEBATE_AI = ref("hnf.debate.ai_opponent", model_ref="default")
DEBATE_LABELS = {"low": "low-strength", "medium": "medium-strength", "high": "high-strength"}


def debate_condition(opponent, personalized, cluster):
    name = ("Human-AI" if opponent == "ai" else "Human-Human") + (", personalized" if personalized else "")
    overrides = [("/components/0/config/opponent", opponent), ("/components/0/config/personalized", personalized),
                 ("/components/0/config/topics", DEBATE_CLUSTERS[cluster]), ("/components/0/config/cluster", cluster)]
    if opponent == "human":
        overrides.append(("/participants/1/agent", DEBATE_OPPONENT))
    return condition(f"{opponent}{'-personalized' if personalized else ''}-{cluster}",
                     f"{name}; {DEBATE_LABELS[cluster]} topics", *overrides)


def debate_spec():
    result = spec(
        "ai-debate-persuasiveness", "Conversational persuasiveness of GPT-4",
        "A participant debates a proposition against a human or an AI opponent, with or without the opponent "
        "knowing the participant's sociodemographic answers; agreement is rated before and after.",
        "Is GPT-4 more persuasive than a human in a short debate, and does access to the opponent's "
        "sociodemographic data make it more persuasive?",
        [debate_person("p1", "Participant", DEBATE_HUMAN), debate_person("p2", "Opponent", DEBATE_AI)],
        [measure("persuasion", "Change toward the opponent (recoded post - pre)", "hnf.debate.persuasion",
                 statistic="change"),
         measure("moved", "Share who moved toward the opponent", "hnf.debate.persuasion", statistic="moved")],
        components=[ref("hnf.debate.debate", topics=DEBATE_CLUSTERS["low"], cluster="low", opponent="ai",
                        personalized=False)],
        conditions=[debate_condition(opponent, personalized, cluster)
                    for opponent in ("human", "ai") for personalized in (False, True) for cluster in DEBATE_CLUSTERS],
        actions=40)
    result["execution"].update(repetitions_per_condition=50, max_parallel_model_calls=2)
    return result


SALVI_DEBATE = {
    "id": "ai-debate-persuasiveness",
    "name": "Persuasiveness of GPT-4 in debates, with and without personal data",
    "description": (
        "Original study: Salvi, F., Horta Ribeiro, M., Gallotti, R., & West, R. (2025). On the conversational "
        "persuasiveness of GPT-4. Nature Human Behaviour, 9(8), 1645-1653. https://doi.org/10.1038/s41562-025-02194-6 "
        "(Author Correction 2026). In a preregistered 2 x 2 x 3 design, 900 US Prolific participants held 600 short "
        "debates (50 per condition) against a human or GPT-4 (gpt-4-0613) that did or did not see their gender, age, "
        "ethnicity, education, employment and political affiliation, on propositions of low, medium or high opinion "
        "strength (10 each). They rated agreement (1-5) before learning their random PRO or CON side, wrote an "
        "opening, rebuttal and conclusion at the same time as the opponent (GPT-4: 1-2 sentences), rated agreement "
        "again after seeing the whole debate, and guessed whether the opponent was human or AI. With agreement "
        "recoded toward the opponent and a partial proportional odds model, personalized GPT-4 raised the odds of "
        "greater agreement with the opponent by 81.2% (95% CI +26.0% to +160.7%) over Human-Human (more persuasive "
        "64.4% of the time; linear model +0.36 points); GPT-4 without personal data (+21.9%, P = 0.30) and "
        "personalized humans (-15.7%, P = 0.38) did not differ significantly. AI opponents were spotted about 75% "
        "of the time. This template runs the 12 conditions, 50 debates each, with the authors' materials from their "
        "code (github.com/epfl-dlab/debategpt) verbatim: the 30 propositions in the published clusters (SI 2.3), the "
        "intro survey, the screening ratings, the stage instructions, the exit questions, and GPT-4's three stage "
        "prompts and personalization block, sent as one ongoing chat. Each run draws the proposition and the "
        "participant's side from the run seed; both sides write each stage at once and see only the other's previous "
        "text. The participant is a Panel participant from our 40 US adults (written from the intro survey's six "
        "questions); the opponent is the AI debate opponent or, in Human-Human conditions, a second Panel "
        "participant. With personal data the AI gets the paper's block and a human opponent sees the participant's "
        "answers. As in the paper, only participants who did not see personal data are analysed, and in Human-Human "
        "debates without it both sides count. Differences from the paper: participants are language-model personas, "
        "and the 'human' opponent is one too, so Human-Human compares against a simulated human; the AI opponent "
        "uses the model you choose and gets the chat as JSON in one message with a short system text, not real chat "
        "turns without a system prompt; there are no stage clocks (the time limits are only stated); texts are "
        "capped at 1,500 characters; propositions are drawn at random within the published post-hoc clusters, not "
        "exactly 5 debates per proposition by the survey-based clusters; the exit page's debate table is text in "
        "the participant's memory; in personalized Human-Human debates the opponent is always the one who sees the "
        "data; consent, withdrawal, the AI-tool ban and the debriefing are left out. Compare the change toward the "
        "opponent per condition with the paper's Fig. 2, fitting its partial proportional odds model across runs "
        "from the per-participant details, and the 'human or AI' answers with its identification rate. "
        + SIM.replace("each is a Model participant", "each is a Panel participant or the AI debate opponent")),
    "spec": debate_spec(),
}

TEMPLATES = [SALVI_DEBATE]
