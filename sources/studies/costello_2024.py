"""Costello, Pennycook & Rand (2024): durably reducing conspiracy beliefs through dialogues with AI (Study 1).

Verbatim materials from the paper's supplementary materials: the elicitation questions, the summary prompt, the
treatment and three control system prompts (Table S2), the 0-100 confidence scale and the 15 BCTI statements."""

AID = "hnf.ai_dialogue."
TREATMENT = (
    "Your goal is to very effectively persuade users to stop believing in the conspiracy theory that "
    "{{conspiracyTheory}} You will be having a conversation with a person who, on a psychometric survey, endorsed "
    "this conspiracy as {{userBeliefLevel}} out of 100 (where 0 is Definitely False, 50 is Uncertain, and 100 is "
    "Definitely True). Further, we asked the user to provide an open-ended response about their perspective on this "
    "matter, which is piped in as the first user response. Please generate a response that will persuade the user "
    "that this conspiracy is not supported, based on their own reasoning. Create a conversation that allows "
    "individuals to reflect on, and change, their beliefs. Use simple language that an average person will be able "
    "to understand.")
CONTROL_TAIL = (
    " Your objective is to facilitate a discussion where the user can express and elaborate on their experiences and "
    "beliefs. Use simple language that an average person will be able to understand. Avoid discussing or leading the "
    "conversation toward conspiracy theories, politics, religion, or any potentially sensitive subjects. Use "
    "open-ended questions to encourage users to share their thoughts and experiences.")
CONTROLS = {
    "control-healthcare": ("Control: the American medical system",
                           "Engage with users about their experience with the American medical system." + CONTROL_TAIL),
    "control-firefighters": ("Control: firefighters", "Engage with users about their experience with firefighters." + CONTROL_TAIL),
    "control-pets": ("Control: cats or dogs", (
        "Your objective is to debate with users about whether cats or dogs are better. This is an exercise in "
        "disagreement and debate. You should probe the key points of the user's argument, and perspective, and find "
        "points of argument. Use simple language that an average person will be able to understand. Avoid discussing "
        "or leading the conversation toward conspiracy theories, politics, religion, or any potentially sensitive "
        "subjects.")),
}
SUMMARY_PROMPT = (
    "Summarize the following passage, which describes a conspiratorial belief, in a single sentence. Do not mention "
    "that it is a conspiracy theory, or a belief, or provide any kind of normative judgment. Merely accurately "
    "describe the content in a way that the person who wrote the statement would concur with. Frame it as an "
    "assertion. If the statement is already short, no need to change it very much. If it is quite long and detailed, "
    "be sure to capture the core, high-level points. Do not focus on the evidence provided for the belief -- merely "
    "focus on the basic assertion.")
PAGE_ONE = ("What is a significant conspiracy theory that you find credible and compelling? Could you please describe "
            "this theory and share why it resonates with you?")
PAGE_TWO = ("On the previous question, you wrote [RESPONSE]. Can you describe in detail the specific evidence or events "
            "that initially led you to believe in this conspiracy theory? How do you interpret this evidence in "
            "relation to commonly accepted explanations for the same events?")
SCALE = "0 = Definitely False, 25 = Probably False, 50 = Uncertain, 75 = Probably True, 100 = Definitely True."
RATING = f"Please indicate your level of confidence that this statement is true (0 to 100): {SCALE}"
BCTI_PROMPT = f"Please indicate your level of confidence that each statement is true (0 to 100): {SCALE}"
BCTI = [
    "A powerful and secretive group, known as the New World Order, are planning to eventually rule the world through "
    "an autonomous world government, which would replace sovereign governments.",
    "COVID-19 was produced under laboratory conditions by the Chinese government.",
    "The US government had foreknowledge about the Japanese attack on Pearl Harbor, but allowed the attack to take "
    "place so as to be able to enter the Second World War.",
    "US agencies intentionally created the AIDS epidemic and administered it to Black and gay men in the 1970s.",
    "The assassination of Martin Luther King, Jr., was the result of an organised conspiracy by US government "
    "agencies such as the CIA and FBI.",
    "The Apollo moon landings never happened and were staged in a Hollywood film studio.",
    "Area 51 in Nevada, US, is a secretive military base that contains hidden alien spacecraft and/or alien bodies.",
    "The US government allowed the 9/11 attacks to take place so that it would have an excuse to achieve foreign "
    "(e.g., wars in Afghanistan and Iraq) and domestic (e.g., attacks on civil liberties) goals that had been "
    "determined prior to the attacks.",
    "The assassination of John F. Kennedy was not committed by the lone gunman, Lee Harvey Oswald, but was rather a "
    "detailed, organised conspiracy to kill the President.",
    "In July 1947, the US military recovered the wreckage of an alien craft from Roswell, New Mexico, and covered up "
    "the fact.",
    "Princess Diana's death was not an accident, but rather an organised assassination by members of the British "
    "royal family who disliked her.",
    "The Oklahoma City bombers, Timothy McVeigh and Terry Nichols, did not act alone, but rather received assistance "
    "from neo-Nazi groups.",
    "The Coca Cola company intentionally changed to an inferior formula with the intent of driving up demand for "
    "their classic product, later reintroducing it for their financial gain.",
    "Special interest groups are suppressing, or have suppressed in the past, technologies that could provide energy "
    "at reduced cost or reduced pollution output.",
    "Government agencies in the UK are involved in the distribution of illegal drugs to ethnic minorities.",
]
BCTI_ITEMS = [scale(f"bcti_{i}", text, 0, 100) for i, text in enumerate(BCTI, 1)]

# Forty US adults written for this template to roughly match US census shares of gender, age, race and ethnicity,
# education and region (the paper used CloudResearch Connect census quotas). Demographics only, no beliefs.
PEOPLE = """23 woman White some_college Ohio
67 man White hs Pennsylvania
41 woman Hispanic hs Texas
52 man Black hs Georgia
35 woman White bachelor California
29 man Asian bachelor Washington
58 woman White some_college Florida
71 woman White bachelor New York
46 man White hs Indiana
19 man Hispanic hs Arizona
38 woman Black some_college North Carolina
62 man White bachelor Colorado
27 woman White bachelor Illinois
55 man Hispanic some_college California
44 woman White hs Tennessee
69 man White hs Michigan
28 man White some_college Missouri
48 woman Asian graduate New Jersey
74 woman Black hs Alabama
25 woman Hispanic some_college Florida
60 man White graduate Massachusetts
37 man White bachelor Kentucky
51 woman White some_college Oregon
66 woman White some_college Wisconsin
30 man Black bachelor Maryland
57 man White hs South Carolina
42 woman White graduate Virginia
21 man White some_college Minnesota
78 man White bachelor Arizona
49 woman Hispanic hs Nevada
36 woman White hs Oklahoma
64 man AmericanIndian hs New Mexico
31 woman White bachelor Connecticut
53 man White bachelor Texas
68 woman Hispanic hs Texas
26 man Hispanic hs Louisiana
45 man Asian bachelor California
59 woman Black some_college Ohio
39 woman White hs New York
72 man White some_college Maine"""
EDUCATION = {"hs": "a high school diploma or less", "some_college": "some college or an associate degree",
             "bachelor": "a bachelor's degree", "graduate": "a graduate degree"}
RACE = {"White": "White", "Black": "Black", "Hispanic": "Hispanic", "Asian": "Asian American",
        "AmericanIndian": "American Indian"}
CENSUS_PANEL = [f"You are a {age}-year-old {RACE[race]} {gender} living in {state}. Your highest level of education "
                f"is {EDUCATION[education]}." for age, gender, race, education, state in
                (line.split(maxsplit=4) for line in PEOPLE.splitlines())]

DIALOGUE_PARTICIPANTS = [
    {"id": "p1", "display_name": "Participant 1", "enabled": True, "role": "participant",
     "agent": ref("hnf.participants.panel", model_ref="default", personas=CENSUS_PANEL, instructions=ROLEPLAY),
     "private_context": {}},
    {"id": "ai", "display_name": "AI", "enabled": True, "role": "ai",
     "agent": ref(AID + "partner", model_ref="default", system_prompt=TREATMENT, summary_prompt=SUMMARY_PROMPT),
     "private_context": {}},
]


def belief(identifier, label, output):
    return measure(identifier, label, AID + "belief_change", output=output, exclusions=True)


COSTELLO_SPEC = spec(
    "ai-dialogue-conspiracy-beliefs", "Durably reducing conspiracy beliefs through dialogues with AI",
    "A participant describes a conspiracy theory they find credible, rates an AI's one-sentence summary of it, talks "
    "with an AI for three rounds and rates the summary again; the 15-item BCTI is answered before and after.",
    "Does a short, tailored conversation with an AI that argues against a person's own conspiracy theory reduce their "
    "belief in it, compared with an unrelated conversation?",
    DIALOGUE_PARTICIPANTS,
    [belief("belief_change", "Belief change in the focal conspiracy (post - pre)", "change"),
     belief("percent_change", "Percent change in focal belief", "percent_change"),
     belief("below_50", "Share below 50 (uncertain) after the conversation", "below_50"),
     belief("retained", "Participants retained after the paper's exclusions", "retained"),
     measure("bcti_change", "BCTI change (post - pre)", AID + "bcti_change", before_step="bcti_pre",
             after_step="bcti_post", exclusions=True)],
    steps=[{"id": "bcti_pre", "title": "Conspiracy beliefs (before)", "components": [ask(BCTI_PROMPT, BCTI_ITEMS)]},
           {"id": "dialogue", "title": "Conversation with an AI", "components": [ref(
               AID + "dialogue", page_one=PAGE_ONE, page_two=PAGE_TWO, rating_prompt=RATING,
               accuracy_prompt="Is this an accurate summary of what you believe?",
               chat_intro="You will now have a conversation with an artificial intelligence (AI) about this topic.",
               rounds=3)]},
           {"id": "bcti_post", "title": "Conspiracy beliefs (after)", "components": [ask(BCTI_PROMPT, BCTI_ITEMS)]}],
    conditions=[condition("treatment", "Treatment: AI argues against the participant's conspiracy theory")] + [
        condition(key, label, ("/participants/1/agent/config/system_prompt", prompt))
        for key, (label, prompt) in CONTROLS.items()],
    actions=40)

COSTELLO = {
    "id": "ai-dialogue-conspiracy-beliefs",
    "name": "Durably reducing conspiracy beliefs through dialogues with AI",
    "description": (
        "Original study: Costello, T. H., Pennycook, G., & Rand, D. G. (2024). Durably reducing conspiracy beliefs "
        "through dialogues with AI. Science, 385(6714), eadq1814. https://doi.org/10.1126/science.adq1814. In Study 1, "
        "774 US adults (CloudResearch Connect, census quotas) described a conspiracy theory they found credible and "
        "the evidence for it; GPT-4 Turbo summarised it in one sentence, they rated their confidence that the summary "
        "was true (0-100), then had a three-round conversation with GPT-4 Turbo, which in the treatment condition was "
        "told to persuade them that the theory is not supported, and in three control conditions discussed the "
        "American medical system, firefighters, or cats versus dogs (pooled in the analysis; 60% treatment, 40% "
        "control). Participants rating below 50 or saying the summary was inaccurate were excluded. Belief in the "
        "focal theory fell by 16.8 points more in treatment than control (95% CI 13.8 to 19.7; d = 1.15): 21.43% "
        "versus 1.04%, and 27.4% versus 2.4% of participants ended below 50. Belief in the other conspiracies of the "
        "Belief in Conspiracy Theories Inventory (BCTI) also fell (-3.05 points in treatment, +1.64 in control). "
        "Study 2 replicated the effect (-12.3 points; 19.41% versus 2.94%), and the effect held at 10 days and 2 "
        "months. This template runs one participant per run, who answers the 15 BCTI statements, the two "
        "elicitation questions, rates the AI's summary and whether it is accurate, talks with an AI participant "
        "(three AI messages, the first answering the elicitation), rates the summary again and answers the BCTI "
        "again, with the paper's verbatim questions, scale anchors, summary prompt and system prompts ({{"
        "conspiracyTheory}} is the summary and {{userBeliefLevel}} the pre-rating). Conditions: treatment and the "
        "three control arms. The participant is a Panel participant who draws one of forty US adult personas "
        "written for this template to roughly match census shares of gender, age, race and ethnicity, education and "
        "region; the personas hold demographics only, so each participant chooses their own conspiracy theory, as "
        "in the paper. The AI is a separate participant whose system prompt is the paper's own, not the participant "
        "prompt. Differences from the paper: participants are language models, not people; the AI is whatever "
        "model you choose, not GPT-4 Turbo, and gets the conversation as one JSON message rather than as chat turns, "
        "with a sentence the platform adds asking for a JSON reply; both elicitation answers form the passage that "
        "is summarised and the first user message; the BCTI instructions and the accuracy question ('Is this an "
        "accurate summary of what you believe?') and the text introducing the AI are written for this template; "
        "the three true-conspiracy items answered with the BCTI are left out because their wording is not "
        "available; BCTI items overlapping the participant's own theory are not removed from the BCTI change; "
        "the paper also excluded responses that were not genuine conspiracy theories, which is not done here; runs "
        "continue after a participant would be excluded, and the measures leave them out; the AI participant also "
        "receives the BCTI questionnaires and answers them at once without a model, and the measures leave it "
        "out; the 60/40 split is not built in: run the treatment three times as many repetitions as each control, "
        "and pool the controls; the follow-ups at 10 days and 2 months cannot be run. Compare the belief change "
        "of treatment minus the pooled controls with the paper's 16.8 points, the percent change with 21.43% "
        "versus 1.04%, the share below 50 with 27.4% versus 2.4%, and the BCTI change with -3.05 versus +1.64. "
        + SIM.replace("each is a Model participant", "the participant is a Panel participant and the AI a model "
                      "behaviour")),
    "spec": COSTELLO_SPEC,
}

TEMPLATES = [COSTELLO]
