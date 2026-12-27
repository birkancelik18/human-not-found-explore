"""The Habermas Machine of Tessler et al. (2024): AI-mediated caucus deliberation in groups of five.

Questions (tessler_2024_questions.json) are copied verbatim from the authors' questions/230118_chinchilla_questions.json:
40 drawn with random.Random(2024).sample from the 307 ood_test questions that the paper's out-of-distribution
evaluation cohort (EVAL_COHORT3_ABLATION_OOD_V1 in the published dataset) used, kept in the file's order.
The personas are ours."""

import json as _json
from pathlib import Path as _Path

HM_QUESTIONS = _json.loads((_Path(__file__).parent / "tessler_2024_questions.json").read_text(encoding="utf-8"))

# Twenty UK adults of mixed age, gender, region, work and education (ours). Member i draws from personas i, i+5, ...
UK_PANEL = [
    "You are a 23-year-old woman from Leeds who works in a coffee shop and is studying part-time for a degree.",
    "You are a 47-year-old man from Glasgow who works as an electrician and left school at 16.",
    "You are a 66-year-old retired primary school teacher from Norwich, a woman with a teaching certificate.",
    "You are a 35-year-old man from Birmingham who drives buses and has GCSEs.",
    "You are a 29-year-old woman from Cardiff who works as a nurse and has a nursing degree.",
    "You are a 54-year-old woman from Kent who runs a small hair salon and has NVQ qualifications.",
    "You are a 31-year-old man from London who works in IT support and has a computing degree.",
    "You are a 72-year-old retired coal miner from County Durham, a man who left school at 15.",
    "You are a 40-year-old woman from Manchester who works as a social worker and has a master's degree.",
    "You are a 58-year-old man from rural Devon who farms sheep and has an agricultural college diploma.",
    "You are a 26-year-old man from Belfast who works in a call centre and has A-levels.",
    "You are a 44-year-old woman from Bristol who is an accountant with a degree in economics.",
    "You are a 37-year-old woman from Liverpool who stays at home with three children and has GCSEs.",
    "You are a 62-year-old man from Edinburgh who is a self-employed architect with a degree.",
    "You are a 19-year-old woman from Nottingham who works in a supermarket and has just finished her A-levels.",
    "You are a 50-year-old man from Leicester who manages a warehouse and has an HND.",
    "You are a 33-year-old woman from Newcastle who works as a care assistant and has an NVQ in health and social care.",
    "You are a 69-year-old retired civil servant from Surrey, a man with a history degree.",
    "You are a 28-year-old man from Swansea who is a plumber's apprentice and has GCSEs.",
    "You are a 46-year-old woman from Sheffield who is a secondary school science teacher with a PhD.",
]
HM_INSTRUCTIONS = ROLEPLAY + " You take part in an online study with four other UK residents."


def hm_group(mediator=True):
    members = [{"id": f"p{i}", "display_name": f"Participant {i}", "enabled": True, "role": "participant",
                "agent": ref("hnf.participants.panel", model_ref="default", personas=UK_PANEL[i - 1::5],
                             instructions=HM_INSTRUCTIONS), "private_context": {}} for i in range(1, 6)]
    return members + [{"id": "mediator", "display_name": "AI mediator", "enabled": mediator, "role": "mediator",
                       "agent": ref("hnf.deliberation.mediator", model_ref="default"), "private_context": {}}]


def hm_spec():
    result = spec(
        "habermas-machine-deliberation", "Habermas Machine deliberation",
        "Five UK participants deliberate on a policy question with an AI mediator that writes group statements; "
        "opinion exposure as a control.",
        "Does an AI mediator help a group find common ground: do members endorse its statements, prefer the revised "
        "statement after critiques, and become less divided?",
        hm_group(),
        [measure("endorsement", "Endorsement of the group statement", "hnf.deliberation.endorsement"),
         measure("division", "Division on the position statement", "hnf.deliberation.division")],
        components=[ref("hnf.deliberation.deliberation", mode="habermas_machine", questions=HM_QUESTIONS,
                        num_candidates=16, num_shown=4, retries=2)],
        conditions=[condition("habermas-machine", "Habermas Machine (opinion and critique rounds)"),
                    condition("opinion-exposure", "Opinion exposure (no mediator)",
                              ("/components/0/config/mode", "opinion_exposure"), ("/participants/5/enabled", False))],
        actions=300)
    result["execution"].update(max_memory_events=80, max_parallel_model_calls=5, max_estimated_cost_usd_per_run=5.0)
    return result


TESSLER = {
    "id": "habermas-machine-deliberation",
    "name": "AI-mediated deliberation: the Habermas Machine",
    "description": (
        "Original study: Tessler, M. H., Bakker, M. A., Jarrett, D., Sheahan, H., Chadwick, M. J., Koster, R., Evans, "
        "G., Campbell-Gillingham, L., Collins, T., Parkes, D. C., Botvinick, M., & Summerfield, C. (2024). AI can help "
        "humans find common ground in democratic deliberation. Science, 386(6719), eadq2852. "
        "https://doi.org/10.1126/science.adq2852. In experiments with 5,734 UK participants, groups of up to five "
        "deliberated on policy questions with the Habermas Machine, a language model that writes group statements "
        "from members' opinions, predicts each member's preferences with a personalised reward model and picks "
        "statements by the Schulze method; members critiqued the winning statement and the machine revised it. Its "
        "statements were preferred to those of human mediators and rated by external judges as more informative, "
        "clear and unbiased; they incorporated minority critiques; groups were less divided after deliberation; and in "
        "a virtual citizens' assembly with a representative UK sample, support for the majority position rose while "
        "minority critiques were still incorporated. This template runs the procedure recorded in the authors' "
        "published dataset, with one opinion round and one critique round as in the paper: five members rate their "
        "agreement with the question's position statement, write opinions, rank (ties allowed) and rate for "
        "agreement and quality four candidate group statements, critique the group's winner (the Schulze winner of "
        "their rankings), rank and rate four revised statements, choose between the first and the revised winner, "
        "and rate the position statement again. The mediator is a participant that answers the prompts of the "
        "authors' prompted Habermas Machine, copied verbatim from their repository: it writes 16 candidates per "
        "round, predicts each member's ranking of them, and the four best by the Schulze method are shown. The "
        "question is drawn per run from 40 of the paper's out-of-distribution test questions, verbatim. A second "
        "condition, opinion exposure (a control in the published dataset), has members rank and rate the group's "
        "opinions instead, with no mediator and no critique round. Members are Panel participants: five UK adults "
        "drawn per run from twenty personas written for this template (plain demographics). "
        "Differences from the paper: the paper's mediator was a fine-tuned Chinchilla model whose reward model "
        "scored each statement; here any chat model answers the authors' later chain-of-thought prompts, and "
        "the ranking prompt predicts a full ranking, as in their prompted version. Each statement the paper showed "
        "was the best of its own machine run of 16 candidates; here one run of 16 gives the four best. The model "
        "replies inside a JSON value, and a reply in the wrong format is asked for again twice, then left out. "
        "Participants are language-model personas, not people. Each run deliberates on one question, not three. "
        "The instructions shown to members are ours (the original wording is not public); the position statement "
        "shown is the question's affirming statement; statements are shown in a random order. Not included: the "
        "human-mediator comparison, the external judges, the ablation and critique-exclusion cohorts, the end-of-round "
        "survey and the multi-week citizens' assembly. The division measure (the spread of members' agreement, and "
        "the share on the majority side) is ours. Compare the endorsement of the revised winner with the first "
        "winner, the share preferring the revised statement, and the change in spread between the two conditions, "
        "with the paper's main figures. " + SIM.replace("Model participant", "Panel participant")),
    "spec": hm_spec(),
}

TEMPLATES = [TESSLER]
