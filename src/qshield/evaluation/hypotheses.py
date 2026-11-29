"""H1/H2/H3 evaluation helpers; all model comparisons use predeclared chronological test rows."""
from __future__ import annotations
from collections import defaultdict
import numpy as np

from qshield.models.risk import RiskExample, RiskModel, classification_metrics, train_risk_model, evaluate_risk_model
from qshield.qualification.core import QualificationRecord, ProbeEpisode
from qshield.contracts.models import DiagnosticOutcome, ReferenceLabel


def train_h1_model_set(
    train: tuple[RiskExample, ...], calibration: tuple[RiskExample, ...], *,
    seed: int = 20261129, bootstrap_models: int = 15,
):
    """Train age-only, calibration-only, basic workload-aware and full model candidates."""
    age_names=tuple(sorted({f.name for row in train for f in row.feature_vector.features
        if f.family in {"freshness","calibration"} and
        ("age_seconds" in f.name or f.name.endswith("delta_prediction_seconds") or f.name.endswith("retrieval_age_at_prediction_seconds"))}))
    specs={
        "age_only":(("freshness","calibration"),age_names),
        "calibration_only":(("calibration",),None),
        "basic_workload_aware":(("workload","calibration","freshness"),None),
        "full_workload_aware":(("workload","calibration","freshness","sensitivity"),None),
    }
    models={}
    for name,(families,allowed) in specs.items():
        if not allowed and name=="age_only":
            raise ValueError("training data contains no documented age features")
        models[name] = train_risk_model(
            train, calibration, families=tuple(families), seed=seed,
            bootstrap_models=bootstrap_models, allowed_feature_names=allowed,
        )
    return models


def evaluate_h1_models(models: dict[str,RiskModel], test: tuple[RiskExample,...]) -> dict:
    report={name:evaluate_risk_model(model,test) for name,model in models.items()}
    report["comparison_basis"]="Same final-test episodes; no test-driven feature/model selection."
    report["hypothesis"]="H1: workload features improve risk ranking relative to age-only and calibration-only baselines."
    report["interpretation"]="Report AUROC/AUPRC/Brier and uncertainty; no H1 pass is inferred from point estimates alone."
    return report


def paired_group_bootstrap_delta(
    model_a: RiskModel, model_b: RiskModel, test: tuple[RiskExample,...], *,
    metric: str="auprc", repetitions: int=1000, seed: int=20261129,
) -> dict:
    """Cluster bootstrap Δ(metric A - metric B) by non-overlapping group IDs."""
    if metric not in {"auroc","auprc","brier"}:
        raise ValueError("metric must be auroc, auprc or brier")
    groups=defaultdict(list)
    for row in test: groups[row.group_id].append(row)
    ids=sorted(groups)
    if len(ids)<2: raise ValueError("at least two independent groups are required")
    def score(rows, model):
        preds=[model.predict(r.feature_vector,workload_family=r.workload_family,
                             backend_version=r.backend_version)["p_bad"] for r in rows]
        if any(p is None for p in preds): return None
        return classification_metrics([r.label for r in rows],preds)[metric]
    rng=np.random.default_rng(seed); deltas=[]
    for _ in range(repetitions):
        sampled=rng.choice(ids,size=len(ids),replace=True)
        rows=tuple(r for group in sampled for r in groups[str(group)])
        a=score(rows,model_a); b=score(rows,model_b)
        if a is not None and b is not None and a is not None and b is not None: deltas.append(float(a-b))
    if not deltas: return {"metric":metric,"valid_replicates":0,"delta_mean":None,"ci_95":None}
    return {"metric":metric,"valid_replicates":len(deltas),"delta_mean":float(np.mean(deltas)),
            "ci_95":[float(np.quantile(deltas,.025)),float(np.quantile(deltas,.975))],
            "bootstrap_unit":"group_id","seed":seed,
            "warning":"Bootstrap interval quantifies sampling variation under observed grouped test support; it does not cure domain shift."}


def evaluate_h3(records: tuple[QualificationRecord,...]) -> dict:
    bell=[r for r in records if "bell" in r.probe_family.lower()]
    structure=[r for r in records if "structure" in r.probe_family.lower() or "mirror" in r.probe_family.lower()]
    return {"hypothesis":"H3: structure-matched probes provide more useful workload-specific evidence than Bell-only checks.",
            "bell_records":[r.model_dump(mode="json") for r in bell],
            "structure_matched_records":[r.model_dump(mode="json") for r in structure],
            "status":"NOT_EVALUABLE" if not bell or not structure else "REQUIRES_PAIRED_HELD_OUT_COMPARISON",
            "warning":"Only paired held-out target outcomes on matched domains support H3; structural similarity scores alone do not."}


def compare_h3_paired_probe_episodes(episodes: tuple[ProbeEpisode,...], *, repetitions: int=2000, seed: int=20261129) -> dict:
    """Compare Bell and structure probe sensitivity on paired final-test workload/time groups.

    The bootstrap resamples independent group IDs, not individual shots or repeated episodes.
    """
    if repetitions < 1:
        raise ValueError("repetitions must be positive")
    grouped = defaultdict(dict)
    for row in episodes:
        if row.partition != "final_test":
            raise ValueError("H3 final comparison requires final_test partition rows")
        if row.probe_family in grouped[row.episode_id]:
            raise ValueError(f"duplicate probe family {row.probe_family!r} for episode {row.episode_id!r}")
        grouped[row.episode_id][row.probe_family] = row
    pairs = []
    for episode_id, family_rows in grouped.items():
        bell = [r for k, r in family_rows.items() if "bell" in k.lower()]
        structure = [r for k, r in family_rows.items() if "structure" in k.lower() or "mirror" in k.lower()]
        if len(bell) > 1 or len(structure) > 1:
            raise ValueError(f"multiple Bell or structure probe records for target episode {episode_id}; preselect one family result")
        if bell and structure:
            a, b = bell[0], structure[0]
            identity_a = (a.target_label, a.workload_id, a.group_id, a.workload_family,
                          a.backend_name, a.noise_domain)
            identity_b = (b.target_label, b.workload_id, b.group_id, b.workload_family,
                          b.backend_name, b.noise_domain)
            if identity_a != identity_b:
                raise ValueError(f"paired probe records differ in target/domain metadata for {episode_id}")
            pairs.append((a, b))
    in_domain_pairs = [(a, b) for a, b in pairs if a.in_domain and b.in_domain]
    positives = [(a, b) for a, b in in_domain_pairs if a.target_label == ReferenceLabel.DEGRADED]
    if not positives:
        return {"status": "NOT_EVALUABLE", "paired_episode_count": len(pairs),
                "in_domain_paired_episode_count": len(in_domain_pairs), "degraded_pair_count": 0,
                "out_of_domain_pair_count": len(pairs) - len(in_domain_pairs)}
    grouped_positive = defaultdict(list)
    for a, b in positives:
        grouped_positive[a.group_id].append((a, b))
    group_ids = sorted(grouped_positive)
    a_hits = np.asarray([a.probe_outcome == DiagnosticOutcome.ANOMALY for a, b in positives], dtype=float)
    b_hits = np.asarray([b.probe_outcome == DiagnosticOutcome.ANOMALY for a, b in positives], dtype=float)
    delta = b_hits - a_hits
    if len(group_ids) < 2:
        return {"status": "INSUFFICIENT_INDEPENDENT_GROUPS", "paired_episode_count": len(pairs),
                "in_domain_paired_episode_count": len(in_domain_pairs), "degraded_pair_count": len(positives),
                "independent_group_count": len(group_ids), "bell_sensitivity": float(a_hits.mean()),
                "structure_sensitivity": float(b_hits.mean()), "delta_structure_minus_bell": float(delta.mean()),
                "bootstrap_ci_95": None, "out_of_domain_pair_count": len(pairs) - len(in_domain_pairs),
                "caveat": "At least two independent workload/time groups are required for group bootstrap uncertainty."}
    rng = np.random.default_rng(seed)
    boots = []
    for _ in range(repetitions):
        sampled = rng.choice(group_ids, size=len(group_ids), replace=True)
        resampled = [pair for group in sampled for pair in grouped_positive[str(group)]]
        boots.append(float(np.mean([
            float(b.probe_outcome == DiagnosticOutcome.ANOMALY)
            - float(a.probe_outcome == DiagnosticOutcome.ANOMALY)
            for a, b in resampled
        ])))
    return {"status": "PAIRED_HELD_OUT_COMPARISON", "paired_episode_count": len(pairs),
            "in_domain_paired_episode_count": len(in_domain_pairs), "degraded_pair_count": len(positives),
            "independent_group_count": len(group_ids), "bell_sensitivity": float(a_hits.mean()),
            "structure_sensitivity": float(b_hits.mean()), "delta_structure_minus_bell": float(delta.mean()),
            "clustered_by_episode": True, "bootstrap_unit": "group_id",
            "bootstrap_ci_95": [float(np.quantile(boots, .025)), float(np.quantile(boots, .975))],
            "out_of_domain_pair_count": len(pairs) - len(in_domain_pairs), "seed": seed,
            "caveat": "The paired bootstrap resamples group_id; it does not correct for residual dependence across groups or prove hardware transfer."}
