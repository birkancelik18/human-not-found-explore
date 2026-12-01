"""Silicon sampling: agreement between simulated and real respondents' two-party vote (Argyle et al., 2023, Study 2)."""

import math
from statistics import NormalDist

PARTY_GROUPS = {"strong partisans": (1, 7), "weak partisans": (2, 6), "leaners": (3, 5), "independents": (4,)}


def bivariate_cdf(a, b, rho):
    """P(X <= a, Y <= b) for standard bivariate normal variables with correlation rho.

    Uses Phi(a)Phi(b) + integral over r from 0 to rho of the bivariate density at (a, b), with r = sin(t) so the
    integrand stays bounded as rho approaches +-1, by Simpson's rule."""
    normal, top, steps = NormalDist(), math.asin(rho), 400
    def f(t):
        s, c = math.sin(t), math.cos(t)
        return math.exp(-(a * a - 2 * a * b * s + b * b) / (2 * c * c)) if c > 1e-12 else 0.0
    h = top / steps
    total = f(0) + f(top) + sum((4 if i % 2 else 2) * f(i * h) for i in range(1, steps))
    return normal.cdf(a) * normal.cdf(b) + total * h / 3 / (2 * math.pi)


def tetrachoric(table, correct=0.5):
    """Tetrachoric correlation of a 2x2 table [[n00, n01], [n10, n11]] (rows: first variable, columns: second).

    Two-step maximum likelihood, as psych::tetrachoric: thresholds from the margins, then the rho whose bivariate
    normal reproduces the (0, 0) cell, found by bisection. Empty cells get `correct` added first. None when a
    margin is empty (one variable never varies)."""
    cells = [[cell or correct for cell in row] for row in table] if any(0 in row for row in table) else table
    n = sum(map(sum, cells))
    p_row, p_col = (cells[0][0] + cells[0][1]) / n, (cells[0][0] + cells[1][0]) / n
    if sum(table[0]) == 0 or sum(table[1]) == 0 or table[0][0] + table[1][0] == 0 or table[0][1] + table[1][1] == 0:
        return None
    a, b, target = NormalDist().inv_cdf(p_row), NormalDist().inv_cdf(p_col), cells[0][0] / n
    low, high = -0.999999, 0.999999
    for _ in range(60):
        middle = (low + high) / 2
        low, high = (middle, high) if bivariate_cdf(a, b, middle) < target else (low, middle)
    return (low + high) / 2


def kappa(pairs):
    """Cohen's kappa for two binary ratings; None when chance agreement is 1."""
    n = len(pairs)
    observed = sum(x == y for x, y in pairs) / n
    px, py = sum(x for x, _ in pairs) / n, sum(y for _, y in pairs) / n
    chance = px * py + (1 - px) * (1 - py)
    return None if chance == 1 else (observed - chance) / (1 - chance)


def icc(pairs):
    """Intraclass correlations (Shrout & Fleiss) for n targets rated by two raters. Returns the smallest of the
    average-measure ICC1k, ICC2k and ICC3k, as the authors reported (min of psych::ICC rows 4-6); None if undefined."""
    n, k = len(pairs), 2
    if n < 2:
        return None
    grand = sum(x + y for x, y in pairs) / (n * k)
    rows = [(x + y) / 2 for x, y in pairs]
    cols = [sum(p[j] for p in pairs) / n for j in range(k)]
    ss_rows = k * sum((m - grand) ** 2 for m in rows)
    ss_cols = n * sum((m - grand) ** 2 for m in cols)
    ss_total = sum((v - grand) ** 2 for p in pairs for v in p)
    ss_error = ss_total - ss_rows - ss_cols
    msr, msc = ss_rows / (n - 1), ss_cols / (k - 1)
    mse, msw = ss_error / ((n - 1) * (k - 1)), (ss_cols + ss_error) / (n * (k - 1))
    if msr == 0:
        return None
    icc1k, icc3k = (msr - msw) / msr, (msr - mse) / msr
    icc2k = (msr - mse) / (msr + (msc - mse) / n)
    return min(icc1k, icc2k, icc3k)


def r6(value):
    return None if value is None else round(value, 6)


def agreement(pairs):
    """pairs: (reported Republican 0/1, simulated Republican 0/1)."""
    table = [[sum(1 for x, y in pairs if (x, y) == (i, j)) for j in (0, 1)] for i in (0, 1)]
    return {"n": len(pairs), "proportion_agreement": r6(sum(x == y for x, y in pairs) / len(pairs)),
            "tetrachoric": r6(tetrachoric(table)), "cohen_kappa": r6(kappa(pairs)), "icc": r6(icc(pairs)),
            "republican_share_reported": r6(sum(x for x, _ in pairs) / len(pairs)),
            "republican_share_simulated": r6(sum(y for _, y in pairs) / len(pairs)),
            "table_reported_by_simulated": table}


def vote_agreement(request):
    config = request["config"]
    condition = (request.get("experiment") or {}).get("condition_id")
    elections = config["elections"]
    election = next((e for e in elections if e["condition"] == condition), elections[0] if len(elections) == 1 else None)
    if election is None:
        return {"status": "missing", "value": None, "details": {"reason": f"No election is set for condition '{condition}'."}}
    answers = {}
    for record in request["authorized_events"]:
        if (record["event_type"] == "action_applied" and record["payload"]["action_type"] == "questionnaire.answers"
                and (not config["step"] or record["step_id"] == config["step"])):
            answers[record["actor_id"]] = record["payload"]["value"].get(config["item"])
    rep, dem = election["republican"], election["democrat"]
    pairs, by_participant, other = [], {}, 0
    for row in election["respondents"]:
        answer = answers.get(row["participant"])
        if answer not in (rep, dem) or row["vote"] not in (rep, dem):
            other += row["participant"] in answers
            continue
        pair = (int(row["vote"] == rep), int(answer == rep))
        pairs.append(pair + (row.get("party", 0),))
        by_participant[row["participant"]] = {"reported": row["vote"], "simulated": answer, "party": row.get("party", 0)}
    if not pairs:
        return {"status": "missing", "value": None, "details": {"reason": "No participant with a known vote chose a candidate."}}
    overall = agreement([(x, y) for x, y, _ in pairs])
    by_party = {name: agreement([(x, y) for x, y, party in pairs if party in codes])
                for name, codes in PARTY_GROUPS.items() if any(party in codes for *_, party in pairs)}
    return {"status": "ok", "value": overall["proportion_agreement"], "unit": "share of participants whose choice matches their reported vote",
            "details": {**overall, "tetrachoric_method": "two-step maximum likelihood (thresholds from the margins, as psych::tetrachoric; 0.5 added to empty cells)",
                        "icc_method": "smallest of ICC1k, ICC2k, ICC3k (Shrout & Fleiss), as the paper's replication code",
                        "condition": condition, "other_answers": other, "by_party_id": by_party,
                        "by_participant": by_participant}}


def self_test():
    # Equal margins: Phi2(0, 0; rho) = 1/4 + asin(rho) / (2 pi), so rho = sin(2 pi (p00 - 1/4)).
    rho = tetrachoric([[40, 10], [10, 40]])
    return {"ok": abs(rho - math.sin(2 * math.pi * 0.15)) < 1e-6 and abs(kappa([(0, 0), (1, 1), (1, 0), (0, 1)])) < 1e-12}
