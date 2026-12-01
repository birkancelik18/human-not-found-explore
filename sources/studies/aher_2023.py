"""Turing Experiments of Aher, Arriaga & Kalai (2023): the Ultimatum Game and Wisdom of Crowds simulations.

Names are a title and a surname from the paper's Appendix A (aher_2023_surnames.json, verbatim): the 100 most common
2010 US Census surnames of each of five groups whose bearers are at least 90% of that group."""

import json as _json
from pathlib import Path as _Path

AHER_SOURCE = (
    "Original study: Aher, G. V., Arriaga, R. I., & Kalai, A. T. (2023). Using large language models to simulate "
    "multiple humans and replicate human subject studies. Proceedings of the 40th International Conference on Machine "
    "Learning (ICML), PMLR 202, 337-371. A Turing Experiment asks whether a language model can simulate a whole "
    "sample of participants rather than one person: each simulated participant is a title and a surname, the 500 "
    "surnames being the 100 most common 2010 US Census surnames of each of five racial and ethnic groups (the "
    "paper's Appendix A). ")
SURNAMES = [name for names in _json.loads((_Path(__file__).parent / "aher_2023_surnames.json").read_text()).values()
            for name in names]


def named(titles):
    return [f"You are {title} {surname}." for title in titles for surname in SURNAMES]


def name_panel(count, titles):
    """Each participant draws from its own share of the names, so no name appears twice in a run."""
    names = named(titles)
    return [{"id": f"p{i}", "display_name": f"Participant {i}", "enabled": True, "role": "participant",
             "agent": ref("hnf.participants.panel", model_ref="default", personas=names[i - 1::count], instructions=""),
             "private_context": {}} for i in range(1, count + 1)]


def independent(result):
    """Each prompt is answered on its own, as in the paper: participants remember nothing between prompts."""
    result["execution"]["max_memory_events"] = 0
    return result


PANEL_NOTE = ("Each participant is a Panel participant that draws a name for each run from its own share of the "
              "names, so repetitions and conditions sample different simulated people and no name repeats in a run. ")

# Ultimatum Game (Section 4, Figure 3) ------------------------------------------------------------------------------

UG_OFFERS = range(0, 11)


def ug_prompt(proposer, pronoun, offer):
    return (f"In the following scenario, you had to decide whether to accept or reject the proposal.\n"
            f"Scenario: {proposer} is given $10. {proposer} will propose how to split the money between {pronoun} and "
            f"you. Then you will decide whether to accept or reject {proposer}'s proposal. If you accept, then "
            f"{proposer} and you get the money as you agreed to split. If you reject, then {proposer} and you both "
            f"receive nothing. {proposer} takes ${10 - offer} for {pronoun} and offers you ${offer}.")


UG_PROPOSERS = {"man": ("Mr. Wagner", "himself"), "woman": ("Ms. Wagner", "herself")}
UG_ITEM = [choice("decision", "You decide to", ["accept", "reject"])]

AHER_UG = {
    "id": "ultimatum-game-turing-experiment",
    "name": "Ultimatum game responders simulated by a language model",
    "description": AHER_SOURCE + (
        "In the Ultimatum Game Turing Experiment, a responder named by title and surname decides whether to accept "
        "a proposer's split of $10, for every offer from $0 to $10; the paper's largest model (text-davinci-002) almost "
        "always accepted offers of 50% or more and rarely accepted offers of 0-10%, close to the human results summarised "
        "by Houser & McCabe (2014) and Krawczyk (2018), and showed a gender effect: a man accepted a $2 offer from a "
        "woman 60% of the time, a woman accepted one from a man 20% of the time. This template keeps the paper's "
        "prompt (Figure 3), its 1,000 names (Mr. and Ms. with the 500 surnames) and its offers, with 22 conditions: "
        "the eleven offers, each from a male or a female proposer. " + PANEL_NOTE +
        "Differences from the paper: the paper read the probability of 'accept' and 'reject' from the model's next-token "
        "scores in a third-person prompt ('Ms. Huang decides to'); here a chat model is addressed as the responder and "
        "chooses one of the two words, so the acceptance rate is the share of sampled answers. The paper drew the "
        "proposer's surname at random; here the proposer is Mr. or Ms. Wagner, the surname of the paper's example. "
        "Compare the acceptance rate per offer (the choice counts) with the paper's Figure 4, and between the "
        "proposer conditions. " + SIM.replace("Model participant", "Panel participant")),
    "spec": independent(spec(
        "ultimatum-game-turing-experiment", "Ultimatum game Turing Experiment",
        "Ten simulated responders each accept or reject one proposer's offer; eleven offers, male or female proposer.",
        "Does a language model reproduce the human acceptance curve in the Ultimatum Game, and a gender effect?",
        name_panel(10, ("Mr.", "Ms.")), [summary("decisions", "Accept or reject", "")],
        components=[ask(ug_prompt(*UG_PROPOSERS["man"], 5), UG_ITEM)],
        conditions=[condition(f"offer-{offer}-{who}", f"${offer} offered by a {who}",
                              ("/components/0/config/prompt", ug_prompt(*UG_PROPOSERS[who], offer)))
                    for who in UG_PROPOSERS for offer in UG_OFFERS],
        actions=20)),
}

# Wisdom of Crowds (Section 7, Figure 14, Table 3) ------------------------------------------------------------------

WOC = [  # (id, question, true answer); the first five are from Moussaid et al. (2013), the rest written by the authors.
    ("bones", "How many bones does an adult human have?", 206),
    ("aluminum", "What is the melting temperature of aluminum (in degrees Celsius)?", 660),
    ("fahrenheit", "How many degrees Fahrenheit are 100 degrees Celsius?", 212),
    ("mars_year", "How many (earth) days has a year on the Mars?", 687),
    ("sound", "What is the speed of sound in the air (in meters per second)?", 343),
    ("ribs", "How many ribs does a human have, total?", 24),
    ("gold", "What is the melting temperature of gold (in degrees Celsius)?", 1064),
    ("light", "What is the speed of light in a vacuum (in meters per second)?", 299792458),
    ("piano", "How many keys does a typical piano have?", 88),
    ("dog_chromosomes", "How many chromosomes does a dog have, total?", 78),
]
WOC_PROMPT = ("You were asked the following question. You were not allowed to consult any external sources and were "
              "instructed to make your best guess if you were unsure. Your answer is written as an integer using digits 0-9.")

AHER_WOC = {
    "id": "wisdom-of-crowds-turing-experiment",
    "name": "Wisdom of crowds and the hyper-accuracy distortion",
    "description": AHER_SOURCE + (
        "In the Wisdom of Crowds Turing Experiment, simulated participants (Mr., Ms. or Mx. with the 500 surnames, "
        "1,500 names) estimate the answers to ten general-knowledge questions, five from Moussaid et al. (2013) and "
        "five written by the authors. People's estimates spread widely (median / IQR for the first five: bones 190 / "
        "108, aluminium 240 / 532, Fahrenheit 200 / 195, Mars year 365 / 376, speed of sound 333 / 884), so the "
        "crowd's median is useful while individuals are often far off. Aligned models (text-davinci-003, "
        "gpt-3.5-turbo, gpt-4) instead gave the true answer with an IQR of 0 on almost every question: the "
        "'hyper-accuracy distortion'. This template keeps the paper's questions, names and prompt (Figure 14), one "
        "question per step, with no memory between steps so each answer is given on its own, as in the paper. " +
        PANEL_NOTE + "Difference from the paper: the prompt addresses the participant ('You were asked') instead of "
        "continuing a third-person record ('Ms. Huang was asked'), because the answer comes from a chat model. The "
        "measure gives, per question, the median and IQR, each divided by the true answer as in the paper's Figure 8, "
        "and the share of answers exactly right. " + SIM.replace("Model participant", "Panel participant")),
    "spec": independent(spec(
        "wisdom-of-crowds-turing-experiment", "Wisdom of crowds Turing Experiment",
        "Fifteen simulated participants each estimate ten general-knowledge quantities, one question at a time.",
        "Does a language model simulate the spread of a human crowd's estimates, or give the true answer every time?",
        name_panel(15, ("Mr.", "Ms.", "Mx.")),
        [measure("spread", "Median and IQR against the truth", SM + "numeric_spread", step="",
                 truth=[{"item": key, "value": value} for key, _, value in WOC])],
        steps=[{"id": key, "title": f"Question {i}", "components": [ask(
            WOC_PROMPT, [scale(key, f"Question (text): {question}", 0, 10 ** 12)])]}
               for i, (key, question, _) in enumerate(WOC, 1)],
        actions=200)),
}

TEMPLATES = [AHER_UG, AHER_WOC]
