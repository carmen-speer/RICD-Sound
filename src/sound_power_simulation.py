#!/usr/bin/env python3
"""RICD-Sound blind power simulation, revision 2 (biomass outcome), 2026-12-18.

Only input data: data/simulation/sim_inputs.csv. All outcomes and flags are
synthetic. Run with no arguments for the complete serial simulation, or use
benchmark/shard/merge as in the accompanying workflow. Temporary shard files
contain pooled results only and are outside the registered output directory.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
import platform
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

# What-if runs (December 18, 2026) may point SOUND_SIM_INPUT at a derived copy of sim_inputs.csv
# whose only change is a later ascertain_to; the default and the registered run are unchanged.
INPUT = Path(os.environ.get("SOUND_SIM_INPUT", "data/simulation/sim_inputs.csv"))
OUTPUT = Path("data/simulation")
POPS = ("pop42", "pop81", "pop152", "pop169")
# Collapse-probability settings, ruled December 18, 2026 after the blind literature check
# (cumulative probability of operational biological collapse over the reference duration T).
# Order: low, central, high, pessimistic. Adequacy gates are judged at the central value.
P0 = 0.18
PS = (0.10, P0, 0.30, 0.07)
RHOS = (0.0, 0.1, 0.3)
LAMBDAS = (0.2, 0.5, 0.8)
PAIRS = ((0.30, 0.20), (0.40, 0.30), (0.50, 0.40),
         (0.40, 0.20), (0.50, 0.30), (0.60, 0.40),
         (0.50, 0.20), (0.60, 0.30), (0.70, 0.40))
RHO0, LAMBDA0 = 0.1, 0.5
S0, F0 = 0.50, 0.30
HORIZON = 5
CONFIRMATION_YEARS = 1
EXCLUDE_INCOMPLETE_HORIZONS = True
REPLICATES = 2000
ESCALATED_REPLICATES = 10000
BOOTSTRAPS = 2000
REGISTERED_BOOTSTRAPS = 10000
BASE_SEED = 20261218
MIN_EVENTS = 10
GATE = 0.80
R7_CORRELATION = 0.5
R7_SENSITIVITY_CORRELATIONS = (0.25, 0.5, 0.75)
R7_BASELINE_PAIRS = ((S0, F0), (0.40, 0.30), (0.30, 0.30))
Z95 = 1.959963984540054
NODES, WEIGHTS = np.polynomial.hermite.hermgauss(64)
WEIGHTS = WEIGHTS / np.sqrt(np.pi)
GROUPS = ("event", "power-low", "power-central", "power-high",
          "sensitivity", "r7")
REQUIRED = ("stockid", "institution", *POPS, "first_pred_year",
            "last_pred_year", "ascertain_from", "ascertain_to",
            "n_eligible_years", "eligible_years", "gaps_in_eligibility", "biomass_series")


def check_collapse_scenarios():
    if P0 is None or any(p is None for p in PS):
        raise ValueError("The collapse scenarios have not been ruled.")
    if (len(PS) != 4 or PS[1] != P0 or len(set(PS)) != 4
            or any(not isinstance(p, (int, float)) or not 0 < p < 1 for p in PS)):
        raise ValueError("Expected four distinct collapse probabilities in (0, 1), "
                         "with the named central value in the second position")


def stamp():
    return datetime.now(timezone.utc).isoformat()


def read_inputs():
    raw = INPUT.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    import io
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline=""))
    missing = set(REQUIRED) - set(reader.fieldnames or [])
    if missing or len(reader.fieldnames or []) != len(set(reader.fieldnames or [])):
        raise ValueError(f"Missing/duplicate input columns: {sorted(missing)}")
    # A strict schema protects the metadata-only boundary.
    if set(reader.fieldnames) != set(REQUIRED):
        raise ValueError("Unexpected input columns; refusing nonregistered fields")
    rows, ids = [], set()
    for lineno, row in enumerate(reader, 2):
        try:
            if None in row or any(row[k] is None for k in REQUIRED):
                raise ValueError("wrong column count")
            sid, institution = row["stockid"].strip(), row["institution"].strip()
            if not sid or not institution or sid in ids:
                raise ValueError("empty stockid/institution or duplicate stockid")
            def integer(key):
                value = row[key].strip()
                if not value.isdecimal():
                    raise ValueError(f"{key} is not an unsigned integer")
                return int(value)
            membership = tuple(integer(k) for k in POPS)
            if any(x not in (0, 1) for x in membership) or membership[-1] != 1:
                raise ValueError("invalid population membership")
            if tuple(sorted(membership)) != membership:
                raise ValueError("population memberships not nested")
            first, last, af, at = (integer(k) for k in (
                "first_pred_year", "last_pred_year", "ascertain_from", "ascertain_to"))
            if not (1 <= first <= last <= 9999 and 1 <= af <= at <= 9999):
                raise ValueError("invalid year endpoints")
            if af != first:
                raise ValueError("ascertain_from must equal first_pred_year")
            biomass_series = row["biomass_series"].strip()
            if biomass_series not in ("ssb", "tb"):
                raise ValueError("biomass_series must be ssb or tb")
            tokens = row["eligible_years"].split(";")
            if any(not token.strip().isdecimal() for token in tokens):
                raise ValueError("eligible_years must be semicolon-separated integers")
            years = sorted(map(int, tokens))
            if (not years or len(set(years)) != len(years)
                    or len(years) != integer("n_eligible_years")
                    or years[0] != first or years[-1] != last):
                raise ValueError("eligible-year count, endpoints, or uniqueness mismatch")
            gap = integer("gaps_in_eligibility")
            if gap not in (0, 1) or gap != int(len(years) != last - first + 1):
                raise ValueError("gaps_in_eligibility inconsistent with listed years")
            ids.add(sid)
            rows.append((sid, institution, membership, first, last, af, at, years, biomass_series))
        except (ValueError, TypeError) as exc:
            raise ValueError(f"Malformed input at CSV line {lineno}: {exc}") from exc
    if not rows:
        raise ValueError("Input has no prediction-eligible stocks")
    rows.sort(key=lambda row: row[0])
    duration = float(np.median([r[4] - r[3] + 1 for r in rows]))
    # Dated-availability runs (December 19, 2026) hold the registered reference duration fixed, so that
    # shorter dated windows do not change the yearly collapse rate implied by each cumulative scenario.
    if os.environ.get("SOUND_SIM_DURATION"):
        duration = float(os.environ["SOUND_SIM_DURATION"])
    populations = {p: Population([r for r in rows if r[2][i]], p)
                   for i, p in enumerate(POPS)}
    return populations, duration, digest


class Population:
    def __init__(self, rows, label):
        if not rows:
            raise ValueError(f"{label}: empty population")
        self.label = label
        self.n = len(rows)
        self.first = np.array([r[3] for r in rows], dtype=np.int64)
        self.last = np.array([r[4] for r in rows], dtype=np.int64)
        self.af = np.array([r[5] for r in rows], dtype=np.int64)
        self.at = np.array([r[6] for r in rows], dtype=np.int64)
        self.follow = np.maximum(self.at - self.first + 1, 0)
        self.institutions, self.inst = np.unique([r[1] for r in rows], return_inverse=True)
        self.k = len(self.institutions)
        self.groups = [np.flatnonzero(self.inst == k) for k in range(self.k)]
        self.gap_count = sum(len(r[7]) != r[4] - r[3] + 1 for r in rows)
        self.biomass_series_counts = {series: sum(r[8] == series for r in rows)
                                      for series in ("ssb", "tb")}
        # Prefix sum over calendar offsets: list membership, never fill gaps.
        span = int(np.max(self.last - self.first + 1))
        mask = np.zeros((self.n, span), dtype=np.int64)
        eligible_mask = np.zeros_like(mask)
        for i, row in enumerate(rows):
            years = np.asarray(row[7], dtype=np.int64)
            keep = years >= self.af[i]
            eligible_mask[i, years[keep] - self.first[i]] = 1
            if EXCLUDE_INCOMPLETE_HORIZONS:
                keep &= years + HORIZON + CONFIRMATION_YEARS <= self.at[i]
            mask[i, years[keep] - self.first[i]] = 1
        self.prefix = np.pad(np.cumsum(mask, axis=1), ((0, 0), (1, 0)))
        self.eligible_prefix = np.pad(np.cumsum(eligible_mask, axis=1), ((0, 0), (1, 0)))
        self.span = span
        self.possible_years = int(mask.sum())

    def metadata(self):
        return {"population": self.label, "n_stocks": self.n,
                "n_institutions": self.k, "n_stocks_with_eligibility_gaps": self.gap_count,
                "population_role": ("primary candidate biomass-outcome cohort" if self.label == "pop169"
                                    else "comparison: closure-coverage population of the first simulation"),
                "biomass_series_counts": self.biomass_series_counts,
                "potential_scored_stock_years_before_simulated_collapse": self.possible_years}


def logistic(x):
    return np.exp(-np.logaddexp(0.0, -np.asarray(x)))


def sd_for_icc(rho):
    return math.sqrt(rho * (math.pi**2 / 3.0) / (1.0 - rho))


def intercept(target, sd):
    """64-node Gauss-Hermite quadrature, bisection to floating precision."""
    shifted = math.sqrt(2.0) * sd * NODES
    lo, hi = -60.0, 60.0
    for _ in range(90):
        mid = (lo + hi) / 2.0
        if float(WEIGHTS @ logistic(mid + shifted)) < target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0


def conditional_intercepts(s, f, sd):
    c = intercept(f, sd)
    return c, intercept(s, sd) - c


def wilson(k, n):
    p = k / n
    den = 1.0 + Z95**2 / n
    middle = (p + Z95**2 / (2.0 * n)) / den
    half = Z95 * math.sqrt(p * (1 - p) / n + Z95**2 / (4 * n**2)) / den
    return [max(0.0, middle - half), min(1.0, middle + half)]


def aggregate_check(values, target=None):
    vals = np.asarray(values, dtype=float)
    mean = float(vals.mean())
    mcse = float(vals.std(ddof=1) / math.sqrt(len(vals))) if len(vals) > 1 else None
    result = {"estimate": mean, "mcse": mcse}
    if target is not None:
        result["target"] = float(target)
        result["within_95pct_mc_error"] = (
            abs(mean - target) <= Z95 * mcse + 1e-12 if mcse is not None else None)
    return result


def ratio_check(num, den, target):
    """Pooled ratio and MCSE from independent replicate count vectors."""
    num = np.asarray(num, dtype=float)
    den = np.asarray(den, dtype=float)
    if den.sum() == 0:
        return {"estimate": None, "mcse": None, "target": target,
                "within_95pct_mc_error": None}
    ratio = float(num.sum() / den.sum())
    resid = num - ratio * den
    mcse = float(resid.std(ddof=1) / (math.sqrt(len(num)) * den.mean()))
    return {"estimate": ratio, "mcse": mcse, "target": target,
            "within_95pct_mc_error": abs(ratio - target) <= Z95 * mcse + 1e-12}


def simulated_truth(pop, p, rho, duration, n, rng):
    h0 = -math.expm1(math.log1p(-p) / duration)
    sigma = sd_for_icc(rho)
    a = intercept(h0, sigma)
    hz_inst = logistic(a + rng.normal(0, sigma, size=(n, pop.k)))
    hz = hz_inst[:, pop.inst]
    # Exponential waiting time discretised to the first event year. This is
    # exactly geometric waiting with hazard h in discrete annual intervals.
    # The underlying wait also permits the common-T check for fractional T.
    wait = rng.exponential(size=hz.shape) / -np.log1p(-hz)
    fixed_t_onset = wait < duration
    follow = pop.follow[None, :]
    occurred = wait < follow
    # An onset in first_pred_year has offset=0 and no scored warnings.
    # For censored stocks, use follow as the exclusive year cutoff.
    offset = np.floor(np.minimum(wait, follow)).astype(np.int64)
    confirmed = occurred & (offset + CONFIRMATION_YEARS < follow)
    unconfirmed = occurred & ~confirmed
    stop = np.minimum(offset, pop.span)
    pos_start = np.clip(offset - HORIZON, 0, pop.span)
    stock_index = np.arange(pop.n)[None, :]
    scored = pop.prefix[stock_index, stop]
    # If no simulated onset occurs within observation, every remaining eligible
    # year without a complete horizon is lost to that observation constraint,
    # including listed prediction years after ascertain_to.
    eligible_stop = np.where(occurred, stop, pop.span)
    incomplete_horizons = pop.eligible_prefix[stock_index, eligible_stop] - scored
    positives = np.where(confirmed, scored - pop.prefix[stock_index, pos_start], 0)
    negatives = scored - positives
    if np.any(positives < 0) or np.any(negatives < 0):
        raise AssertionError("Invalid scored-year counts")
    events = (positives > 0).sum(axis=1)
    # Pairwise Pearson correlations across replicates, within institutions.
    # Ever confirmed collapsed refers to the simulated first-prediction
    # through ascertain_to calendar window.
    cors = []
    undefined_pairs = 0
    for group in pop.groups:
        if len(group) < 2:
            continue
        arr = confirmed[:, group].astype(float)
        ix, iy = np.triu_indices(len(group), k=1)
        var = arr.std(axis=0)
        valid = (var[ix] > 0) & (var[iy] > 0)
        undefined_pairs += int((~valid).sum())
        if valid.any():
            centered = arr - arr.mean(axis=0)
            cov = centered.T @ centered / n
            cors.extend((cov[ix[valid], iy[valid]] / (var[ix[valid]] * var[iy[valid]])).tolist())
    # By exposure year, all stocks at risk until onset/censoring. The onset
    # hazard includes unconfirmed final-year onsets, not just confirmed events.
    risk_length = np.where(occurred, offset + 1, follow)
    max_follow = int(pop.follow.max())
    risk_hist = np.bincount(risk_length.ravel(), minlength=max_follow + 1)
    risk_counts = np.cumsum(risk_hist[::-1])[::-1][1:]
    onset_counts = np.bincount((offset[occurred] + 1), minlength=max_follow + 1)[1:]
    annual = [{"exposure_year": i + 1, "at_risk": int(risk),
               "onsets": int(ev), "realised_hazard": float(ev / risk) if risk else None}
              for i, (risk, ev) in enumerate(zip(risk_counts, onset_counts))]
    mean_inst_hazard = hz_inst.mean(axis=1)
    cumulative = aggregate_check(fixed_t_onset.mean(axis=1), p if rho == 0 else None)
    diagnostics = {
        "h0": h0, "a": a, "sigma": sigma,
        "quadrature_marginal_hazard": float(WEIGHTS @ logistic(a + math.sqrt(2)*sigma*NODES)),
        "calibrated_marginal_annual_hazard_check": aggregate_check(mean_inst_hazard, h0),
        "realised_hazard_by_exposure_year": annual,
        "cumulative_collapse_onset_probability_over_T": cumulative,
        "implied_outcome_correlation": float(np.mean(cors)) if cors else None,
        "outcome_correlation_defined_pairs": len(cors),
        "outcome_correlation_undefined_pairs": undefined_pairs,
        "P_E_ge_10": float(np.mean(events >= MIN_EVENTS)),
        "E_mean": float(events.mean()),
        "E_p10": float(np.percentile(events, 10)),
        "E_p50": float(np.percentile(events, 50)),
        "E_p90": float(np.percentile(events, 90)),
        "mean_scored_stock_years": float(scored.sum(axis=1).mean()),
        "mean_positive_stock_years": float(positives.sum(axis=1).mean()),
        "mean_confirmed_collapses": float(confirmed.sum(axis=1).mean()),
        "mean_unconfirmed_final_year_onsets": float(unconfirmed.sum(axis=1).mean()),
        "mean_stock_years_lost_to_incomplete_horizons": float(incomplete_horizons.sum(axis=1).mean()),
    }
    return positives, negatives, events, diagnostics


def flag_counts(positives, negatives, v, s, f, sd, rng):
    c, d = conditional_intercepts(s, f, sd)
    tp = rng.binomial(positives, logistic(c + d + v))
    fp = rng.binomial(negatives, logistic(c + v))
    return tp, fp, c, d


def bootstrap_counts(counts, rng, resamples=BOOTSTRAPS):
    """Exact whole-cluster multinomial bootstrap, combining identical vectors.

    A draw of N clusters maps to multinomial category counts with weights
    equal to the multiplicity of each distinct count vector divided by N.
    Combining identical vectors changes neither distribution nor resample size.
    """
    unique, multiplicities = np.unique(counts, axis=0, return_counts=True)
    weights = multiplicities / counts.shape[0]
    return rng.multinomial(counts.shape[0], weights, size=resamples) @ unique


def score_from_counts(totals, paired=False):
    p, q, tp, fp = (totals[..., k] for k in range(4))
    valid = (p > 0) & (q > 0)
    numerator = tp * q - fp * p
    if paired:
        bp, bf = totals[..., 4], totals[..., 5]
        numerator = (tp - bp) * q - (fp - bf) * p
    score = np.divide(numerator, p * q, out=np.zeros_like(p, dtype=float), where=valid)
    return score, valid


def lower_bootstrap(counts, rng, paired=False):
    totals = counts.sum(axis=0)
    if totals[0] == 0 or totals[1] == 0:
        # Every possible resample is also undefined: exactly 2,000 zeros.
        return 0.0, BOOTSTRAPS
    samples = bootstrap_counts(counts, rng, BOOTSTRAPS)
    score, valid = score_from_counts(samples, paired)
    interval = np.percentile(score, [2.5, 97.5])
    # Both endpoints are computed; only the lower one is used by R1/R7.
    return float(interval[0]), int((~valid).sum())


def power_stats(pop, positives, negatives, events, s, f, lam, rng, central):
    n = len(events)
    sd = sd_for_icc(lam)
    v = rng.normal(0, sd, size=positives.shape)
    tp, fp, c, d = flag_counts(positives, negatives, v, s, f, sd, rng)
    data = np.stack((positives, negatives, tp, fp), axis=-1)
    totals = data.sum(axis=1)
    js, valid = score_from_counts(totals)
    s_hat = np.divide(totals[:, 2], totals[:, 0], out=np.zeros(n), where=totals[:, 0] > 0)
    f_hat = np.divide(totals[:, 3], totals[:, 1], out=np.zeros(n), where=totals[:, 1] > 0)
    clear = np.zeros(n, dtype=bool)
    institution_clear = np.zeros(n, dtype=bool)
    boot_undefined = inst_undefined = 0
    for i in range(n):
        lower, bad = lower_bootstrap(data[i], rng)
        boot_undefined += bad
        clear[i] = bool(valid[i] and lower > 0)
        if central:
            grouped = np.stack([data[i, g].sum(axis=0) for g in pop.groups])
            ilower, ibad = lower_bootstrap(grouped, rng)
            inst_undefined += ibad
            institution_clear[i] = bool(valid[i] and ilower > 0)
    enough = events >= MIN_EVENTS
    pass_r1_r3 = enough & clear & (s_hat >= S0) & (f_hat <= F0)
    good_js = js[valid]
    result = {
        "tau": sd, "c": c, "d": d,
        "P_R1_clear": float(clear.mean()),
        "P_E_ge_10_and_R1_clear": float(np.mean(enough & clear)),
        "P_Pass_R1_R3": float(pass_r1_r3.mean()),
        "J_mean_defined": float(good_js.mean()) if len(good_js) else None,
        "J_p10_defined": float(np.percentile(good_js, 10)) if len(good_js) else None,
        "J_p90_defined": float(np.percentile(good_js, 90)) if len(good_js) else None,
        "undefined_J_replicates": int((~valid).sum()),
        "undefined_J_bootstrap_resamples": boot_undefined,
        "undefined_J_bootstrap_share": boot_undefined / (n * BOOTSTRAPS),
        "realised_S_check": ratio_check(totals[:, 2], totals[:, 0], s),
        "realised_F_check": ratio_check(totals[:, 3], totals[:, 1], f),
        "gate1_wilson95": wilson(int(enough.sum()), n),
        "gate2_wilson95": wilson(int(clear.sum()), n),
    }
    if central:
        result.update({
            "institution_bootstrap_R1_disagreement": float(np.mean(institution_clear != clear)),
            "institution_bootstrap_P_R1_clear": float(institution_clear.mean()),
            "institution_bootstrap_undefined_share": inst_undefined / (n * BOOTSTRAPS),
            "institution_bootstrap_note": "Robustness only; few institutions make this interval unstable.",
        })
    return result


def r7_stats(positives, negatives, events, bs, bf, rng, correlation):
    n = len(events)
    sd = sd_for_icc(LAMBDA0)
    v = rng.normal(0, sd, size=positives.shape)
    w = correlation * v + math.sqrt(1 - correlation**2)*rng.normal(0, sd, size=v.shape)
    tp, fp, c, d = flag_counts(positives, negatives, v, S0, F0, sd, rng)
    bp, bfp, bc, bd = flag_counts(positives, negatives, w, bs, bf, sd, rng)
    data = np.stack((positives, negatives, tp, fp, bp, bfp), axis=-1)
    totals = data.sum(axis=1)
    diff, valid = score_from_counts(totals, paired=True)
    fires = valid & (diff <= 0)
    superiority = np.zeros(n, dtype=bool)
    bad_boot = 0
    for i in range(n):
        lower, bad = lower_bootstrap(data[i], rng, paired=True)
        bad_boot += bad
        superiority[i] = bool(valid[i] and lower > 0)
    return {
        "tau": sd, "c": c, "d": d, "baseline_c": bc, "baseline_d": bd,
        "P_R7_fires": float(fires.mean()),
        "P_paired_interval_above_zero": float(superiority.mean()),
        "P_wrong_superiority_claim": float(superiority.mean()) if bs == S0 and bf == F0 else None,
        "undefined_J_replicates": int((~valid).sum()),
        "undefined_J_bootstrap_resamples": bad_boot,
        "undefined_J_bootstrap_share": bad_boot / (n * BOOTSTRAPS),
        "realised_S_check": ratio_check(totals[:, 2], totals[:, 0], S0),
        "realised_F_check": ratio_check(totals[:, 3], totals[:, 1], F0),
        "baseline_realised_S_check": ratio_check(totals[:, 4], totals[:, 0], bs),
        "baseline_realised_F_check": ratio_check(totals[:, 5], totals[:, 1], bf),
        "persistent_stock_effect_correlation": correlation,
        "r7_power_interpretation": "Illustrative under the stated model; not established or empirically calibrated power.",
    }


def central_settings(p, rho, s, f, lam):
    return (p, rho, s, f, lam) == (P0, RHO0, S0, F0, LAMBDA0)


def scenario_table():
    """Fixed scenario order. Central power row is also the sensitivity row."""
    check_collapse_scenarios()
    result = []
    def add(pop, group, kind, p, rho, s=None, f=None, lam=None, bs=None, bf=None,
            grids=None, correlation=None):
        result.append({"scenario_index": len(result), "population": pop, "group": group,
                       "kind": kind, "p": p, "rho": rho, "S": s, "F": f,
                       "lambda": lam, "baseline_S": bs, "baseline_F": bf,
                       "r7_correlation": correlation, "grids": grids or [kind]})
    for pop in POPS:
        for p in PS:
            for rho in RHOS:
                add(pop, "event", "event", p, rho)
        for lam, group in zip(LAMBDAS, ("power-low", "power-central", "power-high")):
            for s, f in PAIRS:
                grids = ["power", "sensitivity"] if central_settings(P0, RHO0, s, f, lam) else ["power"]
                add(pop, group, "power", P0, RHO0, s, f, lam, grids=grids)
        for p in PS:
            for rho in RHOS:
                if (p, rho) != (P0, RHO0):
                    add(pop, "sensitivity", "power", p, rho, S0, F0, LAMBDA0, grids=["sensitivity"])
        for bs, bf in R7_BASELINE_PAIRS[:2]:
            grids = ["r7", "r7_sensitivity"] if pop == "pop169" else ["r7"]
            add(pop, "r7", "r7", P0, RHO0, S0, F0, LAMBDA0, bs, bf,
                grids=grids, correlation=R7_CORRELATION)
        if pop == "pop169":
            # The two overlapping central-correlation R7 scenarios are reused.
            for correlation in R7_SENSITIVITY_CORRELATIONS:
                for bs, bf in R7_BASELINE_PAIRS:
                    if correlation == R7_CORRELATION and (bs, bf) in R7_BASELINE_PAIRS[:2]:
                        continue
                    add(pop, "r7", "r7", P0, RHO0, S0, F0, LAMBDA0, bs, bf,
                        grids=["r7_sensitivity"], correlation=correlation)
    return result


def seed_for(index, escalation):
    # Spawn keys encode scenario order and initial/escalated draw stream.
    ss = np.random.SeedSequence(BASE_SEED, spawn_key=(index, int(escalation)))
    return ss, {"entropy": BASE_SEED, "spawn_key": [index, int(escalation)]}


def run_one(spec, pop, duration, n, escalation=False):
    started = time.perf_counter()
    ss, seed_record = seed_for(spec["scenario_index"], escalation)
    rng = np.random.default_rng(ss)
    p, rho, s, f, lam = (spec[k] for k in ("p", "rho", "S", "F", "lambda"))
    positives, negatives, events, truth = simulated_truth(pop, p, rho, duration, n, rng)
    row = {**spec, **pop.metadata(), "replicates": n, "seed": seed_record, **truth}
    if spec["kind"] == "power":
        central = central_settings(p, rho, s, f, lam)
        row.update(power_stats(pop, positives, negatives, events, s, f, lam, rng, central))
        row["true_J"] = round(s - f, 12)
    elif spec["kind"] == "r7":
        row.update(r7_stats(positives, negatives, events, spec["baseline_S"], spec["baseline_F"],
                            rng, spec["r7_correlation"]))
        row["true_J"] = round(s - f, 12)
        row["true_baseline_J"] = round(spec["baseline_S"] - spec["baseline_F"], 12)
        row["true_J_advantage"] = round(row["true_J"] - row["true_baseline_J"], 12)
    row["runtime_seconds"] = time.perf_counter() - started
    return row


def run_scenario(spec, pop, duration):
    row = run_one(spec, pop, duration, REPLICATES)
    if spec["kind"] == "power" and central_settings(
            spec["p"], spec["rho"], spec["S"], spec["F"], spec["lambda"]):
        trigger = [key for key in ("gate1_wilson95", "gate2_wilson95")
                   if row[key][0] <= GATE <= row[key][1]]
        if trigger:
            initial = row
            row = run_one(spec, pop, duration, ESCALATED_REPLICATES, True)
            row["escalation"] = {"trigger": trigger, "initial_result": initial}
        row["gate1_pass"] = row["P_E_ge_10"] >= GATE
        row["gate2_pass"] = row["P_R1_clear"] >= GATE
    print(f"{spec['population']} scenario {spec['scenario_index']} ({spec['kind']}): "
          f"{row['replicates']} replicates; {row['runtime_seconds']:.2f}s", flush=True)
    return row


def benchmark(populations):
    # Synthetic count vectors only, for each actual population size. Use
    # comparatively heterogeneous counts to exercise aggregation/bootstraps.
    rng = np.random.default_rng(np.random.SeedSequence(BASE_SEED, spawn_key=(9999,)))
    result = {}
    for label, pop in populations.items():
        t0 = time.perf_counter()
        iterations = 24
        for _ in range(iterations):
            pos = rng.integers(0, 6, size=pop.n)
            neg = rng.integers(0, max(2, pop.span + 1), size=pop.n)
            tp = rng.binomial(pos, S0)
            fp = rng.binomial(neg, F0)
            bp = rng.binomial(pos, S0)
            bfp = rng.binomial(neg, F0)
            matrix = np.stack((pos, neg, tp, fp, bp, bfp), axis=1)
            lower_bootstrap(matrix[:, :4], rng)
            lower_bootstrap(matrix, rng, paired=True)
        seconds = time.perf_counter() - t0
        result[label] = {"synthetic_stocks": pop.n, "iterations": iterations,
                         "bootstrap_resamples_per_call": BOOTSTRAPS,
                         "seconds_for_stock_and_paired_bootstraps": seconds,
                         "mean_seconds_per_bootstrap_call": seconds / (2 * iterations)}
    return result


def estimate_runtime(table, bench):
    # Forecast from synthetic bootstrap timing. The institution bootstrap for
    # each central scenario is included; event/truth overhead and potential
    # central escalation are not included in the base estimate.
    seconds = 0.0
    for s in table:
        if s["kind"] == "event":
            continue
        multiplier = 2 if s["kind"] == "power" and central_settings(
            s["p"], s["rho"], s["S"], s["F"], s["lambda"]) else 1
        seconds += REPLICATES * multiplier * bench[s["population"]]["mean_seconds_per_bootstrap_call"]
    return seconds


def json_write(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(obj, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def output_tables(rows, populations, duration, digest, bench, timing):
    expected = scenario_table()
    rows = sorted(rows, key=lambda x: x["scenario_index"])
    if [r["scenario_index"] for r in rows] != list(range(len(expected))):
        raise ValueError("Missing or duplicate scenario rows")
    for row, spec in zip(rows, expected):
        if any(row[k] != v for k, v in spec.items()):
            raise ValueError("Scenario settings mismatch during aggregation")
        if row["n_stocks"] != populations[spec["population"]].n:
            raise ValueError("Population mismatch during aggregation")
    gates = []
    for label in POPS:
        matches = [row for row in rows if row["population"] == label
                   and row["kind"] == "power" and central_settings(
                       row["p"], row["rho"], row["S"], row["F"], row["lambda"])]
        if len(matches) != 1:
            raise ValueError("Missing or duplicated canonical gating scenario")
        r = matches[0]
        record = {k: r[k] for k in ("population", "n_stocks", "replicates", "P_E_ge_10",
            "P_R1_clear", "P_E_ge_10_and_R1_clear", "gate1_pass", "gate2_pass",
            "gate1_wilson95", "gate2_wilson95")}
        if label == "pop81":
            record["adequate_81"] = r["gate1_pass"] and r["gate2_pass"]
        if label == "pop169":
            record["adequate_primary"] = r["gate1_pass"] and r["gate2_pass"]
        record["population_role"] = r["population_role"]
        for key in ("mean_scored_stock_years", "mean_positive_stock_years",
                    "mean_confirmed_collapses", "mean_unconfirmed_final_year_onsets",
                    "mean_stock_years_lost_to_incomplete_horizons"):
            record[key] = r[key]
        gates.append(record)
    checks = {
        "rho0_T_check_pop169": [
            {"scenario_index": r["scenario_index"], "p": r["p"],
             **r["cumulative_collapse_onset_probability_over_T"]}
            for r in rows if r["kind"] == "event" and r["population"] == "pop169" and r["rho"] == 0],
        "note": "Monte Carlo checks are reported (95% normal MC interval, not verdict gates). "
                "Pooled ratios use replicate-level MCSE. Risk-set hazards are descriptive only.",
    }
    report = {
        "run_metadata": {"created_utc": stamp(), "python": platform.python_version(),
                         "numpy": np.__version__, "input_path": str(INPUT),
                         "input_sha256": digest, **timing},
        "settings": {
            "T": duration, "p": list(PS), "rho": list(RHOS), "lambda": list(LAMBDAS),
            "p_scenario_names": ["low", "central", "high", "pessimistic"],
            "primary_population": "pop169",
            "central": {"p": P0, "rho": RHO0, "lambda": LAMBDA0, "S": S0, "F": F0},
            "S_F_pairs": PAIRS, "horizon": HORIZON, "confirmation_years": CONFIRMATION_YEARS,
            "exclude_incomplete_horizons": EXCLUDE_INCOMPLETE_HORIZONS,
            "replicates": REPLICATES, "escalated_replicates": ESCALATED_REPLICATES,
            "bootstrap_resamples": BOOTSTRAPS,
            "registered_bootstrap_resamples": REGISTERED_BOOTSTRAPS,
            "interval": "95% percentile; 2,000 simulation resamples approximate the registered 10,000",
            "base_seed": BASE_SEED, "seed_scheme": "SeedSequence(BASE_SEED, spawn_key=(scenario_index, escalation_flag))",
            "scenario_order": "population order pop42,pop81,pop152,pop169; within each: event p/rho, power lambda/S-F, "
                              "noncentral sensitivity p/rho, R7 equal then advantage; "
                              "primary population adds remaining R7 correlation/baseline-pair sensitivity scenarios",
            "event_minimum": MIN_EVENTS, "gate_probability": GATE, "quadrature_nodes": len(NODES),
            "r7_effect_correlation": R7_CORRELATION,
            "r7_sensitivity_correlations": list(R7_SENSITIVITY_CORRELATIONS),
            "r7_sensitivity_baseline_pairs": R7_BASELINE_PAIRS,
            "r7_note": "Illustrative power to show superiority under the stated paired model, "
                       "not established or empirically calibrated power. R7 is not a power-simulation adequacy gate; "
                       "the binding R7 pass rule is unchanged.",
            "collapse_rate_note": "Literature-informed low, central and high scenarios plus a pessimistic "
                                  "scenario; not established empirical collapse rates.",
            "collapse_model": "Operational biological collapse: biomass below 20% of its own peak "
                              "for two consecutive years. Simulated onset is observed only when onset+1 "
                              "is no later than ascertain_to. Hazard accrues through calendar gaps. "
                              "Score only explicitly listed eligible years before onset with t+6 <= ascertain_to. "
                              "Positive if confirmed onset in (t,t+5]; negative if no onset in that interval. "
                              "E counts confirmed collapses within at least one scored horizon.",
            "first_event_approximation_limitations": "Stocks enter at first eligible year not in collapse "
                                                     "(no prevalent collapse at entry). Once an onset occurs "
                                                     "collapse persists for at least the two confirming years; "
                                                     "no recovery or re-entry is modelled, and each stock "
                                                     "contributes at most one event.",
            "incomplete_horizon_loss_definition": "Eligible prediction years before simulated onset "
                                                  "(all listed eligible years if no onset occurs within observation) "
                                                  "that lack the complete t+6 horizon, mean per replicate.",
            "implied_outcome_correlation_definition": "Mean within-institution Pearson correlation of ever-confirmed "
                                                     "collapse indicators during first prediction year through "
                                                     "ascertain_to; undefined constant pairs omitted and counted.",
            "T_definition": "Median inclusive endpoint span among prediction-eligible full-cohort members. "
                            "Fixed-T check uses the equivalent exponential waiting time (also for fractional T).",
            "undefined_J": "Undefined replicates remain in every probability denominator, clear neither R1 nor R7; "
                           "R7 does not fire. Undefined resamples have J=0 (or paired difference=0). "
                           "Means and quantiles of J refer to defined replicate scores only.",
            "resampling": "Whole stocks, with replacement, including all population stocks; paired R7 uses "
                          "identical stock draws. Identical count vectors combined by exact multinomial weighting.",
            "pass_scope": "Pass_R1_R3 evaluates only event minimum and R1-R3; does not evaluate all seven checks.",
        },
        "population_metadata": [populations[p].metadata() for p in POPS],
        "benchmark": bench,
        "summary": gates,
        "checks": checks,
        "scenario_table": rows,
        "escalation_records": [{"scenario_index": r["scenario_index"], **r["escalation"]}
                               for r in rows if "escalation" in r],
    }
    OUTPUT.mkdir(parents=True, exist_ok=True)
    # Flatten nested diagnostics into JSON-valued CSV cells; one row per scenario.
    fields = sorted(set().union(*(r.keys() for r in rows)) - {"escalation"})
    leading = ["scenario_index", "population", "n_stocks", "kind", "grids", "p", "rho", "S", "F",
               "lambda", "baseline_S", "baseline_F", "replicates"]
    fields = leading + [k for k in fields if k not in leading]
    tmp_csv = OUTPUT / "power_simulation.csv.tmp"
    with tmp_csv.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow({k: json.dumps(row[k], allow_nan=False) if isinstance(row.get(k), (dict, list))
                            else row.get(k) for k in fields})
    json_write(OUTPUT / "power_simulation.json", report)
    os.replace(tmp_csv, OUTPUT / "power_simulation.csv")


def make_envelope(rows, duration, digest, bench, started):
    return {"input_sha256": digest, "T": duration, "scenario_table": rows,
            "benchmark": bench, "runtime_seconds": time.perf_counter() - started}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("all", "benchmark", "shard", "merge"), default="all")
    parser.add_argument("--population", choices=POPS)
    parser.add_argument("--group", choices=GROUPS)
    parser.add_argument("--scratch", type=Path, default=Path("/tmp/sound-power-simulation"))
    args = parser.parse_args()
    check_collapse_scenarios()
    started = time.perf_counter()
    pop, duration, digest = read_inputs()
    scenarios = scenario_table()
    scratch = args.scratch
    bench_path = scratch / "benchmark.json"
    if args.mode in ("benchmark", "all"):
        bench = benchmark(pop)
        estimate = estimate_runtime(scenarios, bench)
        print(f"Synthetic bootstrap benchmark: estimated base serial bootstrap time "
              f"{estimate/60:.1f} minutes; {len(scenarios)} unique scenarios "
              "(excludes escalation and other overhead).", flush=True)
        if args.mode == "benchmark":
            json_write(bench_path, make_envelope([], duration, digest, bench, started))
            print(f"Total runtime for benchmark: {time.perf_counter() - started:.2f}s", flush=True)
            return
    else:
        data = json.loads(bench_path.read_text())
        if data["input_sha256"] != digest or data["T"] != duration:
            raise ValueError("Benchmark input identity mismatch")
        bench = data["benchmark"]
    if args.mode == "merge":
        rows = []
        times = []
        for label in POPS:
            for group in GROUPS:
                path = scratch / f"{label}-{group}.json"
                shard = json.loads(path.read_text())
                if shard["input_sha256"] != digest or shard["T"] != duration:
                    raise ValueError("Shard input identity mismatch")
                expected = [s["scenario_index"] for s in scenarios
                            if s["population"] == label and s["group"] == group]
                if [r["scenario_index"] for r in shard["scenario_table"]] != expected:
                    raise ValueError("Shard scenario membership mismatch")
                rows.extend(shard["scenario_table"])
                times.append(shard["runtime_seconds"])
        output_tables(rows, pop, duration, digest, bench,
                      {"execution": "split workflow jobs", "sum_shard_runtime_seconds": sum(times),
                       "longest_shard_runtime_seconds": max(times),
                       "benchmark_runtime_seconds": data["runtime_seconds"],
                       "merge_elapsed_before_output_seconds": time.perf_counter() - started})
    elif args.mode == "shard":
        if args.population is None or args.group is None:
            parser.error("shard requires --population and --group")
        selected = [s for s in scenarios if s["population"] == args.population and s["group"] == args.group]
        print(f"Shard: {len(selected)} scenarios; estimated base bootstrap time "
              f"{estimate_runtime(selected, bench)/60:.1f} minutes (plus truth and escalation).", flush=True)
        rows = [run_scenario(s, pop[s["population"]], duration) for s in selected]
        path = scratch / f"{args.population}-{args.group}.json"
        json_write(path, make_envelope(rows, duration, digest, bench, started))
    else:
        rows = [run_scenario(s, pop[s["population"]], duration) for s in scenarios]
        output_tables(rows, pop, duration, digest, bench,
                      {"execution": "serial", "elapsed_before_output_seconds": time.perf_counter() - started})
    print(f"Total runtime for {args.mode}: {time.perf_counter() - started:.2f}s", flush=True)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as exc:
        sys.exit(f"Power simulation failed: {exc}")
