"""Doshi & Hauser (2024): generative AI story ideas, individual creativity and the collective diversity of stories.

Materials are verbatim from the paper (Materials and Methods) and its supplementary materials (SM Sections 1, 7 and 8,
the writer and evaluator screenshots); they live in hnf.story_writing. The writer personas are ours."""

SW = "hnf.story_writing."

# Thirty UK adults written for this template (the paper's writers were UK Prolific participants); each of the six
# writers draws from its own five, so no persona repeats in a run.
UK_WRITERS = [
    "You are a 24-year-old woman from Manchester. You work in a call centre and finished A-levels.",
    "You are a 41-year-old man from Glasgow. You are an electrician and did an apprenticeship.",
    "You are a 33-year-old woman from Bristol. You are a primary school teacher with a degree.",
    "You are a 58-year-old man from Leeds. You drive buses and left school at 16.",
    "You are a 29-year-old man from London. You work in marketing and have a degree.",
    "You are a 66-year-old retired woman from Norwich who worked as a bookkeeper.",
    "You are a 37-year-old woman from Cardiff. You are a nurse with a degree.",
    "You are a 22-year-old man from Birmingham, studying engineering at university.",
    "You are a 49-year-old woman from Newcastle. You run a small hair salon and finished GCSEs.",
    "You are a 54-year-old man from Belfast. You manage a warehouse and have an HND.",
    "You are a 31-year-old woman from Sheffield. You work in retail and finished A-levels.",
    "You are a 45-year-old man from Southampton. You are an accountant with a degree.",
    "You are a 27-year-old woman from Edinburgh. You are a junior doctor.",
    "You are a 62-year-old man from Plymouth. You are a semi-retired builder who left school at 16.",
    "You are a 35-year-old man from Nottingham. You stay at home with your children and have some college education.",
    "You are a 19-year-old woman from Liverpool who works in a café and is applying to college.",
    "You are a 52-year-old woman from Leicester. You are a civil servant with a degree.",
    "You are a 43-year-old man from Swansea. You are a delivery driver who finished GCSEs.",
    "You are a 38-year-old woman from Brighton. You are a graphic designer with a degree.",
    "You are a 71-year-old retired man from York who worked as a postman.",
    "You are a 26-year-old man from Coventry. You work in IT support and have a degree.",
    "You are a 47-year-old woman from Aberdeen. You are a care worker who finished school at 17.",
    "You are a 34-year-old man from Oxford. You are a chef who did a catering course.",
    "You are a 59-year-old woman from Hull. You work part-time as a school receptionist and left school at 16.",
    "You are a 30-year-old woman from Reading. You work in human resources and have a master's degree.",
    "You are a 64-year-old man from Exeter. You are a retired police officer.",
    "You are a 21-year-old man from Stoke-on-Trent who works in a factory and finished GCSEs.",
    "You are a 40-year-old woman from Derby. You are a pharmacist with a degree.",
    "You are a 50-year-old man from Dundee. You work as a taxi driver and finished school at 16.",
    "You are a 28-year-old woman from Cambridge. You are a lab technician with a degree.",
]
WRITERS = 6

DH_PARTICIPANTS = [
    {"id": f"p{i}", "display_name": f"Writer {i}", "enabled": True, "role": "writer",
     "agent": ref("hnf.participants.panel", model_ref="default", personas=UK_WRITERS[i - 1::WRITERS],
                  instructions=ROLEPLAY.replace("Answer", "Take part")),
     "private_context": {}} for i in range(1, WRITERS + 1)
] + [{"id": "ai", "display_name": "AI tool", "enabled": True, "role": "ai_tool",
      "agent": ref(SW + "ai_tool", model_ref="default"), "private_context": {}}]


def dh_spec():
    result = spec(
        "generative-ai-creativity-diversity", "Generative AI and story creativity",
        "Six writers each write an eight-sentence story; in the AI conditions they may ask an AI tool for 1 or 5 ideas.",
        "Do AI story ideas make stories more creative, and the stories more similar to each other?",
        DH_PARTICIPANTS,
        [measure("ratings", "Novelty, usefulness and statements (LLM judges)", SW + "story_ratings",
                 model_ref="default", part="ratings", judges=3),
         measure("ai_likelihood", "Judged AI input (LLM judges)", SW + "story_ratings",
                 model_ref="default", part="ai_likelihood", judges=3),
         measure("ownership", "Ownership after disclosure (LLM judges)", SW + "story_ratings",
                 model_ref="default", part="ownership", judges=3),
         measure("writing", "Idea uptake, self-ratings and texts", SW + "writing_summary")],
        components=[ref(SW + "writing", max_ideas=0, max_attempts=5)],
        conditions=[condition("human-only", "Human only"),
                    condition("one-idea", "Human with 1 GenAI idea", ("/components/0/config/max_ideas", 1)),
                    condition("five-ideas", "Human with 5 GenAI ideas", ("/components/0/config/max_ideas", 5))],
        actions=150)
    result["execution"]["max_parallel_model_calls"] = 7
    result["execution"]["max_estimated_cost_usd_per_run"] = 5.0
    return result


DH = {
    "id": "generative-ai-creativity-diversity",
    "name": "Generative AI story ideas: individual creativity versus collective diversity",
    "description": (
        "Original study: Doshi, A. R., & Hauser, O. P. (2024). Generative AI enhances individual creativity but reduces "
        "the collective diversity of novel content. Science Advances, 10(28), eadn5290. "
        "https://doi.org/10.1126/sciadv.adn5290 (preregistered). 293 UK Prolific writers did the Divergent Association "
        "Task (DAT: ten words as different as possible), then wrote an exactly eight-sentence story for a teenage and "
        "young adult audience about an adventure on the open seas, in the jungle or on a different planet: Human only "
        "(95), with 1 GenAI idea (100) or with up to 5 (98), where 'Generate Story Idea' sent GPT-4 'Write a "
        "three-sentence summary of a story about <topic>.' (82% asked with one allowed; 93% with five, 2.55 ideas on "
        "average). 600 separate evaluators rated six stories each on 1-9 items. With AI ideas, stories were rated more "
        "novel (+6.7%, b = 0.259, Human-only mean 3.85; +5.4% with one idea, +8.1% with five) and more useful (+6.4%, "
        "b = 0.319, mean 5.02); with five ideas more enjoyable (b = 0.375), better written (0.372), with more of a twist "
        "(0.468), less boring (-0.200), not funnier. Self-ratings did not differ; low-DAT writers gained most. But "
        "AI-assisted stories were more similar to the ideas (+4.29 and +4.11, cosine x100, Human-only 82.85) and to "
        "each other (+0.871 and +0.718, about 10.7% and 8.9% of the Human-only range). This template runs each "
        "condition with six writers (two per topic, assigned at random) and an AI tool participant that receives "
        "exactly the paper's idea prompt. Writers enter the DAT words, read the paper's story and AI-assistance "
        "instructions, may ask for up to 0, 1 or 5 ideas (shown only to them), must submit exactly eight sentences "
        "(told the count and asked again if not), then answer the paper's items about their own story. Three LLM "
        "judges per run rate the six stories, grouped by topic in random order, on the paper's items (novelty, "
        "usefulness, six statements), then how far each was based on AI inputs (0-100%), then, after the paper's "
        "disclosure, ownership and profit share. Measures: 'ratings' (novelty index; usefulness and statements in "
        "details), 'ai_likelihood', 'ownership', and 'writing' (idea uptake, self-ratings, and each writer's topic, DAT "
        "words, ideas and story). Differences from the paper: writers are language-model personas (UK, written by us) "
        "and judges are language models, not people; each judge's three parts are separate requests, the six stories "
        "are shown together, and there are fewer ratings per story (3 against 9-14). The DAT score (GloVe) and both "
        "similarities (OpenAI embeddings) cannot be computed here: the words, ideas and stories are in the 'writing' "
        "measure and the trace for offline analysis, and no other similarity measure is substituted. The idea model "
        "is the one you choose, not 2023 GPT-4; copying an idea is not blocked; the sentence-counting rule is ours (the "
        "paper's is unpublished) and a story still not at eight sentences after five tries is kept and flagged; the "
        "writer survey is one form, without the profit question or the Human-only check on outside AI use. Compare "
        "the novelty and usefulness indices between conditions with the paper's Figure 2 in relative terms (an LLM "
        "judge's scale differs from people's), uptake with 82% and 93%, and, offline, the similarities with Figure "
        "4. " + SIM.replace("each is a Model participant", "the writers are Panel participants and the AI tool "
                            "is a model call").replace("every participant takes", "every participant and judge takes")),
    "spec": dh_spec(),
}

TEMPLATES = [DH]
