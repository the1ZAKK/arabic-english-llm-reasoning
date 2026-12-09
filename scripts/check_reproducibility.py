"""Run the explicitly selected offline, standard-library research checks."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "research" / "prm_arabic_english"))
MODULES = (
    "test_prm800k_ingest",
    "test_translation_batch",
    "test_materialize_translation",
    "test_materialize_authorized_normalizations",
    "test_reviewed_export",
    "test_source_quarantine",
    "test_prm800k_production_sample",
    "test_select_production_translation_set",
    "test_resume_v2_local",
    "test_source_preserving_translation",
    "test_unattended_v2",
    "test_triage_exhausted_v2",
    "test_prepare_v2_recovery",
    "test_recover_v2",
    "test_recovery_runtime",
    "test_pilot_preparation_v1",
    "test_pilot_execution_v1",
    "test_project_evidence_v2",
    "test_semantic_recovery_v2",
    "test_semantic_runtime_v2",
    "test_research_contracts_v2",
    "test_laptop_evidence_v2_1",
    "test_semantic_policy_v2_1",
    "test_semantic_followup_v2_1",
    "test_semantic_runtime_v2_1",
    "test_ai_review_v2_1",
    "test_diagnostic_v2_1",
    "test_diagnostic_runtime_v2_1",
    "test_diagnostic_assessment_v2_1",
    "test_diagnostic_review_comparison_v2_1",
    "test_diagnostic_design_review_v2_1",
    "test_diagnostic_adjudication_v2_1",
    "test_review_followup_v2_2",
    "test_diagnostic_assessment_ui_v2_2",
    "test_review_browser_checks_v2_2",
    "test_restart_check_v1",
    "test_corpus_workload_v2_2",
    "test_sync_preflight_v1",
    "test_clean_development_v1",
    "test_private_overlap_review_v1",
    "test_diagnostic_decision_analysis_v2_3",
    "test_early_qc_attrition_v2_3",
    "test_early_qc_sampling_plan_v2_4",
    "test_evidence_audit_v3",
    "test_native_study_v1",
    "test_benchmark_feasibility_v3_1",
    "test_scoring_diagnosis_v3_1",
    "test_native_pilot_v3_2",
    "test_native_pilot_review_v3_2",
    "test_armath_audit_v1",
    "test_verify_armath_originals",
    "test_armath_feasibility_v4",
    "test_armath_quality_v4",
    "test_armath_development_v4_1",
    "test_armath_readiness_v4_2",
    "test_armath_executor_v4_2",
    "test_runtime_recovery_v4_3",
    "test_runtime_setup_v4_5",
    "test_checkpoint_compat_v4_6",
    "test_checkpoint_slices_v4_6_1",
    "test_gpu_fit_v4_7",
    "test_startup_policy_v4_7_1",
    "test_startup_projection_v4_7_2",
    "test_annotation_progress_v4_8",
    "test_development_progress_v4_9",
    "test_checkpoint_backend_v4_9",
    "test_checkpoint_wheel_v4_9_1",
    "test_checkpoint_claim_v4_9_2",
)

if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromNames(MODULES)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    sys.exit(0 if result.wasSuccessful() else 1)

