"""Single exact controller/worker claim contract; no legacy schema fallback."""
from gpu_fit_v4_7 import check, digest

SCHEMA='arabicprm-new-followup-fit-claim-v4.9.2'


def record(plan,approved,report_id):
    return {'schema':SCHEMA,'plan_sha256':digest(plan),'approval_sha256':digest(approved),
        'report_id':report_id,'parent_failed_plan_sha256':plan['parent_failed_plan_sha256']}


def validate(value,plan,approved,report_id):
    check(value==record(plan,approved,report_id),'new_worker_claim_mismatch')
