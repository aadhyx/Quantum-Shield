from datetime import datetime,timezone,timedelta
import pytest
from qshield.contracts.models import CostVector,DiagnosticOutcome
from qshield.policy.engine import select_action,post_diagnostic_state
from qshield.policy.evaluation import PolicyEpisode,select_threshold,evaluate_frozen_threshold,compare_b1_to_b5
from qshield.qualification.core import QualificationRecord,ProportionInterval


def _episodes(prefix,n=60):
    rows=[]; t=datetime(2026,1,1,tzinfo=timezone.utc)
    offset = 365 if prefix.startswith("t") else 0
    for i in range(n):
        positive=i<n//2
        rows.append(PolicyEpisode(episode_id=f"{prefix}{i}",group_id=f"{prefix}g{i}",timestamp=t+timedelta(days=offset+i),
            target_degraded=positive,p_bad_full=.9 if positive else .1,p_bad_calibration=.8 if positive else .2,
            age_score=.85 if positive else .15,
            diagnostic_outcomes={"bell":DiagnosticOutcome.ANOMALY if positive else DiagnosticOutcome.NO_ANOMALY_OBSERVED_WITHIN_SCOPE},
            diagnostic_costs={"bell":CostVector(diagnostic_shots=100,probe_circuits=1,jobs=1)},
            diagnostic_qualification_status={"bell":"QUALIFIED"},diagnostic_domain_supported={"bell":True}))
    return tuple(rows)


def _qualified():
    ci=ProportionInterval(estimate=.95,lower=.90,upper=.99,numerator=95,denominator=100)
    return QualificationRecord(qualification_id="q",probe_family="bell",workload_families=("linear",),backend_names=("b",),
        noise_domains=("depolarizing",),status="QUALIFIED",sensitivity=ci,specificity=ci,
        inconclusive_rate=ProportionInterval(estimate=.01,lower=0,upper=.03,numerator=1,denominator=100),
        resource_coverage=ci,episode_count=100,independent_group_count=100,
        total_cost=CostVector(diagnostic_shots=10000,probe_circuits=100,jobs=100,
                              execution_seconds=500.0,queue_seconds=1000.0),
        validated_at=datetime(2026,1,1,tzinfo=timezone.utc))


def test_policy_threshold_selected_on_validation_and_frozen_test():
    val=_episodes("v"); test=_episodes("t")
    threshold=select_threshold(val,target_recall=.9,diagnostic_family="bell",score_name="full")
    assert threshold.feasible and threshold.selected_on_partition=="validation"
    result=evaluate_frozen_threshold(test,threshold)
    assert result.test_partition=="final_test"
    assert result.passes_target
    assert result.shot_saving==pytest.approx(.5)


def test_all_five_baselines_share_fixed_always_verify_denominator():
    result=compare_b1_to_b5(_episodes("v"),_episodes("t"),diagnostic_family="bell",target_recall=.9)
    assert set(result["baselines"])=={"B1","B2","B3","B4","B5"}
    assert result["always_verify_fixed_shots"]==6000
    assert result["baselines"]["B2"]["shot_saving"]==0
    assert result["baselines"]["B2"]["observed_end_to_end_recall"]==1.0
    assert result["baselines"]["B1"]["observed_end_to_end_recall"]==0.0


def test_policy_only_selects_qualified_probe_and_abstains_for_unsupported():
    risk={"domain_status":"SUPPORTED","p_bad":.8,"model_uncertainty":.02,"measurement_uncertainty":.02}
    decision=select_action(risk,(_qualified(),),workload_family="linear",backend_name="b",noise_domain="depolarizing",decision_id="d")
    assert decision.action=="RUN_DIAGNOSTIC"
    assert decision.selection_score is not None and decision.selection_score > 0
    assert decision.cost_vector.execution_seconds == 5.0
    assert decision.cost_vector.queue_seconds == 10.0
    decision2=select_action({**risk,"domain_status":"OUT_OF_DOMAIN"},(_qualified(),),workload_family="linear",backend_name="b",noise_domain="depolarizing",decision_id="d2")
    assert decision2.action=="WITHHOLD"


def test_post_diagnostic_failed_or_unqualified_never_becomes_pass():
    from qshield.contracts.models import PostDiagnosticStatus
    state=post_diagnostic_state(DiagnosticOutcome.EXECUTION_FAILED,qualification=_qualified())
    assert state==PostDiagnosticStatus.EXECUTION_FAILED
    unqualified=_qualified().model_copy(update={"status":"CONDITIONALLY_QUALIFIED"})
    assert post_diagnostic_state(DiagnosticOutcome.NO_ANOMALY_OBSERVED_WITHIN_SCOPE,qualification=unqualified)==PostDiagnosticStatus.OUT_OF_DOMAIN


def test_offline_policy_evaluator_rejects_unqualified_or_out_of_domain_probe_rows():
    rows = _episodes("v")
    bad = rows[0].model_copy(update={"diagnostic_qualification_status": {"bell": "CONDITIONALLY_QUALIFIED"}})
    with pytest.raises(ValueError, match="QUALIFIED in-domain"):
        select_threshold((bad, *rows[1:]), target_recall=.9, diagnostic_family="bell")
    bad_domain = rows[0].model_copy(update={"diagnostic_domain_supported": {"bell": False}})
    with pytest.raises(ValueError, match="QUALIFIED in-domain"):
        select_threshold((bad_domain, *rows[1:]), target_recall=.9, diagnostic_family="bell")


def test_b3_b4_shot_accounting_uses_each_baselines_own_score_not_b5_score():
    from qshield.policy.evaluation import PolicyEpisode, select_threshold, evaluate_frozen_threshold
    from qshield.contracts.models import DiagnosticOutcome, CostVector
    base = datetime(2026, 1, 1, tzinfo=timezone.utc)
    rows = []
    # Age ranks positives low and negatives high; calibration/full ranks the reverse.
    for i in range(80):
        positive = i % 2 == 0
        rows.append(PolicyEpisode(
            episode_id=f"e{i}", group_id=f"g{i}", timestamp=base + timedelta(days=i),
            target_degraded=positive,
            p_bad_full=0.95 if positive else 0.05,
            p_bad_calibration=0.90 if positive else 0.10,
            age_score=0.10 if positive else 0.90,
            diagnostic_outcomes={"bell": DiagnosticOutcome.ANOMALY if positive else DiagnosticOutcome.NO_ANOMALY_OBSERVED_WITHIN_SCOPE},
            diagnostic_costs={"bell": CostVector(diagnostic_shots=100, probe_circuits=1, jobs=1)},
            diagnostic_qualification_status={"bell":"QUALIFIED"},
            diagnostic_domain_supported={"bell":True},
        ))
    validation, test = tuple(rows[:40]), tuple(rows[40:])
    age_threshold = select_threshold(validation, target_recall=.5, diagnostic_family="bell", score_name="age")
    result = evaluate_frozen_threshold(test, age_threshold)
    assert result.qshield_shots == 4000  # reversed age ranking escalates all episodes at the recall-feasible threshold
    assert result.shot_saving == 0


def test_missing_uncertainty_does_not_take_low_risk_proceed_path():
    risk = {"domain_status":"SUPPORTED", "p_bad":0.01,
            "model_uncertainty":None, "measurement_uncertainty":None}
    decision = select_action(risk, tuple(), workload_family="linear", backend_name="b",
                             noise_domain="depolarizing", decision_id="missing-uncertainty")
    assert decision.action == "WITHHOLD"


def test_frozen_policy_test_rejects_reused_validation_groups():
    validation = _episodes("v")
    frozen = select_threshold(validation, target_recall=.9, diagnostic_family="bell")
    reused = _episodes("v-test")
    with pytest.raises(ValueError, match="strictly later|groups overlap"):
        evaluate_frozen_threshold(reused, frozen)


def test_policy_withholds_shot_saving_claim_when_final_test_recall_constraint_fails():
    validation = _episodes("v")
    threshold = select_threshold(validation, target_recall=.5, diagnostic_family="bell")
    later = _episodes("t")
    reversed_rows = tuple(row.model_copy(update={
        "p_bad_full": 0.0 if row.target_degraded else 1.0,
    }) for row in later)
    result = evaluate_frozen_threshold(reversed_rows, threshold)
    assert not result.passes_target
    assert result.shot_saving is None


def test_infeasible_validation_threshold_still_reports_fixed_b2_cost_not_savings():
    validation = _episodes("v")
    threshold = select_threshold(validation, target_recall=.99, diagnostic_family="bell")
    assert not threshold.feasible
    result = evaluate_frozen_threshold(_episodes("t"), threshold)
    assert result.qshield_shots == 0
    assert result.always_verify_shots == 6000
    assert result.shot_saving is None
