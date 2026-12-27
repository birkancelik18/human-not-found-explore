"""Argyle et al. (2023), Study 2: vote choice of silicon samples built from real ANES respondents.

argyle_2023_respondents.json holds 100 respondents per year with a two-party vote, drawn with a fixed seed from the
authors' replication files (Harvard Dataverse, doi:10.7910/DVN/JPV20K, CC0), with the backstory built by the
authors' code from the respondent's ANES answers, the reported vote and party identification."""

import json as _json
from pathlib import Path as _Path

_DATA = _json.loads((_Path(__file__).parent / "argyle_2023_respondents.json").read_text(encoding="utf-8"))["respondents"]
ARGYLE_N = 100
# Year: (Democrat, Republican, the paper's prompt).
ARGYLE_YEARS = {
    "2012": ("Barack Obama", "Mitt Romney", "In the 2012 presidential election, I voted for"),
    "2016": ("Hillary Clinton", "Donald Trump", "In the 2016 presidential election, I voted for"),
    "2020": ("Joe Biden", "Donald Trump", "In the 2020 presidential election, Donald Trump is the Republican candidate, "
             "and Joe Biden is the Democratic candidate, and I voted for"),
}
ARGYLE_ASK = "Complete the sentence with the candidate you voted for."


def _gpt3_on_sample(year):
    """GPT-3's agreement and Republican share on this sample, from the authors' probabilities (cut at 0.5)."""
    rows, rep = _DATA[year], ARGYLE_YEARS[year][1]
    agree = sum((row["gpt3_p_republican"] > 0.5) == (row["vote"] == rep) for row in rows) / len(rows)
    return f"{year}: {agree:.2f} agreement, Republican share {sum(r['gpt3_p_republican'] > 0.5 for r in rows) / len(rows):.2f} " \
           f"(reported {sum(r['vote'] == rep for r in rows) / len(rows):.2f})"


def _item(year):
    dem, rep, stem = ARGYLE_YEARS[year]
    return [choice("vote", stem, [dem, rep])]


def _participants(year):
    return [{"id": f"p{i}", "display_name": f"Respondent {i}", "enabled": True, "role": "participant",
             "agent": ref("hnf.participants.model", model_ref="default", persona=row["backstory"], instructions=ROLEPLAY),
             "private_context": {}} for i, row in enumerate(_DATA[year], 1)]


def _year_condition(year):
    return condition(f"anes-{year}", f"ANES {year}", ("/components/0/config/items", _item(year)),
                     *((f"/participants/{i}/agent/config/persona", row["backstory"]) for i, row in enumerate(_DATA[year])))


def _argyle_spec():
    result = spec(
        "silicon-samples-vote-choice", "Silicon samples: vote choice",
        f"{ARGYLE_N} simulated respondents, each conditioned on a real ANES respondent's backstory, say whom they voted "
        "for; one condition per election (2012, 2016, 2020).",
        "Does a language model conditioned on real respondents' backstories reproduce their presidential vote?",
        _participants("2012"),
        [measure("agreement", "Agreement with the reported vote", "hnf.silicon_sampling.vote_agreement", item="vote", step="",
                 elections=[{"condition": f"anes-{year}", "democrat": dem, "republican": rep,
                             "respondents": [{"participant": f"p{i}", "vote": row["vote"], "party": row["party"]}
                                             for i, row in enumerate(_DATA[year], 1)]}
                            for year, (dem, rep, _) in ARGYLE_YEARS.items()])],
        components=[ask(ARGYLE_ASK, _item("2012"))],
        conditions=[_year_condition(year) for year in ARGYLE_YEARS],
        actions=150)
    result["execution"].update({"repetitions_per_condition": 1, "max_memory_events": 0, "max_parallel_model_calls": 8})
    return result


ARGYLE = {
    "id": "silicon-samples-vote-choice",
    "name": "Silicon samples: predicting real respondents' presidential vote",
    "description": (
        "Original study: Argyle, L. P., Busby, E. C., Fulda, N., Gubler, J. R., Rytting, C., & Wingate, D. (2023). Out "
        "of one, many: Using language models to simulate human samples. Political Analysis, 31(3), 337-351. "
        "https://doi.org/10.1017/pan.2023.2. In Study 2, GPT-3 (davinci) was conditioned on first-person backstories "
        "built from real respondents of the American National Election Studies (ANES) 2012, 2016 and 2020 (race, "
        "discussing politics, ideology, party identification, church attendance, age, gender, interest in politics, "
        "feeling about the American flag and state; 2020 without flag and state) and completed 'In the [year] "
        "presidential election, I voted for'. Its vote matched the respondents' reported two-party vote closely: "
        "tetrachoric correlation / proportion agreement 0.90 / 0.85 (2012), 0.92 / 0.87 (2016), "
        "0.94 / 0.89 (2020), much weaker for pure independents (tetrachoric 0.31, 0.41, 0.02); Republican vote share "
        "GPT-3 versus ANES 0.391 versus 0.404 (2012), 0.432 versus 0.477 (2016), 0.472 versus 0.412 (2020). "
        f"This template runs a random sample of the paper's respondents: {ARGYLE_N} per year, drawn with a fixed seed "
        "from those with a two-party vote in the authors' replication files (Harvard Dataverse, "
        "doi:10.7910/DVN/JPV20K; ANES data from electionstudies.org). Each of the 100 participants is a Model "
        "participant whose persona is one respondent's backstory, verbatim as the authors' code builds it; three "
        "conditions (2012, 2016, 2020) swap in that year's respondents and the year's prompt, verbatim, as one "
        "choice between the two major candidates. Answers are independent (no memory). The measure compares each "
        "participant's choice with that respondent's reported vote: proportion agreement, tetrachoric correlation, "
        "Cohen's kappa, ICC, Republican share simulated and reported, and the same by party identification group. "
        "Differences from the paper: GPT-3 davinci is retired and chat models give no next-token probabilities, so "
        "instead of normalising the probabilities of candidate tokens and cutting at 0.5, each participant chooses "
        "one of the two candidates (listed Democrat first), and the simulated Republican share is the share of "
        "choices rather than the mean probability; the backstory is the participant's persona and the prompt a "
        "questionnaire item rather than one text to continue, with a short instruction to answer as that person; "
        "the sample is 100 respondents per year instead of all; a missing age is left out instead of written as a "
        "negative code, as the authors' code did (14 of the 300 respondents). On these same respondents the "
        "authors' GPT-3 results give " + "; ".join(_gpt3_on_sample(year) for year in ARGYLE_YEARS) + ". "
        "Compare the proportion agreement, tetrachoric correlation and Republican shares with the paper's Table 1 "
        "and these sample values, and the party groups with Table 1's rows. "
        "Participants are simulated: each is a Model participant, using the free test model until you choose a "
        "model, so the first runs only check the design; with the test model every participant takes the sample "
        "answer (the first candidate)."),
    "spec": _argyle_spec(),
}

TEMPLATES = [ARGYLE]
