"""Tests for the silicon-sampling measure. Run: python -m pytest -q (from this folder)."""

import math
from statistics import NormalDist

import component as mod


def said(actor, value):
    return {"event_type": "action_applied", "step_id": None, "actor_id": actor,
            "payload": {"action_type": "questionnaire.answers", "value": {"vote": value}}}


def test_self_test():
    assert mod.self_test()["ok"]


def test_bivariate_cdf_against_grid_integration():
    a, b, rho = -0.4, 0.9, 0.6
    step, total, pdf = 0.01, 0.0, NormalDist().pdf
    for i in range(int((a + 8) / step)):  # P(X <= a, Y <= b) = integral of phi(x) Phi((b - rho x) / sqrt(1 - rho^2))
        x = -8 + (i + 0.5) * step
        total += pdf(x) * NormalDist().cdf((b - rho * x) / math.sqrt(1 - rho * rho)) * step
    assert abs(mod.bivariate_cdf(a, b, rho) - total) < 1e-5
    assert abs(mod.bivariate_cdf(0, 0, 0.5) - (0.25 + math.asin(0.5) / (2 * math.pi))) < 1e-9


def test_tetrachoric_unequal_margins_reproduces_cell():
    table = [[60, 5], [10, 25]]
    rho = mod.tetrachoric(table)
    a, b = NormalDist().inv_cdf(0.65), NormalDist().inv_cdf(0.70)
    assert abs(mod.bivariate_cdf(a, b, rho) - 0.60) < 1e-6 and 0.8 < rho < 0.95


def test_tetrachoric_none_without_variation():
    assert mod.tetrachoric([[5, 0], [5, 0]]) is None


def test_kappa_and_icc_perfect_and_textbook():
    assert mod.kappa([(0, 0), (1, 1)]) == 1.0
    pairs = [(1, 1)] * 20 + [(1, 0)] * 5 + [(0, 1)] * 10 + [(0, 0)] * 15  # po = .7, pe = .5 -> kappa .4
    assert abs(mod.kappa(pairs) - 0.4) < 1e-12
    assert abs(mod.icc([(1, 1), (2, 2), (3, 3)]) - 1.0) < 1e-12


def test_vote_agreement_uses_the_condition_and_party_groups():
    elections = [
        {"condition": "y1", "republican": "R1", "democrat": "D1", "respondents": [{"participant": "p1", "vote": "R1", "party": 7}]},
        {"condition": "y2", "republican": "R2", "democrat": "D2", "respondents": [
            {"participant": "p1", "vote": "R2", "party": 7}, {"participant": "p2", "vote": "D2", "party": 1},
            {"participant": "p3", "vote": "D2", "party": 4}, {"participant": "p4", "vote": "R2", "party": 4}]}]
    events = [said("p1", "R2"), said("p2", "D2"), said("p3", "R2"), said("p4", "R2")]
    result = mod.vote_agreement({"config": {"item": "vote", "step": "", "elections": elections},
                                 "experiment": {"condition_id": "y2"}, "authorized_events": events})
    d = result["details"]
    assert result["status"] == "ok" and result["value"] == 0.75
    assert d["republican_share_reported"] == 0.5 and d["republican_share_simulated"] == 0.75
    assert d["by_party_id"]["independents"]["n"] == 2 and d["by_party_id"]["strong partisans"]["proportion_agreement"] == 1.0
    assert d["table_reported_by_simulated"] == [[1, 1], [0, 2]]


def test_vote_agreement_degenerate_answers_still_ok():
    elections = [{"condition": "c", "republican": "R", "democrat": "D", "respondents": [
        {"participant": "p1", "vote": "R", "party": 7}, {"participant": "p2", "vote": "D", "party": 1}]}]
    result = mod.vote_agreement({"config": {"item": "vote", "step": "", "elections": elections},
                                 "experiment": {"condition_id": "c"}, "authorized_events": [said("p1", "D"), said("p2", "D")]})
    assert result["status"] == "ok" and result["value"] == 0.5 and result["details"]["tetrachoric"] is None
