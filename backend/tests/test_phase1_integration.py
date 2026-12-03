"""Integration tests against real PostgreSQL with mocked external AI only."""
import io
import json
import os
from uuid import uuid4

import pytest
from docx import Document
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.core.security import get_current_user
from app.db.database import engine
from app.main import app

pytestmark = pytest.mark.skipif(not os.environ.get("TEST_DATABASE_URL"), reason="Set TEST_DATABASE_URL to a disposable local migrated *_test database")


def uid():
    return str(uuid4())


@pytest.fixture
def seed():
    ids = {key: uid() for key in ("hr", "hm", "other", "hr2", "pos", "pos2", "jd", "cv", "criterion", "app", "app2")}
    with engine.begin() as conn:
        # Only positions (and dependent data) are truncated; the default scoring policy remains intact.
        #
        # `RESTART IDENTITY` là phần bắt buộc, không phải cho đẹp: CASCADE xoá cả
        # `audit_events` (FK tới positions), nhưng sequence
        # `app_private.audit_event_chain_seq` gắn với bảng bị xoá *qua cascade* nên
        # PostgreSQL để nguyên nó. Thiếu cụm này thì event audit đầu tiên của lần
        # chạy thứ hai mang `chain_sequence` nối tiếp lần trước (đo được 2998 →
        # 3748), tức chuỗi hash "mới" không bắt đầu ở 1. Xem
        # `test_audit_chain_restarts_after_fixture_clears_audit_events`.
        conn.execute(text("TRUNCATE app_private.positions RESTART IDENTITY CASCADE"))
        conn.execute(text("TRUNCATE app_private.departments CASCADE"))
        # Cài đặt HR không nằm trong CASCADE của positions, nên nó là trạng thái
        # bền duy nhất mà test này để lại: `test_hr_settings_round_trip...` PATCH
        # `deadline_soon_days` thành 14 và không trả về 7, nên lần chạy thứ hai
        # trên cùng DB thấy `previous_value` = 14 và đỏ — đúng kiểu nhiễm bẩn
        # không lộ ra khi mỗi lần chạy lại dựng DB mới.
        #
        # Đặt lại về giá trị migration 00033 đã seed (7) thay vì TRUNCATE: xoá
        # trắng bảng thì `load_settings` tự trả mặc định từ code, nên phép kiểm
        # "mặc định đọc lên từ migration, không phải hằng số trong code" vẫn
        # xanh nhưng không còn chứng minh điều nó nói. Giữ dòng thì cả hai đúng.
        conn.execute(text(
            "INSERT INTO app_private.app_settings (setting_key, value_int, updated_by) VALUES "
            "('deadline_soon_days', 7, NULL), ('waiting_attention_days', 7, NULL), "
            "('llm_monthly_budget_usd_cents', 0, NULL) "
            "ON CONFLICT (setting_key) DO UPDATE SET value_int = EXCLUDED.value_int, updated_by = NULL, updated_at = now()"
        ))
        conn.execute(text("INSERT INTO app_private.ai_runtime_controls(service_type, enabled) VALUES ('BGE', false), ('LTR', false) ON CONFLICT (service_type) DO UPDATE SET enabled=false, updated_by=NULL"))
        conn.execute(text("UPDATE app_private.ai_configuration_versions SET status='DISABLED' WHERE status='ACTIVE'"))
        for key in ("hr", "hm", "other", "hr2"):
            conn.execute(text("INSERT INTO auth.users(id) VALUES (:id)"), {"id": ids[key]})
            conn.execute(text("INSERT INTO app_private.user_profiles(user_id, display_name) VALUES (:id, :name)"), {"id": ids[key], "name": key.upper()})
        conn.execute(text("INSERT INTO app_private.user_role_assignments(user_id, role_code) VALUES (:id, 'HR_RECRUITER')"), {"id": ids["hr"]})
        conn.execute(text("INSERT INTO app_private.user_role_assignments(user_id, role_code) VALUES (:id, 'HIRING_MANAGER')"), {"id": ids["hm"]})
        for key in ("pos", "pos2"):
            creator = ids["hr"] if key == "pos" else ids["hr2"]
            conn.execute(text("INSERT INTO app_private.positions(position_id, position_code, title, created_by) VALUES (:id, :code, :title, :creator)"),
                         {"id": ids[key], "code": ids[key], "title": key, "creator": creator})
        for pos, user, role in (("pos", "hr", "HR_RECRUITER"), ("pos", "hm", "HIRING_MANAGER"), ("pos2", "hr2", "HR_RECRUITER")):
            conn.execute(text("INSERT INTO app_private.position_assignments(position_id,user_id,position_role) VALUES (:pos,:user,:role)"),
                         {"pos": ids[pos], "user": ids[user], "role": role})
        conn.execute(text("INSERT INTO app_private.jd_versions(jd_version_id,position_id,version_number,content_text,created_by) VALUES (:id,:pos,1,'JD',:hr)"),
                     {"id": ids["jd"], "pos": ids["pos"], "hr": ids["hr"]})
        conn.execute(text("INSERT INTO app_private.criteria_versions(criteria_version_id,position_id,jd_version_id,version_number,status) VALUES (:id,:pos,:jd,1,'DRAFT')"),
                     {"id": ids["cv"], "pos": ids["pos"], "jd": ids["jd"], "hr": ids["hr"]})
        conn.execute(text("INSERT INTO app_private.criteria_items(criterion_id,criteria_version_id,name,description,category,weight_in_group,display_order) VALUES (:id,:cv,'Python','Python experience','MUST_HAVE',100,1)"),
                     {"id": ids["criterion"], "cv": ids["cv"]})
        for pos, user, a in (("pos", "hr", "app"), ("pos2", "hr2", "app2")):
            conn.execute(text("INSERT INTO app_private.applications(application_id,position_id,created_by) VALUES (:id,:pos,:user)"),
                         {"id": ids[a], "pos": ids[pos], "user": ids[user]})
            conn.execute(text("INSERT INTO app_private.application_identities(application_id,display_name) VALUES (:id,:name)"),
                         {"id": ids[a], "name": "Candidate " + a})
    return ids


@pytest.fixture
def client():
    async def identity(request):
        return {"user_id": request.headers["x-test-user"], "email": "test@example.org"}
    # FastAPI inspects the annotation to inject the request, not a query parameter.
    from starlette.requests import Request
    identity.__annotations__["request"] = Request
    app.dependency_overrides[get_current_user] = identity
    client = TestClient(app)
    yield client
    app.dependency_overrides.clear()
    client.close()


def headers(user):
    return {"x-test-user": user}


def create_test_department():
    with engine.begin() as conn:
        return str(conn.execute(text("""
            INSERT INTO app_private.departments (name, code_format)
            VALUES ('Phòng Công nghệ thông tin', 'REQ-IT-{SEQ:000}')
            RETURNING department_id
        """)).scalar_one())


def test_managed_controls_default_off_and_are_backend_only(seed):
    with engine.connect() as conn:
        controls = conn.execute(text("SELECT service_type, enabled FROM app_private.ai_runtime_controls ORDER BY service_type")).all()
        assert controls == [('BGE', False), ('LTR', False)]
        assert not conn.execute(text("SELECT has_table_privilege('anon', 'app_private.ai_runtime_controls', 'SELECT')")).scalar_one()
        assert not conn.execute(text("SELECT has_table_privilege('authenticated', 'app_private.ai_runtime_controls', 'SELECT')")).scalar_one()
        assert conn.execute(text("SELECT has_table_privilege('service_role', 'app_private.ai_runtime_controls', 'SELECT')")).scalar_one()
        assert conn.execute(text("SELECT has_column_privilege('service_role', 'app_private.ai_runtime_controls', 'enabled', 'UPDATE')")).scalar_one()
        assert not conn.execute(text("SELECT has_table_privilege('service_role', 'app_private.ai_runtime_controls', 'DELETE')")).scalar_one()


def test_position_scope_and_dashboard_counts(client, seed):
    r = client.get("/v1/positions", headers=headers(seed["hr"]))
    assert r.status_code == 200, r.text
    assert [p["position_id"] for p in r.json()] == [seed["pos"]]
    assert client.get(f"/v1/positions/{seed['pos']}", headers=headers(seed["hr"])).status_code == 200
    assert client.patch(f"/v1/positions/{seed['pos']}", headers=headers(seed["hm"]), json={"status": "PAUSED"}).status_code == 403
    r = client.get("/v1/positions", headers=headers(seed["other"]))
    assert r.status_code == 200 and r.json() == []
    r = client.get("/v1/dashboard/summary", headers=headers(seed["hr"]))
    assert r.status_code == 200, r.text
    assert r.json()["total_applications"] == 1
    assert r.json()["applications_by_status"]["NEW"] == 1
    r = client.get("/v1/dashboard/summary", headers=headers(seed["hm"]))
    assert r.status_code == 200 and r.json()["total_applications"] == 0
    r = client.get(f"/v1/dashboard/position/{seed['pos2']}", headers=headers(seed["hr"]))
    assert r.status_code == 403


def test_workspace_and_work_queue_are_position_scoped(client, seed):
    workspace = client.get(f"/v1/positions/{seed['pos']}/workspace", headers=headers(seed["hr"]))
    assert workspace.status_code == 200, workspace.text
    body = workspace.json()
    assert body["viewer"]["is_hr"] is True
    assert body["criteria"]["current_status"] == "DRAFT"
    assert body["counts"]["total"] == 1
    assert body["counts"]["not_assessed"] == 1
    assert body["workflow"]["next_action"]["code"] == "REVIEW_CRITERIA_HR"

    queue = client.get("/v1/dashboard/work-queue", headers=headers(seed["hr"]))
    assert queue.status_code == 200, queue.text
    items = queue.json()["items"]
    assert [(item["type"], item["position_id"]) for item in items] == [("CRITERIA_PENDING_HR", seed["pos"])]
    assert queue.json()["summary"]["criteria_pending_action"] == 1

    hm_queue = client.get("/v1/dashboard/work-queue", headers=headers(seed["hm"]))
    assert hm_queue.status_code == 200, hm_queue.text
    assert hm_queue.json()["items"] == []
    assert hm_queue.json()["summary"]["files_needing_review"] == 0

    assert client.get(f"/v1/positions/{seed['pos']}/workspace", headers=headers(seed["other"])).status_code == 403
    other_queue = client.get("/v1/dashboard/work-queue", headers=headers(seed["other"]))
    assert other_queue.status_code == 200 and other_queue.json()["items"] == []


def test_dual_approval_changes_and_immutable_approved_rubric(client, seed):
    base = f"/v1/criteria/{seed['cv']}"
    decision = lambda user, action, comment=None: client.post(base + "/approve", headers=headers(seed[user]), json={"action": action, "comment": comment})
    assert decision("hm", "APPROVE").status_code == 403
    assert decision("other", "APPROVE").status_code == 403
    assert decision("hr", "APPROVE").json()["status"] == "PENDING_HM_APPROVAL"
    assert decision("hr", "APPROVE").status_code == 403
    assert decision("hm", "REQUEST_CHANGES").status_code == 400
    assert decision("hm", "REQUEST_CHANGES", "Thêm yêu cầu dự án").json()["status"] == "DRAFT"
    item = f"{base}/items/{seed['criterion']}"
    assert client.patch(item, headers=headers(seed["hm"]), json={"description": "changed"}).status_code == 403
    assert client.patch(item, headers=headers(seed["hr"]), json={"description": "Dự án Python thực tế"}).status_code == 200
    assert decision("hr", "APPROVE").status_code == 200
    assert decision("hm", "APPROVE").json()["status"] == "APPROVED"
    assert client.patch(item, headers=headers(seed["hr"]), json={"name": "Changed"}).status_code == 400
    history = client.get(base + "/approval-events", headers=headers(seed["hr"]))
    assert history.status_code == 200 and len(history.json()) == 4
    assert history.json()[1]["comment"] == "Thêm yêu cầu dự án"



def test_dual_approval_requires_distinct_accounts_even_with_both_roles(client, seed):
    with engine.begin() as conn:
        conn.execute(text("""INSERT INTO app_private.position_assignments
            (position_id, user_id, position_role) VALUES (:position, :user, 'HIRING_MANAGER')"""),
            {"position": seed["pos"], "user": seed["hr"]})
    url = f"/v1/criteria/{seed['cv']}/approve"
    assert client.post(url, headers=headers(seed["hr"]), json={"action": "APPROVE"}).status_code == 200
    self_review = client.post(url, headers=headers(seed["hr"]), json={"action": "APPROVE"})
    assert self_review.status_code == 409
    with engine.connect() as conn:
        row = conn.execute(text("""SELECT status, approved_by_hr, approved_by_hm
            FROM app_private.criteria_versions WHERE criteria_version_id = :id"""), {"id": seed["cv"]}).mappings().one()
        events = conn.execute(text("SELECT count(*) FROM app_private.criteria_approval_events WHERE criteria_version_id = :id"), {"id": seed["cv"]}).scalar_one()
    assert row["status"] == "PENDING_HM_APPROVAL" and row["approved_by_hm"] is None and events == 1
    final = client.post(url, headers=headers(seed["hm"]), json={"action": "APPROVE"})
    assert final.status_code == 200 and final.json()["status"] == "APPROVED"


def test_admin_and_hr_lead_can_directly_approve_without_hm(client, seed):
    admin, lead = uid(), uid()
    with engine.begin() as conn:
        for user_id, role in ((admin, "ADMIN"), (lead, "HR_LEAD")):
            conn.execute(text("INSERT INTO auth.users(id) VALUES (:id)"), {"id": user_id})
            conn.execute(text("INSERT INTO app_private.user_profiles(user_id, display_name) VALUES (:id, :name)"),
                         {"id": user_id, "name": role.title()})
            conn.execute(text("INSERT INTO app_private.user_role_assignments(user_id, role_code) VALUES (:id, :role)"),
                         {"id": user_id, "role": role})

    route = f"/v1/criteria/{seed['cv']}/approve"
    assert client.post(route, headers=headers(seed["hr"]), json={"action": "DIRECT_APPROVE"}).status_code == 403
    assert client.post(route, headers=headers(seed["hm"]), json={"action": "DIRECT_APPROVE"}).status_code == 403

    # HR Lead can finalize a draft directly; HM approval remains bypassed,
    # not impersonated, so approved_by_hm stays empty.
    response = client.post(route, headers=headers(lead), json={"action": "DIRECT_APPROVE"})
    assert response.status_code == 200, response.text
    assert response.json()["status"] == "APPROVED"
    with engine.connect() as conn:
        row = conn.execute(text("""
            SELECT status, approved_by_hr, approved_by_hm
            FROM app_private.criteria_versions WHERE criteria_version_id = :id
        """), {"id": seed["cv"]}).mappings().one()
        events = conn.execute(text("""
            SELECT reviewer_role, decision FROM app_private.criteria_approval_events
            WHERE criteria_version_id = :id ORDER BY decided_at, event_id
        """), {"id": seed["cv"]}).mappings().all()
    assert row["status"] == "APPROVED" and row["approved_by_hm"] is None
    assert [(event["reviewer_role"], event["decision"]) for event in events] == [("HR_LEAD", "DIRECT_APPROVE")]

    # Admin can also finalize after the normal HR step, preserving the HR
    # approver while still recording that HM was bypassed.
    version_id, item_id = uid(), uid()
    with engine.begin() as conn:
        conn.execute(text("""
            INSERT INTO app_private.criteria_versions
                (criteria_version_id, position_id, jd_version_id, version_number, status)
            VALUES (:id, :pos, :jd, 2, 'DRAFT')
        """), {"id": version_id, "pos": seed["pos"], "jd": seed["jd"]})
        conn.execute(text("""
            INSERT INTO app_private.criteria_items
                (criterion_id, criteria_version_id, name, description, category, weight_in_group, display_order)
            VALUES (:id, :version, 'Python', 'Python experience', 'MUST_HAVE', 100, 1)
        """), {"id": item_id, "version": version_id})
    route2 = f"/v1/criteria/{version_id}/approve"
    assert client.post(route2, headers=headers(seed["hr"]), json={"action": "APPROVE"}).json()["status"] == "PENDING_HM_APPROVAL"
    response = client.post(route2, headers=headers(admin), json={"action": "DIRECT_APPROVE"})
    assert response.status_code == 200, response.text
    assert response.json()["status"] == "APPROVED"
    with engine.connect() as conn:
        row = conn.execute(text("""
            SELECT status, approved_by_hr::text AS approved_by_hr, approved_by_hm
            FROM app_private.criteria_versions WHERE criteria_version_id = :id
        """), {"id": version_id}).mappings().one()
        events = conn.execute(text("""
            SELECT reviewer_role, decision FROM app_private.criteria_approval_events
            WHERE criteria_version_id = :id ORDER BY decided_at, event_id
        """), {"id": version_id}).mappings().all()
    assert row["approved_by_hr"] == seed["hr"] and row["approved_by_hm"] is None
    assert [(event["reviewer_role"], event["decision"]) for event in events] == [
        ("HR_RECRUITER", "APPROVE"), ("ADMIN", "DIRECT_APPROVE")]


def test_status_shortlist_permissions_feedback_and_revocation(client, seed):
    base = f"/v1/applications/{seed['app']}"
    change = lambda user, status, reason=None: client.patch(base + "/status", headers=headers(seed[user]), json={"new_status": status, "reason": reason})
    assert change("hm", "IN_REVIEW").status_code == 403
    assert change("hr", "SHORTLIST").status_code == 400
    assert change("hr", "REJECTED_SCREENING").status_code == 400
    assert change("hr", "IN_REVIEW").status_code == 200
    assert change("hr", "SHORTLIST").status_code == 200
    assert client.get(base, headers=headers(seed["hm"])).status_code == 403
    with engine.begin() as conn:
        conn.execute(text("UPDATE app_private.application_identities SET email='private@example.test', phone='0123456789' WHERE application_id=:id"), {"id": seed["app"]})
        conn.execute(text("""INSERT INTO app_private.application_documents(application_id,bucket,storage_path,original_filename,mime_type,size_bytes,file_processing_status,processing_error)
            VALUES (:id,'cv-originals','synthetic','synthetic.pdf','application/pdf',100,'NEEDS_HR_REVIEW','Synthetic internal diagnostic')"""), {"id": seed["app"]})
    payload = {"position_id": seed["pos"], "shared_with_user_id": seed["hm"], "application_ids": [seed["app"]], "allow_cv_view": False}
    assert client.post("/v1/shortlist/share", headers=headers(seed["other"]), json=payload).status_code == 403
    invalid = dict(payload, application_ids=[seed["app2"]])
    assert client.post("/v1/shortlist/share", headers=headers(seed["hr"]), json=invalid).status_code == 400
    response = client.post("/v1/shortlist/share", headers=headers(seed["hr"]), json=payload)
    assert response.status_code == 201, response.text
    share = response.json()["share_id"]
    for user, direction in (("hr", "sent"), ("hm", "received")):
        inbox = client.get("/v1/shortlist/shared-with-me", headers=headers(seed[user]))
        assert inbox.status_code == 200 and inbox.json()[0]["direction"] == direction
    detail = client.get(base, headers=headers(seed["hm"]))
    assert detail.status_code == 200 and detail.json()["can_view_cv"] is False
    assert detail.json()["identity"]["email"] is None and detail.json()["identity"]["phone"] is None
    assert detail.json()["documents"] == [] and detail.json()["file_processing_status"] == "UNKNOWN"
    assert client.get(base + "/cv-download-url", headers=headers(seed["hm"])).status_code == 403
    feedback = client.post(f"/v1/shortlist/{share}/feedback", headers=headers(seed["hm"]), json={"content": "Phù hợp", "application_id": seed["app"]})
    assert feedback.status_code == 201, feedback.text
    detail = client.get(f"/v1/shortlist/{share}", headers=headers(seed["hr"]))
    assert detail.status_code == 200 and detail.json()["feedback"][0]["author_name"] == "HM"
    assert client.post(f"/v1/shortlist/{share}/revoke", headers=headers(seed["hm"])).status_code == 403
    assert client.post(f"/v1/shortlist/{share}/revoke", headers=headers(seed["hr"])).status_code == 200
    assert client.get(base, headers=headers(seed["hm"])).status_code == 403
    assert client.get(f"/v1/shortlist/{share}", headers=headers(seed["hm"])).status_code == 403
    assert change("hr", "INTERVIEW").status_code == 200
    assert change("hr", "REJECTED_INTERVIEW", "Không phù hợp chuyên môn").status_code == 200
    with engine.connect() as conn:
        events = conn.execute(text("SELECT new_status, reason_code FROM app_private.application_status_events WHERE application_id=:a ORDER BY changed_at"), {"a": seed["app"]}).mappings().all()
    assert [x["new_status"] for x in events] == ["IN_REVIEW", "SHORTLIST", "INTERVIEW", "REJECTED_INTERVIEW"]
    assert events[-1]["reason_code"] == "Không phù hợp chuyên môn"
    history = client.get(base + "/status-events", headers=headers(seed["hr"]))
    assert history.status_code == 200 and history.json()[0]["reason"] == "Không phù hợp chuyên môn"
    assert client.get(base + "/status-events", headers=headers(seed["hm"])).status_code == 403


def test_operation_access_and_progress(client, seed):
    op, batch = uid(), uid()
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO app_private.operations(operation_id,position_id,capability,requested_by,status) VALUES (:id,:pos,'CV_PROCESSING',:hr,'PROCESSING')"), {"id": op, "pos": seed["pos"], "hr": seed["hr"]})
        conn.execute(text("INSERT INTO app_private.cv_batches(batch_id,position_id,uploaded_by,operation_id,status,total_files,total_size_bytes,processed_files,failed_files) VALUES (:id,:pos,:hr,:op,'PROCESSING',4,100,2,1)"), {"id": batch, "pos": seed["pos"], "hr": seed["hr"], "op": op})
    response = client.get(f"/v1/operations/{op}", headers=headers(seed["hr"]))
    assert response.status_code == 200 and response.json()["progress"]["percent_complete"] == 75
    assert client.get(f"/v1/operations/{op}", headers=headers(seed["hm"])).status_code == 403
    assert client.get(f"/v1/operations/position/{seed['pos']}/active", headers=headers(seed["hr"])).json()["operation_id"] == op
    assert client.get(f"/v1/operations/position/{seed['pos']}/active", headers=headers(seed["other"])).status_code == 403


@pytest.mark.parametrize("valid_quote", [True, False])
def test_upload_worker_runs_scoped_pipeline_with_stubbed_ai(client, seed, tmp_path, monkeypatch, valid_quote):
    from app.core.config import settings
    from app.schemas.criteria import CriterionRating
    from app.services.matching import matching_engine
    from app.workers.processor import llm_client, worker
    monkeypatch.setattr(settings, "LOCAL_STORAGE_PATH", str(tmp_path))
    monkeypatch.setitem(matching_engine.SCORE_MAP, CriterionRating.STRONG_MATCH, 95)
    async def extract(**kwargs):
        return {"education": [], "work_history": [], "skills": ["Python"], "certifications": []}
    async def match(**kwargs):
        quote = "Developed Python systems for five years" if valid_quote else "Completely fabricated work experience"
        return {"findings": [{"criterion_id": kwargs["rubric"][0]["criterion_id"], "outcome": "STRONG_MATCH", "confidence": .9, "confidence_band": "HIGH", "evidence": {"verbatim_quote": quote, "page_number": 1}}]}
    monkeypatch.setattr(llm_client, "extract_candidate_profile", extract)
    monkeypatch.setattr(llm_client, "match_criterion_evidence", match)
    document = Document(); document.add_paragraph(
        "Developed Python systems for five years. test@example.com" if valid_quote
        else "Developed backend systems for five years. test@example.com")
    content = io.BytesIO(); document.save(content)
    files = [("files", ("candidate.docx", content.getvalue(), "application/octet-stream")),
             ("files", ("bad.pdf", b"not-a-pdf", "application/pdf"))]
    route = f"/v1/applications/upload-batch/{seed['pos']}"
    assert client.post(route, headers=headers(seed["hm"]), files=files).status_code == 403
    assert client.post(route, headers=headers(seed["hr"]), files=files).status_code == 400  # approvals required
    with engine.begin() as conn:
        conn.execute(text("UPDATE app_private.criteria_versions SET status='APPROVED' WHERE criteria_version_id=:id"), {"id": seed["cv"]})
    response = client.post(route, headers=headers(seed["hr"]), files=files)
    assert response.status_code == 202, response.text
    op = response.json()["operation_id"]
    progress = client.get(f"/v1/operations/{op}", headers=headers(seed["hr"])).json()["progress"]
    assert progress["total"] == 2 and progress["processed"] == 0 and progress["failed"] == 1
    assert progress["invalid_files"][0]["original_filename"] == "bad.pdf"
    assert client.post(route, headers=headers(seed["hr"]), files=files).status_code == 409
    queued = client.post(f"/v1/assessments/run/{seed['pos']}", headers=headers(seed["hr"]))
    assert queued.status_code == 202 and queued.json()["operation_id"] == op
    worker._process_pending_operations()
    with engine.connect() as conn:
        operation = conn.execute(text("SELECT status,error_message FROM app_private.operations WHERE operation_id=:id"), {"id": op}).mappings().one()
        assert operation["status"] == "COMPLETED", operation["error_message"]
        uploaded_app = str(conn.execute(text("SELECT application_id FROM app_private.cv_batch_items WHERE batch_id=(SELECT batch_id FROM app_private.cv_batches WHERE operation_id=:op) AND application_id IS NOT NULL"), {"op": op}).scalar_one())
        result = conn.execute(text("SELECT matching_status,matching_score,evidence_coverage FROM app_private.assessment_runs WHERE application_id=:app AND status='COMPLETED'"), {"app": uploaded_app}).mappings().one()
        assert result["matching_status"] == ("MEETS_MANDATORY" if valid_quote else "NEEDS_HR_VERIFICATION")
        assert float(result["matching_score"]) == 95 if valid_quote else result["matching_score"] is None
        criterion_result = conn.execute(text("SELECT score, decision_source, evidence_chunk_id FROM app_private.criterion_assessment_results")).mappings().one()
        assert float(criterion_result["score"]) == 95 if valid_quote else criterion_result["score"] is None
        assert criterion_result["decision_source"] == ("RULE" if valid_quote else "LLM")
        assert (criterion_result["evidence_chunk_id"] is not None) if valid_quote else criterion_result["evidence_chunk_id"] is None
        assert conn.execute(text("SELECT verification_status FROM app_private.evidence_items")).scalar_one() == ("VERIFIED" if valid_quote else "FAILED")
        assert conn.execute(text("SELECT COUNT(*) FROM app_private.ranking_items WHERE position_id=:pos"), {"pos": seed["pos"]}).scalar_one() == 1
        assert conn.execute(text("SELECT COUNT(*) FROM app_private.assessment_runs WHERE application_id=:app"), {"app": seed["app2"]}).scalar_one() == 0
        assert conn.execute(text("SELECT application_status FROM app_private.applications WHERE application_id=:app"), {"app": uploaded_app}).scalar_one() == "NEW"
    assert client.get(f"/v1/applications/{uploaded_app}/cv-file", headers=headers(seed["hr"])).content == content.getvalue()
    assert client.get(f"/v1/applications/{uploaded_app}/cv-file", headers=headers(seed["hm"])).status_code == 403
    detail = client.get(f"/v1/applications/{uploaded_app}", headers=headers(seed["hr"]))
    assert detail.status_code == 200 and len(detail.json()["latest_assessment"]["criterion_results"]) == 1
    listed = client.get(f"/v1/applications?position_id={seed['pos']}", headers=headers(seed["hr"]))
    assert listed.status_code == 200 and len(listed.json()) == 2
    progress = client.get(f"/v1/operations/{op}", headers=headers(seed["hr"])).json()
    assert progress["status"] == "COMPLETED" and progress["progress"]["processed"] == 1
    ranking = client.get(f"/v1/assessments/ranking/latest/{seed['pos']}", headers=headers(seed["hr"]))
    assert ranking.status_code == 200 and ranking.json()[0]["application_id"] == uploaded_app
    assessment_id = detail.json()["latest_assessment"]["assessment_id"]
    assert client.get(f"/v1/assessments/{assessment_id}", headers=headers(seed["hr"])).status_code == 200
    for state in ("IN_REVIEW", "SHORTLIST"):
        assert client.patch(f"/v1/applications/{uploaded_app}/status", headers=headers(seed["hr"]), json={"new_status": state}).status_code == 200
    share_payload = {"position_id": seed["pos"], "shared_with_user_id": seed["hm"], "application_ids": [uploaded_app], "allow_cv_view": False}
    shared = client.post("/v1/shortlist/share", headers=headers(seed["hr"]), json=share_payload).json()["share_id"]
    summary = client.get(f"/v1/applications/{uploaded_app}", headers=headers(seed["hm"]))
    assert summary.status_code == 200 and summary.json()["latest_assessment"]["criterion_results"] == []
    assert client.get(f"/v1/assessments/{assessment_id}", headers=headers(seed["hm"])).status_code == 403
    assert client.get(f"/v1/applications/{uploaded_app}/cv-file", headers=headers(seed["hm"])).status_code == 403
    assert client.post(f"/v1/shortlist/{shared}/revoke", headers=headers(seed["hr"])).status_code == 200
    shared = client.post("/v1/shortlist/share", headers=headers(seed["hr"]), json={**share_payload, "allow_cv_view": True}).json()["share_id"]
    assert client.get(f"/v1/applications/{uploaded_app}/cv-file", headers=headers(seed["hm"])).content == content.getvalue()
    assert client.get(f"/v1/assessments/{assessment_id}", headers=headers(seed["hm"])).status_code == 200
    assert client.post(f"/v1/shortlist/{shared}/revoke", headers=headers(seed["hr"])).status_code == 200
    assert client.get(f"/v1/applications/{uploaded_app}/cv-file", headers=headers(seed["hm"])).status_code == 403


def test_create_position_requires_hr_and_assigned_hm(client, seed):
    department_id = create_test_department()
    payload = {"department_id": department_id, "title": "Engineer", "jd_content": "Job description", "hiring_manager_user_id": seed["hm"]}
    assert client.post("/v1/positions", headers=headers(seed["hm"]), json=payload).status_code == 403
    assert client.post("/v1/positions", headers=headers(seed["hr"]), json={**payload, "hiring_manager_user_id": None}).status_code == 400
    result = client.post("/v1/positions", headers=headers(seed["hr"]), json=payload)
    assert result.status_code == 201, result.text
    assert result.json()["position_code"] == "REQ-IT-001"
    assert result.json()["department_id"] == department_id
    created = result.json()["position_id"]
    second = client.post("/v1/positions", headers=headers(seed["hr"]), json={**payload, "title": "Engineer 2"})
    assert second.status_code == 201, second.text
    assert second.json()["position_code"] == "REQ-IT-002"
    with engine.connect() as conn:
        roles = conn.execute(text("SELECT position_role FROM app_private.position_assignments WHERE position_id=:id ORDER BY position_role"), {"id": created}).scalars().all()
        assert roles == ["HIRING_MANAGER", "HR_RECRUITER"]
        assert conn.execute(text("SELECT content_text FROM app_private.jd_versions WHERE position_id=:id"), {"id": created}).scalar_one() == "Job description"
        assert conn.execute(text("SELECT org_unit FROM app_private.positions WHERE position_id=:id"), {"id": created}).scalar_one() == "Phòng Công nghệ thông tin"


def test_departments_are_admin_managed_and_used_by_positions(client, seed):
    admin = uid()
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO auth.users(id) VALUES (:id)"), {"id": admin})
        conn.execute(text("INSERT INTO app_private.user_profiles(user_id, display_name) VALUES (:id, 'ADMIN')"), {"id": admin})
        conn.execute(text("INSERT INTO app_private.user_role_assignments(user_id, role_code) VALUES (:id, 'ADMIN')"), {"id": admin})
    payload = {"name": "Phòng Nhân sự", "code_format": "REQ-HR-{SEQ:000}", "is_active": True}
    assert client.post("/v1/departments", headers=headers(seed["hr"]), json=payload).status_code == 403
    created = client.post("/v1/departments", headers=headers(admin), json=payload)
    assert created.status_code == 201, created.text
    department_id = created.json()["department_id"]
    assert client.post("/v1/departments", headers=headers(admin), json=payload).status_code == 409
    listed = client.get("/v1/departments", headers=headers(seed["hr"]))
    assert listed.status_code == 200 and listed.json()[0]["department_id"] == department_id
    position = client.post("/v1/positions", headers=headers(seed["hr"]), json={
        "department_id": department_id, "title": "HR Specialist", "jd_content": "Job description",
        "hiring_manager_user_id": seed["hm"],
    })
    assert position.status_code == 201, position.text
    assert position.json()["position_code"] == "REQ-HR-001"
    assert client.delete(f"/v1/departments/{department_id}", headers=headers(admin)).status_code == 409
    updated = client.patch(f"/v1/departments/{department_id}", headers=headers(admin), json={"is_active": False})
    assert updated.status_code == 200 and updated.json()["is_active"] is False
    assert client.get("/v1/departments", headers=headers(seed["hr"])).json() == []


def test_status_to_acceptance_is_explicit_and_audited(client, seed):
    route = f"/v1/applications/{seed['app']}/status"
    for step in ("IN_REVIEW", "SHORTLIST", "INTERVIEW", "OFFERED", "ACCEPTED"):
        assert client.patch(route, headers=headers(seed["hr"]), json={"new_status": step}).status_code == 200
    assert client.patch(route, headers=headers(seed["hr"]), json={"new_status": "IN_REVIEW"}).status_code == 400
    with engine.connect() as conn:
        assert conn.execute(text("SELECT COUNT(*) FROM app_private.application_status_events WHERE application_id=:id"), {"id": seed["app"]}).scalar_one() == 5


def test_simultaneous_hr_approval_records_one_decision(client, seed):
    from concurrent.futures import ThreadPoolExecutor
    route = f"/v1/criteria/{seed['cv']}/approve"
    def approve():
        return client.post(route, headers=headers(seed["hr"]), json={"action": "APPROVE"}).status_code
    with ThreadPoolExecutor(max_workers=2) as pool:
        statuses = sorted(pool.map(lambda _: approve(), range(2)))
    assert statuses == [200, 403]
    with engine.connect() as conn:
        assert conn.execute(text("SELECT COUNT(*) FROM app_private.criteria_approval_events WHERE criteria_version_id=:id"), {"id": seed["cv"]}).scalar_one() == 1


def test_generate_criteria_requires_hr_and_rejects_invalid_ai(client, seed, monkeypatch):
    from app.api.criteria import llm_client
    async def invalid(**kwargs):
        return {"criteria": []}
    monkeypatch.setattr(llm_client, "extract_criteria_from_jd", invalid)
    route = f"/v1/criteria/generate/{seed['pos']}"
    assert client.post(route, headers=headers(seed["hm"])).status_code == 403
    assert client.post(route, headers=headers(seed["hr"])).status_code == 502
    async def valid(**kwargs):
        return {"criteria": [{"name": "Python", "description": "Real projects", "category": "MUST_HAVE", "weight": 100, "expected_evidence_keywords": ["Python"]}]}
    monkeypatch.setattr(llm_client, "extract_criteria_from_jd", valid)
    response = client.post(route, headers=headers(seed["hr"]))
    assert response.status_code == 202, response.text
    assert response.json()["status"] == "DRAFT" and response.json()["version_number"] == 2
    versions = client.get(f"/v1/criteria/position/{seed['pos']}/versions", headers=headers(seed["hm"]))
    assert versions.status_code == 200 and len(versions.json()) == 2


def test_criteria_draft_can_be_customized_and_weights_must_total_100_in_each_group(client, seed, monkeypatch):
    from app.api.criteria import llm_client
    async def valid(**kwargs):
        return {"criteria": [
            {"name": "Python backend experience", "description": "Production Python APIs", "category": "MUST_HAVE", "weight": 42, "expected_evidence_keywords": ["Python"]},
            {"name": "PostgreSQL production experience", "description": "Production PostgreSQL", "category": "MUST_HAVE", "weight": 28, "expected_evidence_keywords": ["PostgreSQL"]},
            {"name": "Docker/container delivery", "description": "Docker delivery", "category": "NICE_TO_HAVE", "weight": 30, "expected_evidence_keywords": ["Docker"]},
        ]}
    monkeypatch.setattr(llm_client, "extract_criteria_from_jd", valid)
    generated = client.post(f"/v1/criteria/generate/{seed['pos']}", headers=headers(seed["hr"]))
    assert generated.status_code == 202, generated.text
    version = generated.json()
    version_id = version["criteria_version_id"]
    weights = {item["name"]: float(item["weight_in_group"]) for item in version["criteria"]}
    assert weights == {
        "Python backend experience": 60.0,
        "PostgreSQL production experience": 40.0,
        "Docker/container delivery": 100.0,
    }
    by_name = {item["name"]: item for item in version["criteria"]}
    create_payload = {
        "name": "Backend API Development", "description": "API endpoint design", "category": "MUST_HAVE",
        "weight_in_group": 0, "expected_evidence_keywords": ["REST API"],
    }
    assert client.post(f"/v1/criteria/{version_id}/items", headers=headers(seed["hm"]), json=create_payload).status_code == 403
    created = client.post(f"/v1/criteria/{version_id}/items", headers=headers(seed["hr"]), json=create_payload)
    assert created.status_code == 201, created.text
    created_id = created.json()["criterion_id"]
    moved = client.patch(f"/v1/criteria/{version_id}/items/{created_id}", headers=headers(seed["hr"]), json={"category": "NICE_TO_HAVE"})
    assert moved.status_code == 200, moved.text
    with engine.connect() as conn:
        assert conn.execute(text("SELECT category FROM app_private.criteria_items WHERE criterion_id=:id"), {"id": created_id}).scalar_one() == "NICE_TO_HAVE"
    assert client.delete(f"/v1/criteria/{version_id}/items/{created_id}", headers=headers(seed["hr"])).status_code == 200

    python_id = by_name["Python backend experience"]["criterion_id"]
    postgres_id = by_name["PostgreSQL production experience"]["criterion_id"]
    docker_id = by_name["Docker/container delivery"]["criterion_id"]
    assert client.patch(f"/v1/criteria/{version_id}/items/{python_id}", headers=headers(seed["hr"]), json={"weight_in_group": 50}).status_code == 200
    assert client.post(f"/v1/criteria/{version_id}/approve", headers=headers(seed["hr"]), json={"action": "APPROVE"}).status_code == 400
    invalid_bulk = {"items": [
        {"criterion_id": python_id, "weight_in_group": 50},
        {"criterion_id": postgres_id, "weight_in_group": 40},
        {"criterion_id": docker_id, "weight_in_group": 100},
    ]}
    assert client.patch(f"/v1/criteria/{version_id}/items/weights", headers=headers(seed["hr"]), json=invalid_bulk).status_code == 400
    valid_bulk = {"items": [
        {"criterion_id": python_id, "weight_in_group": 60},
        {"criterion_id": postgres_id, "weight_in_group": 40},
        {"criterion_id": docker_id, "weight_in_group": 100},
    ]}
    assert client.patch(f"/v1/criteria/{version_id}/items/weights", headers=headers(seed["hr"]), json=valid_bulk).status_code == 200
    assert client.post(f"/v1/criteria/{version_id}/approve", headers=headers(seed["hr"]), json={"action": "APPROVE"}).status_code == 200
    assert client.post(f"/v1/criteria/{version_id}/approve", headers=headers(seed["hm"]), json={"action": "APPROVE"}).status_code == 200


def test_batch_level_failure_marks_unfinished_documents_for_review(client, seed, tmp_path, monkeypatch):
    from app.core.config import settings
    from app.workers.processor import worker
    monkeypatch.setattr(settings, "LOCAL_STORAGE_PATH", str(tmp_path))
    document = Document(); document.add_paragraph("Candidate experience")
    content = io.BytesIO(); document.save(content)
    with engine.begin() as conn:
        conn.execute(text("UPDATE app_private.criteria_versions SET status='APPROVED' WHERE criteria_version_id=:id"), {"id": seed["cv"]})
    response = client.post(f"/v1/applications/upload-batch/{seed['pos']}", headers=headers(seed["hr"]), files={"files": ("candidate.docx", content.getvalue())})
    assert response.status_code == 202
    op = response.json()["operation_id"]
    def fail(*args):
        raise RuntimeError("Simulated batch failure")
    monkeypatch.setattr(worker, "_process_cv_batch", fail)
    worker._process_pending_operations()
    with engine.connect() as conn:
        assert conn.execute(text("SELECT status FROM app_private.operations WHERE operation_id=:id"), {"id": op}).scalar_one() == "FAILED"
        assert conn.execute(text("SELECT file_processing_status FROM app_private.application_documents")).scalar_one() == "NEEDS_HR_REVIEW"


def test_revoked_roles_and_grants_do_not_bypass_application_permissions(client, seed):
    with engine.begin() as conn:
        conn.execute(text("UPDATE app_private.position_assignments SET revoked_at=NOW() WHERE user_id=:id AND position_id=:pos"), {"id": seed["hr"], "pos": seed["pos"]})
        conn.execute(text("INSERT INTO app_private.position_access_grants(position_id,user_id,permission_code) VALUES (:pos,:id,'VIEW_CV')"), {"id": seed["hr"], "pos": seed["pos"]})
    assert client.get(f"/v1/applications/{seed['app']}", headers=headers(seed["hr"])).status_code == 403
    assert client.patch(f"/v1/applications/{seed['app']}/status", headers=headers(seed["hr"]), json={"new_status": "IN_REVIEW"}).status_code == 403


def test_admin_ai_config_is_runtime_backed_allowlisted_and_stores_only_encrypted_compatible_secrets(client, seed, monkeypatch):
    from cryptography.fernet import Fernet

    from app.core.config import settings
    monkeypatch.setattr(settings, "LLM_API_BASE", "http://127.0.0.1:11434/v1")
    monkeypatch.setattr(settings, "LLM_ALLOWED_API_BASES", ["http://127.0.0.1:11435/v1"])
    monkeypatch.setattr(settings, "LLM_ALLOWED_MODELS", ["approved-model"])
    monkeypatch.setattr(settings, "ALLOW_EXTERNAL_API", False)
    monkeypatch.setattr(settings, "AI_CONFIG_ENCRYPTION_KEY", Fernet.generate_key().decode())
    assert client.get("/v1/admin/ai/active-config", headers=headers(seed["hr"])).status_code == 403
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO app_private.user_role_assignments(user_id,role_code) VALUES (:id,'ADMIN')"), {"id": seed["other"]})
    admin = headers(seed["other"])
    response = client.get("/v1/admin/ai/active-config", headers=admin)
    assert response.status_code == 200 and response.json()["source"] == "environment"
    assert "api_key" not in response.json()["config"]
    payload = {"provider": "local", "model_name": "approved-model", "api_base": "http://127.0.0.1:11435/v1", "temperature_default": .3}
    assert client.post("/v1/admin/ai/config", headers=admin, json={**payload, "api_key": "must-not-be-stored-here"}).status_code == 400
    assert client.post("/v1/admin/ai/config", headers=admin, json={**payload, "unexpected": "value"}).status_code == 422
    assert client.post("/v1/admin/ai/config", headers=admin, json={**payload, "api_base": "http://169.254.169.254/v1"}).status_code == 400
    assert client.post("/v1/admin/ai/config", headers=admin, json={**payload, "api_base": "https://user:password@example.test/v1"}).status_code == 400
    assert client.post("/v1/admin/ai/config", headers=admin, json={**payload, "model_name": "unapproved"}).status_code == 400
    created = client.post("/v1/admin/ai/config", headers=admin, json=payload)
    assert created.status_code == 201, created.text
    config_id = created.json()["config_id"]
    assert client.post(f"/v1/admin/ai/config/{config_id}/enable", headers=admin).status_code == 200
    active = client.get("/v1/admin/ai/active-config", headers=admin).json()
    assert active["source"] == "database" and active["allowed_by_this_process"]
    assert active["config"]["config_id"] == config_id and active["config"]["model_name"] == "approved-model"
    compatible_payload = {"provider": "compatible", "provider_name": "Synthetic Compatible",
                          "model_name": "vendor/custom-model", "api_base": "http://127.0.0.1:11435/v1",
                          "api_key": "provider-key-1234567890", "temperature_default": .2}
    compatible = client.post("/v1/admin/ai/config", headers=admin, json=compatible_payload)
    assert compatible.status_code == 201, compatible.text
    compatible_body = compatible.json()
    compatible_id = compatible_body["config_id"]
    assert compatible_body["provider_name"] == "Synthetic Compatible"
    assert compatible_body["api_key_configured"] is True and compatible_body["api_key_hint"].endswith("7890")
    assert compatible_body["api_key_count"] == 1
    assert "api_key" not in compatible_body and "api_key_ciphertext" not in compatible_body
    listed = client.get("/v1/admin/ai/config", headers=admin).json()
    listed_compatible = next(item for item in listed if item["config_id"] == compatible_id)
    assert "api_key" not in listed_compatible and "api_key_ciphertext" not in listed_compatible
    assert listed_compatible["api_key_configured"] is True
    assert client.post(f"/v1/admin/ai/config/{compatible_id}/enable", headers=admin).status_code == 200
    active = client.get("/v1/admin/ai/active-config", headers=admin).json()
    assert active["config"]["config_id"] == compatible_id
    assert active["config"]["provider_name"] == "Synthetic Compatible"
    assert active["config"]["model_name"] == "vendor/custom-model"
    assert active["config"]["api_key_configured"] is True
    assert "api_key" not in active["config"] and "api_key_ciphertext" not in active["config"]
    with engine.connect() as conn:
        stored = conn.execute(text("SELECT provider_name, api_key_ciphertext, api_key_ciphertexts FROM app_private.ai_configuration_versions WHERE config_id=:id"), {"id": compatible_id}).mappings().one()
    assert stored["provider_name"] == "Synthetic Compatible"
    assert stored["api_key_ciphertext"] is None
    assert len(stored["api_key_ciphertexts"]) == 1
    assert "provider-key-1234567890" not in str(stored["api_key_ciphertexts"])
    from app.api import admin as admin_module
    seen_runtime = {}
    async def fake_connection_test(runtime):
        seen_runtime.update(runtime)
        return {"ok": True, "status_code": 200, "latency_ms": 3,
                "provider_name": runtime.get("provider_name"), "model": runtime.get("model_name"),
                "provider_returned_model": "vendor/custom-model",
                "message": "Kết nối thành công tới nhà cung cấp."}
    monkeypatch.setattr(admin_module.llm_client, "test_provider_connection", fake_connection_test)
    tested = client.post("/v1/admin/ai/test-connection", headers=admin, json=compatible_payload)
    assert tested.status_code == 200, tested.text
    assert tested.json()["ok"] is True and tested.json()["provider_returned_model"] == "vendor/custom-model"
    assert seen_runtime["provider_name"] == "Synthetic Compatible"
    assert seen_runtime["api_key"] == "provider-key-1234567890"
    assert "provider-key-1234567890" not in tested.text
    assert client.post("/v1/admin/ai/test-connection", headers=headers(seed["hr"]), json=compatible_payload).status_code == 403
    with engine.begin() as conn:
        assert conn.execute(text("SELECT COUNT(*) FROM app_private.audit_events WHERE object_id=:id AND object_type='AI_CONFIG'"), {"id": config_id}).scalar_one() == 2
        conn.execute(text("UPDATE app_private.user_role_assignments SET revoked_at=NOW() WHERE user_id=:id AND role_code='ADMIN'"), {"id": seed["other"]})
    assert client.get("/v1/admin/ai/active-config", headers=admin).status_code == 403

def test_jwt_and_account_status_are_enforced(seed, monkeypatch):
    import time

    import jwt

    from app.core.config import settings
    secret = "test-secret-not-used-in-production-" + "x" * 32
    monkeypatch.setattr(settings, "SUPABASE_JWT_SECRET", secret)
    claims = {"sub": seed["hr"], "aud": "authenticated", "email": "test@example.org", "exp": int(time.time()) + 3600}
    token = jwt.encode(claims, secret, algorithm="HS256")
    with TestClient(app) as real_client:
        assert real_client.get("/v1/auth/me").status_code == 401
        for invalid in (
            jwt.encode({k: v for k, v in claims.items() if k != "exp"}, secret, algorithm="HS256"),
            jwt.encode({**claims, "exp": int(time.time()) - 1}, secret, algorithm="HS256"),
            jwt.encode({**claims, "aud": "other"}, secret, algorithm="HS256"),
            jwt.encode(claims, secret, algorithm="HS384"),
        ):
            assert real_client.get("/v1/auth/me", headers={"Authorization": "Bearer " + invalid}).status_code == 401
        assert real_client.get("/v1/auth/me", headers={"Authorization": "Bearer " + token + " extra"}).status_code == 401
        response = real_client.get("/v1/auth/me", headers={"Authorization": "Bearer " + token})
        assert response.status_code == 200 and response.json()["display_name"] == "HR"
        with engine.begin() as conn:
            conn.execute(text("UPDATE app_private.user_profiles SET account_status='SUSPENDED' WHERE user_id=:id"), {"id": seed["hr"]})
        assert real_client.get("/v1/auth/me", headers={"Authorization": "Bearer " + token}).status_code == 403
        monkeypatch.setattr(settings, "SUPABASE_JWT_SECRET", "")
        assert real_client.get("/v1/auth/me", headers={"Authorization": "Bearer " + token}).status_code == 503


def test_revoking_assignment_also_removes_shortlist_access(client, seed):
    route = f"/v1/applications/{seed['app']}/status"
    for state in ("IN_REVIEW", "SHORTLIST"):
        assert client.patch(route, headers=headers(seed["hr"]), json={"new_status": state}).status_code == 200
    payload = {"position_id": seed["pos"], "shared_with_user_id": seed["hm"], "application_ids": [seed["app"]], "allow_cv_view": True}
    share = client.post("/v1/shortlist/share", headers=headers(seed["hr"]), json=payload).json()["share_id"]
    with engine.begin() as conn:
        conn.execute(text("UPDATE app_private.position_assignments SET revoked_at=NOW() WHERE user_id=:id AND position_id=:pos"), {"id": seed["hm"], "pos": seed["pos"]})
    assert client.get(f"/v1/shortlist/{share}", headers=headers(seed["hm"])).status_code == 403
    assert client.get(f"/v1/applications/{seed['app']}", headers=headers(seed["hm"])).status_code == 403
    assert client.get("/v1/shortlist/shared-with-me", headers=headers(seed["hm"])).json() == []
    assert client.get("/v1/dashboard/summary", headers=headers(seed["hm"])).json()["total_applications"] == 0
    with engine.begin() as conn:
        conn.execute(text("UPDATE app_private.position_assignments SET revoked_at=NOW() WHERE user_id=:id AND position_id=:pos"), {"id": seed["hr"], "pos": seed["pos"]})
    assert client.get(f"/v1/shortlist/{share}", headers=headers(seed["hr"])).status_code == 403


def test_position_metrics_and_latest_criteria_follow_application_scope(client, seed):
    route = f"/v1/positions/{seed['pos']}"
    recruiter = client.get(route, headers=headers(seed["hr"]))
    assert recruiter.status_code == 200, recruiter.text
    assert recruiter.json()["total_applications"] == 1
    assert recruiter.json()["new_applications"] == 1
    assert recruiter.json()["criteria_status"] == "DRAFT"
    assert recruiter.json()["criteria_approved"] is False
    manager = client.get(route, headers=headers(seed["hm"]))
    assert manager.status_code == 200 and manager.json()["total_applications"] == 0
    with engine.begin() as conn:
        conn.execute(text("UPDATE app_private.criteria_versions SET status='APPROVED' WHERE criteria_version_id=:id"), {"id": seed["cv"]})
        conn.execute(text("INSERT INTO app_private.criteria_versions (position_id,jd_version_id,version_number,status) VALUES (:pos,:jd,2,'DRAFT')"), {"pos": seed["pos"], "jd": seed["jd"]})
    recruiter = client.get(route, headers=headers(seed["hr"])).json()
    assert recruiter["criteria_approved"] is True and recruiter["criteria_status"] == "DRAFT"
    status_route = f"/v1/applications/{seed['app']}/status"
    for state in ("IN_REVIEW", "SHORTLIST"):
        assert client.patch(status_route, headers=headers(seed["hr"]), json={"new_status": state}).status_code == 200
    share = client.post("/v1/shortlist/share", headers=headers(seed["hr"]), json={
        "position_id": seed["pos"], "shared_with_user_id": seed["hm"],
        "application_ids": [seed["app"]], "allow_cv_view": False,
    })
    assert share.status_code == 201, share.text
    manager = client.get(route, headers=headers(seed["hm"])).json()
    assert manager["total_applications"] == manager["shortlisted"] == 1
    assert client.post(f"/v1/shortlist/{share.json()['share_id']}/revoke", headers=headers(seed["hr"])).status_code == 200
    assert client.get(route, headers=headers(seed["hm"])).json()["total_applications"] == 0


def test_position_scoped_hr_lead_has_hr_access_only_on_assigned_position(client, seed):
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO app_private.position_assignments(position_id,user_id,position_role) VALUES (:pos,:id,'HR_LEAD')"),
                     {"pos": seed["pos"], "id": seed["other"]})
    lead = headers(seed["other"])
    positions = client.get("/v1/positions", headers=lead)
    assert positions.status_code == 200 and [p["position_id"] for p in positions.json()] == [seed["pos"]]
    assert positions.json()[0]["total_applications"] == 1
    assert client.get(f"/v1/applications/{seed['app']}", headers=lead).status_code == 200
    assert client.get(f"/v1/applications/{seed['app2']}", headers=lead).status_code == 403
    assert client.get(f"/v1/dashboard/position/{seed['pos2']}", headers=lead).status_code == 403
    assert client.patch(f"/v1/applications/{seed['app']}/status", headers=lead, json={"new_status": "IN_REVIEW"}).status_code == 200
    assert client.post(f"/v1/criteria/{seed['cv']}/approve", headers=lead, json={"action": "APPROVE"}).json()["status"] == "PENDING_HM_APPROVAL"
    assert client.post(f"/v1/criteria/{seed['cv']}/approve", headers=headers(seed["hm"]), json={"action": "APPROVE"}).json()["status"] == "APPROVED"


def test_rbac_matrix_position_scope_and_admin_surfaces(client, seed):
    """Role/position matrix for the surfaces most likely to leak scope."""
    position_cases = [
        ("hr", [seed["pos"]]),
        ("hm", [seed["pos"]]),
        ("hr2", [seed["pos2"]]),
        ("other", []),
    ]
    for user_key, expected_positions in position_cases:
        response = client.get("/v1/positions", headers=headers(seed[user_key]))
        assert response.status_code == 200, (user_key, response.text)
        assert [row["position_id"] for row in response.json()] == expected_positions

    # Application access follows position assignment/share rules.  Position
    # dashboard is visible to an assigned HM, but application aggregates stay
    # empty until HR shares that application; unassigned users are denied.
    assert client.get(f"/v1/applications/{seed['app']}", headers=headers(seed["hr"])).status_code == 200
    assert client.get(f"/v1/applications/{seed['app2']}", headers=headers(seed["hr"])).status_code == 403
    assert client.get(f"/v1/applications/{seed['app']}", headers=headers(seed["hm"])).status_code == 403
    assert client.get(f"/v1/applications/{seed['app']}", headers=headers(seed["other"])).status_code == 403
    assert client.get(f"/v1/dashboard/position/{seed['pos']}", headers=headers(seed["hr"])).status_code == 200
    manager_dashboard = client.get(f"/v1/dashboard/position/{seed['pos']}", headers=headers(seed["hm"]))
    assert manager_dashboard.status_code == 200, manager_dashboard.text
    assert manager_dashboard.json()["total_applications"] == 0
    assert client.get(f"/v1/dashboard/position/{seed['pos']}", headers=headers(seed["other"])).status_code == 403
    assert client.get(f"/v1/dashboard/position/{seed['pos2']}", headers=headers(seed["hr"])).status_code == 403

    # New semantic/LTR admin surfaces are ADMIN-only.  The unassigned user
    # is promoted only after the non-admin cases have been exercised.
    for route in ("/v1/admin/semantic/health", "/v1/admin/ltr/models", "/v1/admin/worker/health"):
        for user_key in ("hr", "hm", "other"):
            assert client.get(route, headers=headers(seed[user_key])).status_code == 403, (route, user_key)
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO app_private.user_role_assignments(user_id,role_code) VALUES (:id,'ADMIN')"),
                     {"id": seed["other"]})
    semantic = client.get("/v1/admin/semantic/health", headers=headers(seed["other"]))
    assert semantic.status_code == 200, semantic.text
    assert semantic.json()["state"] in {
        "DISABLED", "MISCONFIGURED", "READY_UNVERIFIED", "OPERATIONAL",
        "OPERATIONAL_IN_MEMORY_PGVECTOR_UNAVAILABLE", "DEGRADED_FALLBACK",
    }
    assert client.get("/v1/admin/ltr/models", headers=headers(seed["other"])).status_code == 200


def test_private_schema_and_public_views_are_backend_only_after_migration():
    with engine.connect() as conn:
        for role in ("anon", "authenticated"):
            assert not conn.execute(text("SELECT has_schema_privilege(:role, 'app_private', 'USAGE')"), {"role": role}).scalar_one()
            for relation in ("app_private.applications", "public.applications"):
                for privilege in ("SELECT", "INSERT", "UPDATE", "DELETE"):
                    assert not conn.execute(text("SELECT has_table_privilege(:role, :relation, :privilege)"),
                                            {"role": role, "relation": relation, "privilege": privilege}).scalar_one()
            executable = conn.execute(text("""
                SELECT COUNT(*) FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace
                WHERE n.nspname='app_private' AND has_function_privilege(:role, p.oid, 'EXECUTE')
            """), {"role": role}).scalar_one()
            assert executable == 0
        assert conn.execute(text("SELECT has_schema_privilege('service_role', 'app_private', 'USAGE')")).scalar_one()
        assert conn.execute(text("SELECT has_table_privilege('service_role', 'public.applications', 'SELECT')")).scalar_one()


def test_group_weights_are_approved_immutable_and_drive_worker_score(client, seed, tmp_path, monkeypatch):
    from app.core.config import settings
    from app.workers.processor import llm_client, worker
    monkeypatch.setattr(settings, "LOCAL_STORAGE_PATH", str(tmp_path))
    second_criterion = uid()
    with engine.begin() as conn:
        conn.execute(text("""
            INSERT INTO app_private.criteria_items(criterion_id,criteria_version_id,name,description,category,weight_in_group,display_order)
            VALUES (:id,:cv,'Testing','Testing experience','NICE_TO_HAVE',100,2)
        """), {"id": second_criterion, "cv": seed["cv"]})
    weights_route = f"/v1/criteria/{seed['cv']}/weights"
    weights = {"mandatory_weight_total": 50, "nice_to_have_weight_total": 50}
    assert client.patch(weights_route, headers=headers(seed["hm"]), json=weights).status_code == 403
    assert client.patch(weights_route, headers=headers(seed["hr"]), json={**weights, "nice_to_have_weight_total": 49}).status_code == 422
    assert client.patch(weights_route, headers=headers(seed["hr"]), json={"mandatory_weight_total": 0, "nice_to_have_weight_total": 100}).status_code == 422
    changed = client.patch(weights_route, headers=headers(seed["hr"]), json=weights)
    assert changed.status_code == 200 and changed.json()["mandatory_weight_total"] == 50
    approve = f"/v1/criteria/{seed['cv']}/approve"
    assert client.post(approve, headers=headers(seed["hr"]), json={"action": "APPROVE"}).status_code == 200
    assert client.patch(weights_route, headers=headers(seed["hr"]), json=weights).status_code == 400
    assert client.post(approve, headers=headers(seed["hm"]), json={"action": "APPROVE"}).status_code == 200
    assert client.patch(weights_route, headers=headers(seed["hr"]), json=weights).status_code == 400

    async def extract(**kwargs):
        return {"education": [], "work_history": [], "skills": ["Python"], "certifications": []}
    async def match(**kwargs):
        return {"findings": [
            {"criterion_id": seed["criterion"], "outcome": "STRONG_MATCH", "confidence": .9,
             "confidence_band": "HIGH", "evidence": {"verbatim_quote": "Developed Python systems for five years"}},
            {"criterion_id": second_criterion, "outcome": "MATCH", "confidence": .8,
             "confidence_band": "MEDIUM", "evidence": {"verbatim_quote": "Built reliable automated testing systems"}},
        ]}
    monkeypatch.setattr(llm_client, "extract_candidate_profile", extract)
    monkeypatch.setattr(llm_client, "match_criterion_evidence", match)
    document = Document(); document.add_paragraph("Developed Python systems for five years. Built reliable automated testing systems.")
    content = io.BytesIO(); document.save(content)
    upload = client.post(f"/v1/applications/upload-batch/{seed['pos']}", headers=headers(seed["hr"]), files={"files": ("candidate.docx", content.getvalue())})
    assert upload.status_code == 202, upload.text
    worker._process_pending_operations()
    with engine.connect() as conn:
        assessment = conn.execute(text("""
            SELECT matching_score, evidence_coverage, criteria_version_id FROM app_private.assessment_runs
            WHERE operation_id=:op AND status='COMPLETED'
        """), {"op": upload.json()["operation_id"]}).mappings().one()
        assert float(assessment["matching_score"]) == 90.0
        assert float(assessment["evidence_coverage"]) == 1.0
        assert conn.execute(text("SELECT COUNT(*) FROM app_private.criterion_assessment_results WHERE decision_source='RULE'")).scalar_one() == 2
        assert str(assessment["criteria_version_id"]) == seed["cv"]
        ranking_version = conn.execute(text("SELECT criteria_version_id FROM app_private.ranking_runs WHERE operation_id=:op"), {"op": upload.json()["operation_id"]}).scalar_one()
        assert str(ranking_version) == seed["cv"]
        assert conn.execute(text("SELECT COUNT(*) FROM app_private.audit_events WHERE action_type='UPDATE_CRITERIA_WEIGHTS'")).scalar_one() == 1


@pytest.mark.parametrize("semantic_enabled", [False, True])
def test_assessment_reuse_rule_first_and_fallback_chunks(client, seed, tmp_path, monkeypatch, semantic_enabled):
    import app.workers.processor as processor_module
    from app.core.config import settings
    from app.services.embedding import EmbeddingError
    from app.workers.processor import llm_client, worker
    monkeypatch.setattr(settings, "LOCAL_STORAGE_PATH", str(tmp_path))
    monkeypatch.setattr(settings, "SEMANTIC_RETRIEVAL_ENABLED", False)
    monkeypatch.setattr(settings, "ALLOW_MANAGED_BGE_ROUTING", False)
    state = {"primary_fails": True}
    calls = []
    chain = {"route_set_id": "synthetic-set", "routes": [
        {"config_id": "primary", "config": {"model_name": "test", "top_k": 5, "min_similarity": 0}},
        {"config_id": "backup", "config": {"model_name": "test", "top_k": 5, "min_similarity": 0}}]}
    class Provider:
        model, dimension = "test", 1024
        def __init__(self, name): self.name = name
        async def embed(self, texts, *, kind):
            calls.append((self.name, kind))
            if self.name == 'primary' and kind == 'query' and state['primary_fails']:
                raise EmbeddingError('synthetic')
            return [[1.0, 0.0] + [0.0] * 1022 for _ in texts]
    monkeypatch.setattr(processor_module, 'load_active_bge_chain', lambda db: chain)
    monkeypatch.setattr(processor_module, 'bge_pin_is_current', lambda db, pin: bool(semantic_enabled and pin == chain))
    with engine.begin() as conn:
        conn.execute(text("UPDATE app_private.ai_runtime_controls SET enabled=:enabled WHERE service_type='BGE'"), {"enabled": semantic_enabled})
    monkeypatch.setattr(processor_module, 'provider_for_pinned_route', lambda db, route: Provider(route['config_id']))
    fallback_criterion = uid()
    with engine.begin() as conn:
        conn.execute(text("""
            INSERT INTO app_private.criteria_items(criterion_id,criteria_version_id,name,description,category,weight_in_group,display_order)
            VALUES (:id,:cv,'Rust','Rust experience','NICE_TO_HAVE',100,2)
        """), {"id": fallback_criterion, "cv": seed["cv"]})
    approve = f"/v1/criteria/{seed['cv']}/approve"
    assert client.post(approve, headers=headers(seed["hr"]), json={"action": "APPROVE"}).status_code == 200
    assert client.post(approve, headers=headers(seed["hm"]), json={"action": "APPROVE"}).status_code == 200
    with engine.connect() as conn:
        assert conn.execute(text("SELECT COUNT(*) FROM app_private.criteria_items WHERE criteria_version_id=:id AND requirement_spec IS NOT NULL"), {"id": seed["cv"]}).scalar_one() == 2

    async def extract(**kwargs):
        return {"education": [], "work_history": [], "skills": ["Python"], "certifications": []}
    match_calls = []
    async def match(**kwargs):
        match_calls.append(kwargs)
        chunks = kwargs.get("candidate_chunks") or {}
        chunk_id = None
        entries = chunks.get(fallback_criterion) if isinstance(chunks, dict) else None
        if entries:
            chunk_id = entries[0].get("chunk_id")
        return {"findings": [{"criterion_id": fallback_criterion, "outcome": "UNCLEAR", "confidence": 0,
                              "confidence_band": "LOW", "reasoning": "No Rust evidence in supplied chunks",
                              "evidence": {"verbatim_quote": "", "page_number": None, "chunk_id": chunk_id}}]}
    monkeypatch.setattr(llm_client, "extract_candidate_profile", extract)
    monkeypatch.setattr(llm_client, "match_criterion_evidence", match)

    document = Document()
    document.add_paragraph("WORK EXPERIENCE")
    document.add_paragraph("Developed Python systems for five years.")
    content = io.BytesIO(); document.save(content)
    upload = client.post(f"/v1/applications/upload-batch/{seed['pos']}", headers=headers(seed["hr"]), files={"files": ("candidate.docx", content.getvalue())})
    assert upload.status_code == 202, upload.text
    worker._process_pending_operations()

    assert len(match_calls) == 1
    assert [item["criterion_id"] for item in match_calls[0]["rubric"]] == [fallback_criterion]
    assert fallback_criterion in (match_calls[0].get("candidate_chunks") or {})
    with engine.connect() as conn:
        sources = dict(conn.execute(text("SELECT criterion_id::text, decision_source FROM app_private.criterion_assessment_results")).all())
        assert sources[seed["criterion"]] == "RULE"
        assert sources[fallback_criterion] == "LLM"
        assert conn.execute(text("SELECT COUNT(*) FROM app_private.assessment_runs WHERE status='COMPLETED' AND assessment_fingerprint IS NOT NULL")).scalar_one() == 1

    if semantic_enabled:
        assert ('primary', 'query') in calls and ('backup', 'query') in calls
        with engine.connect() as conn:
            snapshot = conn.execute(text("SELECT provider_model_snapshot FROM app_private.assessment_runs WHERE status='COMPLETED'")).scalar_one()
            assert snapshot['semantic_route']['route_config_id'] == 'backup'
            pinned = conn.execute(text("SELECT ai_config_snapshot FROM app_private.operations WHERE operation_id=:id"), {'id': upload.json()['operation_id']}).scalar_one()
            assert pinned['bge_chain']['route_set_id'] == 'synthetic-set'
    state['primary_fails'] = False
    queued = client.post(f"/v1/assessments/run/{seed['pos']}", headers=headers(seed["hr"]))
    assert queued.status_code == 202
    worker._process_pending_operations()
    assert len(match_calls) == (2 if semantic_enabled else 1)
    with engine.connect() as conn:
        assert conn.execute(text("SELECT COUNT(*) FROM app_private.assessment_runs WHERE status='COMPLETED'")).scalar_one() == (2 if semantic_enabled else 1)
        if semantic_enabled:
            snapshots = conn.execute(text("SELECT provider_model_snapshot FROM app_private.assessment_runs WHERE status='COMPLETED' ORDER BY created_at")).scalars().all()
            assert [s['semantic_route']['route_config_id'] for s in snapshots] == ['backup', 'primary']
    if semantic_enabled:
        with engine.begin() as conn:
            conn.execute(text("UPDATE app_private.operations SET status='PROCESSING' WHERE operation_id=:id"), {'id': queued.json()['operation_id']})
        worker._process_pending_operations()
        assert len(match_calls) == 2  # a recovered operation preserves already-completed assessments


def test_revoked_requester_cannot_read_operation_progress(client, seed):
    op = uid()
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO app_private.operations(operation_id,position_id,capability,requested_by,status) VALUES (:id,:pos,'CV_PROCESSING',:hr,'PROCESSING')"),
                     {"id": op, "pos": seed["pos"], "hr": seed["hr"]})
    assert client.get(f"/v1/operations/{op}", headers=headers(seed["hr"])).status_code == 200
    with engine.begin() as conn:
        conn.execute(text("UPDATE app_private.position_assignments SET revoked_at=NOW() WHERE user_id=:id AND position_id=:pos"),
                     {"id": seed["hr"], "pos": seed["pos"]})
    assert client.get(f"/v1/operations/{op}", headers=headers(seed["hr"])).status_code == 403


def test_empty_assessment_returns_real_completed_operation(client, seed):
    with engine.begin() as conn:
        conn.execute(text("DELETE FROM app_private.applications WHERE application_id=:id"), {"id": seed["app"]})
        conn.execute(text("UPDATE app_private.criteria_versions SET status='APPROVED' WHERE criteria_version_id=:id"), {"id": seed["cv"]})
    result = client.post(f"/v1/assessments/run/{seed['pos']}", headers=headers(seed["hr"]))
    assert result.status_code == 202 and result.json()["status"] == "completed"
    operation = client.get(f"/v1/operations/{result.json()['operation_id']}", headers=headers(seed["hr"]))
    assert operation.status_code == 200 and operation.json()["status"] == "COMPLETED"


def test_user_directory_is_hr_only_or_scoped_to_visible_position(client, seed):
    assert client.get("/v1/users?search=HM", headers=headers(seed["hr"])).status_code == 200
    assert client.get("/v1/users", headers=headers(seed["hm"])).status_code == 403
    scoped = client.get(f"/v1/users?position_id={seed['pos']}", headers=headers(seed["hm"]))
    assert scoped.status_code == 200
    assert {u["user_id"] for u in scoped.json()} == {seed["hm"], seed["hr"]}
    assert client.get(f"/v1/users?position_id={seed['pos2']}", headers=headers(seed["hm"])).status_code == 403


def test_position_status_lifecycle_sets_current_closure_and_audits(client, seed):
    route = f"/v1/positions/{seed['pos']}"
    assert client.patch(route, headers=headers(seed["hm"]), json={"status": "CLOSED"}).status_code == 403
    assert client.patch(route, headers=headers(seed["hr"]), json={"title": "  "}).status_code == 400
    paused = client.patch(route, headers=headers(seed["hr"]), json={"status": "PAUSED", "title": "  New title  "})
    assert paused.status_code == 200 and paused.json()["title"] == "New title" and paused.json()["closed_at"] is None
    closed = client.patch(route, headers=headers(seed["hr"]), json={"status": "CLOSED"})
    assert closed.status_code == 200 and closed.json()["closed_at"] is not None
    reopened = client.patch(route, headers=headers(seed["hr"]), json={"status": "OPEN"})
    assert reopened.status_code == 200 and reopened.json()["closed_at"] is None
    with engine.connect() as conn:
        events = conn.execute(text("SELECT previous_status,new_status FROM app_private.position_status_events WHERE position_id=:id ORDER BY changed_at"), {"id": seed["pos"]}).all()
        assert events == [("OPEN", "PAUSED"), ("PAUSED", "CLOSED"), ("CLOSED", "OPEN")]
        assert conn.execute(text("SELECT COUNT(*) FROM app_private.audit_events WHERE action_type='UPDATE_POSITION' AND position_id=:id"), {"id": seed["pos"]}).scalar_one() == 3


def test_new_rubric_cannot_be_approved_during_active_position_operation(client, seed):
    with engine.begin() as conn:
        conn.execute(text("UPDATE app_private.criteria_versions SET status='APPROVED' WHERE criteria_version_id=:id"), {"id": seed["cv"]})
        next_cv = uid()
        conn.execute(text("INSERT INTO app_private.criteria_versions(criteria_version_id,position_id,jd_version_id,version_number,status) VALUES (:id,:pos,:jd,2,'DRAFT')"),
                     {"id": next_cv, "pos": seed["pos"], "jd": seed["jd"]})
        conn.execute(text("INSERT INTO app_private.criteria_items(criteria_version_id,name,description,category,weight_in_group,display_order) VALUES (:cv,'Skill','Relevant skill','MUST_HAVE',100,1)"), {"cv": next_cv})
    queued = client.post(f"/v1/assessments/run/{seed['pos']}", headers=headers(seed["hr"]))
    assert queued.status_code == 202 and queued.json()["status"] == "pending"
    approve = f"/v1/criteria/{next_cv}/approve"
    assert client.post(approve, headers=headers(seed["hr"]), json={"action": "APPROVE"}).status_code == 200
    blocked = client.post(approve, headers=headers(seed["hm"]), json={"action": "APPROVE"})
    assert blocked.status_code == 409, blocked.text
    with engine.begin() as conn:
        assert conn.execute(text("SELECT status FROM app_private.criteria_versions WHERE criteria_version_id=:id"), {"id": next_cv}).scalar_one() == "PENDING_HM_APPROVAL"
        conn.execute(text("UPDATE app_private.operations SET status='COMPLETED' WHERE operation_id=:id"), {"id": queued.json()["operation_id"]})
    assert client.post(approve, headers=headers(seed["hm"]), json={"action": "APPROVE"}).json()["status"] == "APPROVED"


def test_partial_upload_file_is_cleaned_up_if_write_fails(client, seed, tmp_path, monkeypatch):
    from app.api import applications as applications_api
    from app.core.config import settings
    monkeypatch.setattr(settings, "LOCAL_STORAGE_PATH", str(tmp_path))
    with engine.begin() as conn:
        conn.execute(text("UPDATE app_private.criteria_versions SET status='APPROVED' WHERE criteria_version_id=:id"), {"id": seed["cv"]})
    document = Document(); document.add_paragraph("Some demonstration CV text which is long enough to process")
    content = io.BytesIO(); document.save(content)
    class FailingWriter:
        def __init__(self, path):
            self.path = path
        async def __aenter__(self):
            with open(self.path, "wb") as partial:
                partial.write(b"partial")
            raise OSError("simulated disk write failure")
        async def __aexit__(self, *args):
            return False
    monkeypatch.setattr(applications_api.aiofiles, "open", lambda path, mode: FailingWriter(path))
    with pytest.raises(OSError, match="simulated"):
        client.post(f"/v1/applications/upload-batch/{seed['pos']}", headers=headers(seed["hr"]), files={"files": ("candidate.docx", content.getvalue())})
    assert not [path for path in tmp_path.rglob('*') if path.is_file()]
    with engine.connect() as conn:
        assert conn.execute(text("SELECT COUNT(*) FROM app_private.operations")).scalar_one() == 0
        assert conn.execute(text("SELECT COUNT(*) FROM app_private.applications WHERE position_id=:pos"), {"pos": seed["pos"]}).scalar_one() == 1


def test_another_assigned_recruiter_can_find_and_manage_position_shares(client, seed):
    for state in ("IN_REVIEW", "SHORTLIST"):
        assert client.patch(f"/v1/applications/{seed['app']}/status", headers=headers(seed["hr"]), json={"new_status": state}).status_code == 200
    response = client.post("/v1/shortlist/share", headers=headers(seed["hr"]), json={
        "position_id": seed["pos"], "shared_with_user_id": seed["hm"], "application_ids": [seed["app"]], "allow_cv_view": False,
    })
    assert response.status_code == 201
    share = response.json()["share_id"]
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO app_private.position_assignments(position_id,user_id,position_role) VALUES (:pos,:id,'HR_RECRUITER')"),
                     {"pos": seed["pos"], "id": seed["hr2"]})
    inbox = client.get("/v1/shortlist/shared-with-me", headers=headers(seed["hr2"]))
    assert inbox.status_code == 200 and inbox.json()[0]["share_id"] == share and inbox.json()[0]["direction"] == "sent"
    assert client.post(f"/v1/shortlist/{share}/revoke", headers=headers(seed["hr2"])).status_code == 200
    assert client.get(f"/v1/shortlist/{share}", headers=headers(seed["hm"])).status_code == 403


def test_admin_receives_not_found_for_unknown_position(client, seed):
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO app_private.user_role_assignments(user_id,role_code) VALUES (:id,'ADMIN')"), {"id": seed["hr"]})
    assert client.get(f"/v1/positions/{uid()}", headers=headers(seed["hr"])).status_code == 404


def test_latest_ranking_excludes_candidates_outside_screening_and_old_rubrics(client, seed):
    with engine.begin() as conn:
        conn.execute(text("UPDATE app_private.criteria_versions SET status='APPROVED' WHERE criteria_version_id=:id"), {"id": seed["cv"]})
        ranking = uid()
        conn.execute(text("INSERT INTO app_private.ranking_runs(ranking_run_id,position_id,criteria_version_id,status) VALUES (:id,:pos,:cv,'COMPLETED')"),
                     {"id": ranking, "pos": seed["pos"], "cv": seed["cv"]})
        document, profile, assessment = uid(), uid(), uid()
        conn.execute(text("""INSERT INTO app_private.application_documents(document_id,application_id,bucket,storage_path,original_filename,mime_type,size_bytes,file_processing_status)
            VALUES (:doc,:app,'cv-originals','synthetic','synthetic.docx','application/vnd.openxmlformats-officedocument.wordprocessingml.document',100,'COMPLETED')"""), {'doc': document, 'app': seed['app']})
        conn.execute(text("INSERT INTO app_private.profile_versions(profile_version_id,application_id,source_document_id,version_number,status) VALUES (:id,:app,:doc,1,'COMPLETED')"), {'id': profile, 'app': seed['app'], 'doc': document})
        conn.execute(text("""INSERT INTO app_private.assessment_runs(assessment_id,position_id,application_id,jd_version_id,criteria_version_id,profile_version_id,status,matching_status,evidence_coverage)
            VALUES (:id,:pos,:app,:jd,:cv,:profile,'COMPLETED','MEETS_MANDATORY',1)"""), {'id': assessment, 'pos': seed['pos'], 'app': seed['app'], 'jd': seed['jd'], 'cv': seed['cv'], 'profile': profile})
        conn.execute(text("INSERT INTO app_private.ranking_items(ranking_run_id,position_id,application_id,assessment_id,rank_number,ranking_status,evidence_coverage) VALUES (:run,:pos,:app,:assessment,1,'MEETS_MANDATORY',1)"),
                     {"run": ranking, "pos": seed["pos"], "app": seed["app"], "assessment": assessment})
        conn.execute(text("INSERT INTO app_private.criterion_assessment_results(assessment_id,criterion_id,outcome,score) VALUES (:assessment,:criterion,'MATCH',80)"),
                     {"assessment": assessment, "criterion": seed["criterion"]})
    endpoint = f"/v1/assessments/ranking/latest/{seed['pos']}"
    latest = client.get(endpoint, headers=headers(seed["hr"])).json()
    assert len(latest) == 1
    # The ranking list carries the per-criterion breakdown of the ranked
    # assessment; the seed rubric is one MUST_HAVE item at 100% of a 70%
    # group, so its effective weight is 70% of the whole rubric.
    assert latest[0]["criterion_results"] == [{
        "criterion_id": seed["criterion"], "criterion_name": "Python", "category": "MUST_HAVE",
        "outcome": "MATCH", "score": 80.0, "effective_weight": 70.0, "requires_verification": False,
    }]
    with engine.begin() as conn:
        conn.execute(text("UPDATE app_private.applications SET application_status='INTERVIEW' WHERE application_id=:id"), {"id": seed["app"]})
    assert client.get(endpoint, headers=headers(seed["hr"])).json() == []
    assert len(client.get(f"/v1/applications?position_id={seed['pos']}", headers=headers(seed["hr"])).json()) == 1
    with engine.begin() as conn:
        conn.execute(text("UPDATE app_private.applications SET application_status='NEW' WHERE application_id=:id"), {"id": seed["app"]})
        conn.execute(text("INSERT INTO app_private.criteria_versions(position_id,jd_version_id,version_number,status) VALUES (:pos,:jd,2,'APPROVED')"), {"pos": seed["pos"], "jd": seed["jd"]})
    assert client.get(endpoint, headers=headers(seed["hr"])).json() == []


def test_live_worker_advisory_lock_prevents_concurrent_takeover(seed):
    import threading

    from app.workers.processor import ProcessingWorker
    op = uid()
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO app_private.operations(operation_id,position_id,capability,requested_by,status) VALUES (:id,:pos,'RANKING',:user,'PENDING')"),
                     {"id": op, "pos": seed["pos"], "user": seed["hr"]})
    started, release = threading.Event(), threading.Event()
    first, second = ProcessingWorker(), ProcessingWorker()
    calls = []
    def hold(operation_id, db, **kwargs):
        calls.append("first")
        started.set()
        assert release.wait(10)
    first._generate_ranking = hold
    second._generate_ranking = lambda *args, **kwargs: calls.append("second")
    thread = threading.Thread(target=first._process_pending_operations)
    thread.start()
    try:
        assert started.wait(10)
        second._process_pending_operations()
        assert calls == ["first"]
        with engine.connect() as conn:
            row = conn.execute(text("SELECT status, attempt_count FROM app_private.operations WHERE operation_id=:id"), {"id": op}).mappings().one()
            assert row["status"] == "PROCESSING" and row["attempt_count"] == 1
    finally:
        release.set(); thread.join(10)
    assert not thread.is_alive()
    with engine.connect() as conn:
        assert conn.execute(text("SELECT status FROM app_private.operations WHERE operation_id=:id"), {"id": op}).scalar_one() == "COMPLETED"


def test_process_crash_releases_lock_and_another_worker_recovers(seed):
    import subprocess
    import sys
    from pathlib import Path

    from app.workers.processor import ProcessingWorker
    op = uid()
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO app_private.operations(operation_id,position_id,capability,requested_by,status) VALUES (:id,:pos,'RANKING',:user,'PENDING')"),
                     {"id": op, "pos": seed["pos"], "user": seed["hr"]})
    script = """
import os
from app.workers.processor import ProcessingWorker
worker = ProcessingWorker()
def crash(*args, **kwargs):
    os._exit(71)
worker._generate_ranking = crash
worker._process_pending_operations()
"""
    env = {**os.environ, "DATABASE_URL": os.environ["TEST_DATABASE_URL"], "APP_ENV": "testing",
           "PYTHONPATH": str(Path(__file__).resolve().parents[1])}
    child = subprocess.run([sys.executable, "-c", script], env=env, capture_output=True, text=True, timeout=15)
    assert child.returncode == 71, child.stderr
    with engine.connect() as conn:
        assert conn.execute(text("SELECT status FROM app_private.operations WHERE operation_id=:id"), {"id": op}).scalar_one() == "PROCESSING"
    recovered = []
    worker = ProcessingWorker()
    worker._generate_ranking = lambda operation_id, db, **kwargs: recovered.append(str(operation_id))
    worker._process_pending_operations()
    assert recovered == [op]
    with engine.connect() as conn:
        row = conn.execute(text("SELECT status, attempt_count, recovery_count, heartbeat_at FROM app_private.operations WHERE operation_id=:id"), {"id": op}).mappings().one()
    assert row["status"] == "COMPLETED" and row["attempt_count"] == 2 and row["recovery_count"] == 1 and row["heartbeat_at"]
    with engine.connect() as conn:
        assert conn.execute(text("SELECT COUNT(*) FROM app_private.operation_recovery_events WHERE operation_id=:id"), {"id": op}).scalar_one() == 1


def test_superseded_worker_cannot_commit_after_database_connection_loss(seed):
    import threading

    from app.workers.processor import ProcessingWorker
    op = uid()
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO app_private.operations(operation_id,position_id,capability,requested_by,status) VALUES (:id,:pos,'RANKING',:user,'PENDING')"),
                     {"id": op, "pos": seed["pos"], "user": seed["hr"]})
    old_ready, old_resume, new_ready, new_resume = (threading.Event() for _ in range(4))
    pids, errors = [], []
    first, second = ProcessingWorker(), ProcessingWorker()
    def stale(operation_id, db, **kwargs):
        pids.append(db.execute(text("SELECT pg_backend_pid()")).scalar_one())
        old_ready.set(); assert old_resume.wait(10)
        db.execute(text("UPDATE app_private.operations SET error_message='STALE WRITE' WHERE operation_id=:id"), {"id": op})
        db.commit()
    def recovered(operation_id, db, **kwargs):
        new_ready.set(); assert new_resume.wait(10)
    first._generate_ranking, second._generate_ranking = stale, recovered
    def invoke(worker):
        try: worker._process_pending_operations()
        except Exception as exc: errors.append(exc)
    old_thread = threading.Thread(target=invoke, args=(first,)); old_thread.start()
    new_thread = None
    try:
        assert old_ready.wait(10)
        with engine.begin() as conn:
            assert conn.execute(text("SELECT pg_terminate_backend(:pid)"), {"pid": pids[0]}).scalar_one()
        new_thread = threading.Thread(target=invoke, args=(second,)); new_thread.start()
        assert new_ready.wait(10)
        old_resume.set(); old_thread.join(10)
        assert not old_thread.is_alive() and not errors
        with engine.connect() as conn:
            row = conn.execute(text("SELECT status,error_message,recovery_count FROM app_private.operations WHERE operation_id=:id"), {"id": op}).mappings().one()
            assert row["status"] == "PROCESSING" and row["error_message"] is None and row["recovery_count"] == 1
    finally:
        old_resume.set(); new_resume.set(); old_thread.join(10)
        if new_thread: new_thread.join(10)
    assert not errors
    with engine.connect() as conn:
        assert conn.execute(text("SELECT status FROM app_private.operations WHERE operation_id=:id"), {"id": op}).scalar_one() == "COMPLETED"


def test_recovery_resumes_processing_document_and_reconciles_batch(client, seed, tmp_path, monkeypatch):
    from app.core.config import settings
    from app.workers.processor import ProcessingWorker, llm_client
    monkeypatch.setattr(settings, "LOCAL_STORAGE_PATH", str(tmp_path))
    async def extract(cv_text, candidate_identifier):
        return {"candidate_identifier": candidate_identifier, "total_years_experience": 2,
                "education": [], "work_history": [], "skills": ["Python"], "certifications": [],
                "languages": [{"name": "English", "level": "Professional"}],
                "projects": [{"name": "Synthetic Search", "description": "Python services"}]}
    async def match(cv_text, candidate_profile, rubric, candidate_identifier, rubric_version):
        return {"findings": [{"criterion_id": rubric[0]["criterion_id"], "outcome": "MATCH", "confidence": .9,
                              "confidence_band": "HIGH", "reasoning": "Evidence provided",
                              "evidence": {"verbatim_quote": "Built Python services for two years", "page_number": None}}]}
    monkeypatch.setattr(llm_client, "extract_candidate_profile", extract)
    monkeypatch.setattr(llm_client, "match_criterion_evidence", match)
    with engine.begin() as conn:
        conn.execute(text("UPDATE app_private.criteria_versions SET status='APPROVED' WHERE criteria_version_id=:id"), {"id": seed["cv"]})
    doc = Document(); doc.add_paragraph("Built Python services for two years and developed several reliable applications.")
    content = io.BytesIO(); doc.save(content)
    response = client.post(f"/v1/applications/upload-batch/{seed['pos']}", headers=headers(seed["hr"]),
                           files=[("files", ("synthetic.docx", content.getvalue(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document"))])
    assert response.status_code == 202, response.text
    op = response.json()["operation_id"]
    worker = ProcessingWorker(); original = worker._read_file_content
    worker._read_file_content = lambda doc: (_ for _ in ()).throw(SystemExit("simulated hard interruption"))
    with pytest.raises(SystemExit):
        worker._process_pending_operations()
    with engine.connect() as conn:
        assert conn.execute(text("SELECT file_processing_status FROM app_private.application_documents")).scalar_one() == "PROCESSING"
    worker._read_file_content = original
    worker._process_pending_operations()
    with engine.connect() as conn:
        row = conn.execute(text("SELECT status,attempt_count,recovery_count FROM app_private.operations WHERE operation_id=:id"), {"id": op}).mappings().one()
        batch = conn.execute(text("SELECT processed_files,failed_files FROM app_private.cv_batches WHERE operation_id=:id"), {"id": op}).mappings().one()
        assert row["status"] == "COMPLETED" and row["attempt_count"] == 2 and row["recovery_count"] == 1
        assert batch["processed_files"] == 1 and batch["failed_files"] == 0
        assert conn.execute(text("SELECT COUNT(*) FROM app_private.assessment_runs WHERE operation_id=:id AND status='COMPLETED'"), {"id": op}).scalar_one() == 1
        assert conn.execute(text("SELECT COUNT(*) FROM app_private.ranking_runs WHERE operation_id=:id"), {"id": op}).scalar_one() == 1
        assert set(conn.execute(text("SELECT fact_type FROM app_private.profile_facts WHERE fact_type IN ('LANGUAGE','PROJECT')")).scalars()) == {'LANGUAGE', 'PROJECT'}


def test_reprocess_failed_cv_sanitizes_profile_page_and_recovers(client, seed, tmp_path, monkeypatch):
    from app.core.config import settings
    from app.workers.processor import ProcessingWorker, llm_client
    monkeypatch.setattr(settings, "LOCAL_STORAGE_PATH", str(tmp_path))

    async def extract(cv_text, candidate_identifier):
        return {"candidate_identifier": candidate_identifier, "total_years_experience": 2,
                "education": [], "work_history": [{"role": "Backend Engineer", "page_number": "Page 1"}],
                "skills": ["Python"], "certifications": [], "languages": [], "projects": []}
    async def match(**kwargs):
        return {"findings": [{"criterion_id": kwargs["rubric"][0]["criterion_id"], "outcome": "MATCH",
                              "confidence": .9, "confidence_band": "HIGH", "reasoning": "Evidence provided",
                              "evidence": {"verbatim_quote": "Built Python services for two years", "page_number": None}}]}
    monkeypatch.setattr(llm_client, "extract_candidate_profile", extract)
    monkeypatch.setattr(llm_client, "match_criterion_evidence", match)

    document = Document(); document.add_paragraph("Built Python services for two years and developed several reliable applications.")
    content = io.BytesIO(); document.save(content)
    storage_path = f"{seed['pos']}/{seed['app']}/retry.docx"
    file_path = tmp_path / "cv-originals" / storage_path
    file_path.parent.mkdir(parents=True)
    file_path.write_bytes(content.getvalue())
    with engine.begin() as conn:
        conn.execute(text("UPDATE app_private.criteria_versions SET status='APPROVED' WHERE criteria_version_id=:id"), {"id": seed["cv"]})
        conn.execute(text("""
            INSERT INTO app_private.application_documents
                (application_id, bucket, storage_path, original_filename, mime_type, size_bytes,
                 file_processing_status, processing_error)
            VALUES (:app, 'cv-originals', :path, 'retry.docx',
                    'application/vnd.openxmlformats-officedocument.wordprocessingml.document', :size,
                    'NEEDS_HR_REVIEW', 'Synthetic failure')
        """), {"app": seed["app"], "path": storage_path, "size": len(content.getvalue())})

    route = f"/v1/applications/{seed['app']}/reprocess"
    assert client.post(route, headers=headers(seed["hm"])).status_code == 403
    response = client.post(route, headers=headers(seed["hr"]))
    assert response.status_code == 202, response.text
    operation_id = response.json()["operation_id"]
    assert client.post(route, headers=headers(seed["hr"])).status_code == 409

    ProcessingWorker()._process_pending_operations()
    with engine.connect() as conn:
        assert conn.execute(text("SELECT status FROM app_private.operations WHERE operation_id=:id"), {"id": operation_id}).scalar_one() == "COMPLETED"
        document_row = conn.execute(text("""
            SELECT d.file_processing_status, r.status AS run_status, r.error_code
            FROM app_private.application_documents d
            JOIN app_private.document_processing_runs r ON r.document_id = d.document_id
            WHERE d.application_id = :app ORDER BY r.created_at DESC LIMIT 1
        """), {"app": seed["app"]}).mappings().one()
        assert document_row["file_processing_status"] == "COMPLETED"
        assert document_row["run_status"] == "COMPLETED" and document_row["error_code"] is None
        fact = conn.execute(text("""
            SELECT pf.source_page_number, pf.fact_value ->> 'page_number' AS fact_page
            FROM app_private.profile_facts pf
            JOIN app_private.profile_versions pv ON pv.profile_version_id = pf.profile_version_id
            WHERE pv.application_id = :app AND pf.fact_type = 'WORK_EXPERIENCE'
        """), {"app": seed["app"]}).mappings().one()
        assert fact["source_page_number"] is None and fact["fact_page"] is None
        assert conn.execute(text("SELECT COUNT(*) FROM app_private.assessment_runs WHERE application_id=:app AND status='COMPLETED'"), {"app": seed["app"]}).scalar_one() == 1
        assert conn.execute(text("SELECT COUNT(*) FROM app_private.audit_events WHERE action_type='REPROCESS_CV_DOCUMENT' AND object_id=:app"), {"app": seed["app"]}).scalar_one() == 1


def test_worker_health_is_admin_only_and_reports_stale_work(client, seed):
    op = uid()
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO app_private.user_role_assignments(user_id,role_code) VALUES (:id,'ADMIN')"), {"id": seed["other"]})
        conn.execute(text("""INSERT INTO app_private.operations(operation_id,position_id,capability,requested_by,status,attempt_started_at,heartbeat_at)
            VALUES (:id,:pos,'RANKING',:hr,'PROCESSING',NOW()-INTERVAL '31 minutes',NOW()-INTERVAL '3 minutes')"""),
                     {"id": op, "pos": seed["pos"], "hr": seed["hr"]})
    assert client.get('/v1/admin/worker/health', headers=headers(seed['hr'])).status_code == 403
    response = client.get('/v1/admin/worker/health', headers=headers(seed['other']))
    assert response.status_code == 200, response.text
    assert response.json()['processing'] == 1 and response.json()['stale_heartbeat'] == 1 and response.json()['long_running'] == 1
    with engine.begin() as conn:
        # Counts reflect individual events, not the cumulative count on an
        # operation or the timestamp of its most recent attempt.
        conn.execute(text("UPDATE app_private.operations SET recovery_count=9 WHERE operation_id=:id"), {"id": op})
        conn.execute(text("""INSERT INTO app_private.operation_recovery_events(operation_id,recovered_at)
            VALUES (:id,NOW()-INTERVAL '25 hours'), (:id,NOW()-INTERVAL '2 hours'), (:id,NOW()-INTERVAL '1 hour')"""), {"id": op})
    response = client.get('/v1/admin/worker/health', headers=headers(seed['other']))
    assert response.status_code == 200 and response.json()['recoveries_24h'] == 2


def test_ai_runtime_changes_actual_request_and_worker_recovery_keeps_pinned_config(client, seed, monkeypatch):
    import asyncio

    from app.core.config import settings
    from app.services.ai_config import runtime_context
    from app.services.llm_client import LLMClient
    from app.workers.processor import ProcessingWorker
    monkeypatch.setattr(settings, 'LLM_API_BASE', 'http://127.0.0.1:11434/v1')
    monkeypatch.setattr(settings, 'LLM_ALLOWED_API_BASES', ['http://127.0.0.1:11435/v1'])
    monkeypatch.setattr(settings, 'LLM_ALLOWED_MODELS', ['model-a', 'model-b'])
    monkeypatch.setattr(settings, 'ALLOW_EXTERNAL_API', False)
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO app_private.user_role_assignments(user_id,role_code) VALUES (:id,'ADMIN')"), {'id': seed['other']})
    admin = headers(seed['other'])
    def create_and_enable(model, base, temperature):
        res = client.post('/v1/admin/ai/config', headers=admin, json={'provider': 'local', 'model_name': model, 'api_base': base, 'temperature_default': temperature})
        assert res.status_code == 201, res.text
        cid = res.json()['config_id']
        assert client.post(f'/v1/admin/ai/config/{cid}/enable', headers=admin).status_code == 200
        return cid
    first = create_and_enable('model-a', settings.LLM_API_BASE, .2)
    captured = []
    class Reply:
        def raise_for_status(self): pass
        def json(self): return {'choices': [{'message': {'content': '{"ok":true}'}}]}
    class Transport:
        def __init__(self, **kwargs): pass
        async def __aenter__(self): return self
        async def __aexit__(self, *args): pass
        async def post(self, url, **kwargs): captured.append((url, kwargs['json'])); return Reply()
    monkeypatch.setattr('app.services.llm_client.httpx.AsyncClient', Transport)
    assert asyncio.run(LLMClient()._call_llm('system', 'synthetic')) == {'ok': True}
    assert captured[-1][0] == 'http://127.0.0.1:11434/v1/chat/completions'
    assert captured[-1][1]['model'] == 'model-a' and captured[-1][1]['temperature'] == .2
    op = uid()
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO app_private.operations(operation_id,position_id,capability,requested_by,status) VALUES (:id,:pos,'RANKING',:user,'PENDING')"),
                     {'id': op, 'pos': seed['pos'], 'user': seed['hr']})
    worker = ProcessingWorker(); seen = []
    def die(operation_id, db, **kwargs):
        seen.append(runtime_context.get()['config_id'])
        raise SystemExit('simulated interruption')
    worker._generate_ranking = die
    with pytest.raises(SystemExit): worker._process_pending_operations()
    second = create_and_enable('model-b', 'http://127.0.0.1:11435/v1', .4)
    assert asyncio.run(LLMClient()._call_llm('system', 'synthetic')) == {'ok': True}
    assert captured[-1][1]['model'] == 'model-b' and captured[-1][1]['temperature'] == .4
    worker._generate_ranking = lambda operation_id, db, **kwargs: seen.append(runtime_context.get()['config_id'])
    worker._process_pending_operations()
    assert seen == [first, first] and second != first
    with engine.connect() as conn:
        row = conn.execute(text('SELECT ai_config_id, ai_config_snapshot, recovery_count FROM app_private.operations WHERE operation_id=:id'), {'id': op}).mappings().one()
    assert str(row['ai_config_id']) == first and row['ai_config_snapshot']['model_name'] == 'model-a' and row['recovery_count'] == 1


def test_concurrent_ai_activation_leaves_exactly_one_active(client, seed, monkeypatch):
    from concurrent.futures import ThreadPoolExecutor

    from app.core.config import settings
    monkeypatch.setattr(settings, 'LLM_API_BASE', 'http://127.0.0.1:11434/v1')
    monkeypatch.setattr(settings, 'LLM_ALLOWED_MODELS', ['model-a', 'model-b'])
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO app_private.user_role_assignments(user_id,role_code) VALUES (:id,'ADMIN')"), {'id': seed['other']})
    admin = headers(seed['other'])
    ids = []
    for model in ('model-a', 'model-b'):
        response = client.post('/v1/admin/ai/config', headers=admin, json={'provider': 'local', 'model_name': model, 'api_base': settings.LLM_API_BASE})
        assert response.status_code == 201, response.text
        ids.append(response.json()['config_id'])
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda cid: client.post(f'/v1/admin/ai/config/{cid}/enable', headers=admin), ids))
    assert [result.status_code for result in results] == [200, 200]
    with engine.connect() as conn:
        assert conn.execute(text("SELECT COUNT(*) FROM app_private.ai_configuration_versions WHERE status='ACTIVE'")).scalar_one() == 1


def test_jd_versioning_is_immutable_scoped_and_invalidates_stale_approval(client, seed):
    base = f"/v1/positions/{seed['pos']}/jd-versions"
    body = {'content_text': 'Synthetic updated role description with Python experience.', 'language_code': 'en', 'expected_jd_version_id': seed['jd']}
    assert client.get(base, headers=headers(seed['other'])).status_code == 403
    assert client.get(base, headers=headers(seed['hm'])).status_code == 200
    assert client.post(base, headers=headers(seed['hm']), json=body).status_code == 403
    assert client.post(f"/v1/criteria/{seed['cv']}/approve", headers=headers(seed['hr']), json={'action': 'APPROVE'}).status_code == 200
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO app_private.operations(position_id,capability,status,requested_by) VALUES (:pos,'RANKING','PENDING',:hr)"), {'pos': seed['pos'], 'hr': seed['hr']})
    assert client.post(base, headers=headers(seed['hr']), json=body).status_code == 409
    with engine.begin() as conn:
        conn.execute(text("UPDATE app_private.operations SET status='COMPLETED' WHERE position_id=:pos"), {'pos': seed['pos']})
    created = client.post(base, headers=headers(seed['hr']), json=body)
    assert created.status_code == 201, created.text
    assert created.json()['version_number'] == 2
    assert client.post(base, headers=headers(seed['hr']), json=body).status_code == 409
    assert client.post(f"/v1/criteria/{seed['cv']}/approve", headers=headers(seed['hm']), json={'action': 'APPROVE'}).status_code == 409
    versions = client.get(base, headers=headers(seed['hr'])).json()
    assert [item['version_number'] for item in versions] == [2, 1] and versions[1]['content_text'] == 'JD'
    with engine.begin() as conn:
        conn.execute(text("UPDATE app_private.criteria_versions SET status='APPROVED' WHERE criteria_version_id=:id"), {'id': seed['cv']})
    assert client.get(f"/v1/criteria/position/{seed['pos']}/approved", headers=headers(seed['hr'])).json() is None
    assert client.get(f"/v1/positions/{seed['pos']}", headers=headers(seed['hr'])).json()['criteria_approved'] is False
    assert client.post(f"/v1/assessments/run/{seed['pos']}", headers=headers(seed['hr'])).status_code == 400


def test_jd_changed_during_ai_generation_does_not_save_stale_draft(client, seed, monkeypatch):
    from app.api.criteria import llm_client
    async def generate(**kwargs):
        with engine.begin() as conn:
            conn.execute(text("INSERT INTO app_private.jd_versions(position_id,version_number,content_text,created_by) VALUES (:pos,2,'new synthetic JD',:hr)"), {'pos': seed['pos'], 'hr': seed['hr']})
        return {'criteria': [{'name': 'Python', 'description': 'Python skills', 'category': 'MUST_HAVE', 'weight': 100, 'expected_evidence_keywords': []}]}
    monkeypatch.setattr(llm_client, 'extract_criteria_from_jd', generate)
    response = client.post(f"/v1/criteria/generate/{seed['pos']}", headers=headers(seed['hr']))
    assert response.status_code == 409
    with engine.connect() as conn:
        assert conn.execute(text('SELECT COUNT(*) FROM app_private.criteria_versions WHERE position_id=:pos'), {'pos': seed['pos']}).scalar_one() == 1


def test_hr_private_notes_do_not_leak_to_hm_or_admin_without_hr_role(client, seed):
    base = f"/v1/applications/{seed['app']}"
    for state in ('IN_REVIEW', 'SHORTLIST'):
        assert client.patch(base + '/status', headers=headers(seed['hr']), json={'new_status': state}).status_code == 200
    share = client.post('/v1/shortlist/share', headers=headers(seed['hr']), json={
        'position_id': seed['pos'], 'shared_with_user_id': seed['hm'], 'application_ids': [seed['app']], 'allow_cv_view': True})
    assert share.status_code == 201
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO app_private.user_role_assignments(user_id,role_code) VALUES (:id,'ADMIN')"), {'id': seed['other']})
    assert client.get(base, headers=headers(seed['hr'])).json()['can_manage_hr_notes'] is True
    assert client.get(base, headers=headers(seed['hm'])).json()['can_manage_hr_notes'] is False
    assert client.get(base, headers=headers(seed['other'])).json()['can_manage_hr_notes'] is False
    note = client.post(base + '/private-notes', headers=headers(seed['hr']), json={'content': 'Synthetic HR-only internal note'})
    assert note.status_code == 201, note.text
    assert client.get(base + '/private-notes', headers=headers(seed['hr'])).json()[0]['content'] == 'Synthetic HR-only internal note'
    for forbidden in ('hm', 'other', 'hr2'):
        assert client.get(base + '/private-notes', headers=headers(seed[forbidden])).status_code == 403
        assert client.post(base + '/private-notes', headers=headers(seed[forbidden]), json={'content': 'forbidden'}).status_code == 403
    assert 'Synthetic HR-only internal note' not in str(client.get(f"/v1/shortlist/{share.json()['share_id']}", headers=headers(seed['hm'])).json())
    assert 'Synthetic HR-only internal note' not in str(client.get(base, headers=headers(seed['hm'])).json())
    with engine.begin() as conn:
        assert not conn.execute(text("SELECT has_table_privilege('authenticated', 'app_private.application_private_notes', 'SELECT')")).scalar_one()
        assert conn.execute(text("SELECT to_regclass('public.application_private_notes') IS NULL")).scalar_one()
        conn.execute(text("UPDATE app_private.position_assignments SET revoked_at=NOW() WHERE position_id=:pos AND user_id=:id AND position_role='HR_RECRUITER'"), {'pos': seed['pos'], 'id': seed['hr']})
    assert client.get(base + '/private-notes', headers=headers(seed['hr'])).status_code == 403


def test_profile_versions_reject_races_and_hide_stale_results_until_reassessment(client, seed, tmp_path, monkeypatch):
    from app.core.config import settings
    from app.workers.processor import ProcessingWorker, llm_client
    monkeypatch.setattr(settings, 'LOCAL_STORAGE_PATH', str(tmp_path))
    async def extract(cv_text, candidate_identifier):
        return {'candidate_identifier': candidate_identifier, 'total_years_experience': 2,
                'education': [], 'work_history': [], 'skills': ['Python'], 'certifications': []}
    captured_profiles = []
    async def match(cv_text, candidate_profile, rubric, candidate_identifier, rubric_version):
        captured_profiles.append(candidate_profile)
        return {'findings': [{'criterion_id': rubric[0]['criterion_id'], 'outcome': 'MATCH', 'confidence': .9,
                              'confidence_band': 'HIGH', 'reasoning': 'Evidence provided',
                              'evidence': {'verbatim_quote': 'Built Python services for two years', 'page_number': None}}]}
    monkeypatch.setattr(llm_client, 'extract_candidate_profile', extract)
    monkeypatch.setattr(llm_client, 'match_criterion_evidence', match)
    with engine.begin() as conn:
        conn.execute(text("UPDATE app_private.criteria_versions SET status='APPROVED' WHERE criteria_version_id=:id"), {'id': seed['cv']})
    doc = Document(); doc.add_paragraph('Built Python services for two years and developed several reliable applications.')
    content = io.BytesIO(); doc.save(content)
    uploaded = client.post(f"/v1/applications/upload-batch/{seed['pos']}", headers=headers(seed['hr']),
                           files=[('files', ('synthetic.docx', content.getvalue(), 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'))])
    assert uploaded.status_code == 202
    op = uploaded.json()['operation_id']; worker = ProcessingWorker(); worker._process_pending_operations()
    with engine.connect() as conn:
        app_id = str(conn.execute(text('SELECT application_id FROM app_private.cv_batch_items WHERE batch_id=(SELECT batch_id FROM app_private.cv_batches WHERE operation_id=:op)'), {'op': op}).scalar_one())
    base = f'/v1/applications/{app_id}'
    old_assessment = client.get(base, headers=headers(seed['hr'])).json()['latest_assessment']['assessment_id']
    for state in ('IN_REVIEW', 'SHORTLIST'):
        assert client.patch(base + '/status', headers=headers(seed['hr']), json={'new_status': state}).status_code == 200
    share = client.post('/v1/shortlist/share', headers=headers(seed['hr']), json={'position_id': seed['pos'],
        'shared_with_user_id': seed['hm'], 'application_ids': [app_id], 'allow_cv_view': True}).json()['share_id']
    before = client.get(base + '/profile', headers=headers(seed['hr'])).json()
    assert before['version_number'] == 1
    note_text = 'Synthetic private note never in model profile'
    assert client.post(base + '/private-notes', headers=headers(seed['hr']), json={'content': note_text}).status_code == 201
    body = {'expected_profile_version_id': before['profile_version_id'], 'display_name': 'Synthetic Candidate',
            'email': 'person@example.test', 'phone': None,
            'facts': [{'fact_type': 'SKILL', 'fact_value': {'name': 'Python'}, 'source_page_number': None},
                      {'fact_type': 'PROJECT', 'fact_value': {'description': 'Built Python services'}}]}
    assert client.put(base + '/profile', headers=headers(seed['hm']), json=body).status_code == 403
    changed = client.put(base + '/profile', headers=headers(seed['hr']), json=body)
    assert changed.status_code == 200, changed.text
    assert changed.json()['version_number'] == 2 and changed.json()['identity']['display_name'] == 'Synthetic Candidate'
    assert client.put(base + '/profile', headers=headers(seed['hr']), json=body).status_code == 409
    assert client.get(base, headers=headers(seed['hr'])).json()['latest_assessment'] is None
    assert client.get(f"/v1/assessments/ranking/latest/{seed['pos']}", headers=headers(seed['hr'])).json() == []
    shared = client.get(f'/v1/shortlist/{share}', headers=headers(seed['hm'])).json()
    assert shared['applications'][0]['matching_status'] is None
    assert client.get(f"/v1/dashboard/position/{seed['pos']}", headers=headers(seed['hr'])).json()['assessments_completed'] == 0
    queued = client.post(f"/v1/assessments/run/{seed['pos']}", headers=headers(seed['hr']))
    assert queued.status_code == 202
    body['expected_profile_version_id'] = changed.json()['profile_version_id']
    assert client.put(base + '/profile', headers=headers(seed['hr']), json=body).status_code == 409
    worker._process_pending_operations()
    latest = client.get(base, headers=headers(seed['hr'])).json()['latest_assessment']
    assert latest and latest['assessment_id'] != old_assessment
    assert client.get(f"/v1/assessments/ranking/latest/{seed['pos']}", headers=headers(seed['hr'])).json()[0]['application_id'] == app_id
    assert note_text not in str(captured_profiles)
    # An existing share is a historical snapshot, so HR must re-share it to
    # include the newly computed assessment rather than silently changing it.
    assert client.get(f'/v1/shortlist/{share}', headers=headers(seed['hm'])).json()['applications'][0]['matching_status'] is None
    assert client.get(base, headers=headers(seed['hm'])).json()['latest_assessment'] is None
    assert client.get(f"/v1/assessments/{latest['assessment_id']}", headers=headers(seed['hm'])).status_code == 403
    assert client.get(f"/v1/assessments/{old_assessment}", headers=headers(seed['hm'])).status_code == 403
    new_share = client.post('/v1/shortlist/share', headers=headers(seed['hr']), json={'position_id': seed['pos'],
        'shared_with_user_id': seed['hm'], 'application_ids': [app_id], 'allow_cv_view': False})
    assert new_share.status_code == 201
    hm_detail = client.get(base, headers=headers(seed['hm'])).json()
    assert hm_detail['latest_assessment']['assessment_id'] == latest['assessment_id']
    assert hm_detail['can_view_cv'] is True  # original active share still permits the CV
    assert hm_detail['can_view_assessment_evidence'] is False
    assert hm_detail['latest_assessment']['criterion_results'] == []  # new snapshot is summary-only
    assert client.get(f"/v1/assessments/{latest['assessment_id']}", headers=headers(seed['hm'])).status_code == 403
    cv_share = client.post('/v1/shortlist/share', headers=headers(seed['hr']), json={'position_id': seed['pos'],
        'shared_with_user_id': seed['hm'], 'application_ids': [app_id], 'allow_cv_view': True})
    assert cv_share.status_code == 201
    cv_detail = client.get(base, headers=headers(seed['hm'])).json()
    assert cv_detail['can_view_assessment_evidence'] is True and cv_detail['latest_assessment']['criterion_results']
    assert client.get(f"/v1/assessments/{latest['assessment_id']}", headers=headers(seed['hm'])).status_code == 200


def test_worker_scans_past_a_full_page_of_live_locks(seed):
    from app.workers.processor import ProcessingWorker
    with engine.begin() as conn:
        # Synthetic pre-existing jobs; the first 100 have live session locks.
        conn.execute(text("""INSERT INTO app_private.operations(position_id, capability, requested_by, status, created_at)
            SELECT :pos, 'RANKING', :user, 'PROCESSING', NOW() - INTERVAL '5 minutes' + n * INTERVAL '1 millisecond'
            FROM generate_series(1, 100) n"""), {"pos": seed["pos"], "user": seed["hr"]})
        pending = conn.execute(text("""INSERT INTO app_private.operations(position_id, capability, requested_by, status)
            VALUES (:pos, 'RANKING', :user, 'PENDING') RETURNING operation_id"""),
            {"pos": seed["pos"], "user": seed["hr"]}).scalar_one()
    locked = engine.connect()
    try:
        ids = locked.execute(text("SELECT operation_id FROM app_private.operations WHERE status='PROCESSING' ORDER BY created_at, operation_id")).scalars().all()
        for job_id in ids:
            locked.execute(text("SELECT pg_advisory_lock(hashtextextended(:id, 418630021))"), {"id": str(job_id)})
        locked.commit()
        worker = ProcessingWorker()
        done = []
        worker._generate_ranking = lambda job_id, db, **kwargs: done.append(str(job_id))
        worker._process_pending_operations()  # full page is held by another session
        assert done == []
        worker._process_pending_operations()  # continues after that page
        assert done == [str(pending)]
    finally:
        locked.execute(text("SELECT pg_advisory_unlock_all()")); locked.commit(); locked.close()


def test_ai_config_writes_recheck_active_admin_inside_transaction(client, seed, monkeypatch):
    from app.core.config import settings
    monkeypatch.setattr(settings, 'LLM_API_BASE', 'http://127.0.0.1:11434/v1')
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO app_private.user_role_assignments(user_id,role_code) VALUES (:user,'ADMIN')"), {'user': seed['other']})
    body = {'provider': 'local', 'model_name': settings.LLM_MODEL_NAME, 'api_base': settings.LLM_API_BASE}
    created = client.post('/v1/admin/ai/config', headers=headers(seed['other']), json=body)
    assert created.status_code == 201
    with engine.begin() as conn:
        conn.execute(text("UPDATE app_private.user_profiles SET account_status='INACTIVE' WHERE user_id=:user"), {'user': seed['other']})
    # The test identity override bypasses the normal auth dependency, so these
    # assertions specifically exercise the transactional write recheck.
    assert client.post('/v1/admin/ai/config', headers=headers(seed['other']), json=body).status_code == 403
    assert client.post(f"/v1/admin/ai/config/{created.json()['config_id']}/enable", headers=headers(seed['other'])).status_code == 403


def test_retention_workflow_purges_candidate_and_audit_chain_is_append_only(client, seed, tmp_path, monkeypatch):
    from app.core.config import settings
    from app.services.retention import application_opaque_id

    monkeypatch.setattr(settings, "LOCAL_STORAGE_PATH", str(tmp_path))
    app_id, position_id = seed["app"], seed["pos"]
    opaque_id = application_opaque_id(app_id)
    storage_path = f"{position_id}/{app_id}/synthetic.docx"
    original_file = tmp_path / "cv-originals" / storage_path
    original_file.parent.mkdir(parents=True)
    original_file.write_bytes(b"synthetic cv")

    with engine.begin() as conn:
        conn.execute(text("""
            UPDATE app_private.positions
            SET status = 'CLOSED', closed_at = NOW() - INTERVAL '13 months'
            WHERE position_id = :position_id
        """), {"position_id": position_id})
        document_id = conn.execute(text("""
            INSERT INTO app_private.application_documents
                (application_id, bucket, storage_path, original_filename, mime_type, size_bytes, file_processing_status)
            VALUES (:app_id, 'cv-originals', :storage_path, 'Candidate Synthetic.docx',
                    'application/vnd.openxmlformats-officedocument.wordprocessingml.document', 12, 'COMPLETED')
            RETURNING document_id
        """), {"app_id": app_id, "storage_path": storage_path}).scalar_one()
        extracted_path = f"{app_id}/{document_id}/attempt-1/extracted.txt"
        extracted_file = tmp_path / "cv-extracted-text" / extracted_path
        extracted_file.parent.mkdir(parents=True)
        extracted_file.write_text("Synthetic extracted CV", encoding="utf-8")
        (extracted_file.parent / "pages.json").write_text("[]", encoding="utf-8")
        conn.execute(text("""
            INSERT INTO app_private.document_processing_runs
                (document_id, extraction_type, processor_version, status, extracted_text_storage_path)
            VALUES (:document_id, 'DOCX', 'test', 'COMPLETED', :extracted_path)
        """), {"document_id": document_id, "extracted_path": extracted_path})
        profile_id = conn.execute(text("""
            INSERT INTO app_private.profile_versions
                (application_id, source_document_id, version_number, extraction_config, status)
            VALUES (:app_id, :document_id, 1, '{}'::jsonb, 'COMPLETED')
            RETURNING profile_version_id
        """), {"app_id": app_id, "document_id": document_id}).scalar_one()
        conn.execute(text("""
            INSERT INTO app_private.profile_facts (profile_version_id, fact_type, fact_value)
            VALUES (:profile_id, 'SKILL', '{"name":"Python"}'::jsonb)
        """), {"profile_id": profile_id})
        assessment_id = conn.execute(text("""
            INSERT INTO app_private.assessment_runs
                (position_id, application_id, jd_version_id, criteria_version_id, profile_version_id,
                 policy_version, status, matching_status, matching_score, evidence_coverage)
            VALUES (:position_id, :app_id, :jd, :cv, :profile_id, 'v1.0', 'COMPLETED',
                    'MEETS_MANDATORY', 100, 1)
            RETURNING assessment_id
        """), {"position_id": position_id, "app_id": app_id, "jd": seed["jd"],
               "cv": seed["cv"], "profile_id": profile_id}).scalar_one()
        result_id = conn.execute(text("""
            INSERT INTO app_private.criterion_assessment_results
                (assessment_id, criterion_id, outcome, score, confidence, confidence_band)
            VALUES (:assessment_id, :criterion, 'STRONG_MATCH', 100, 0.90, 'HIGH')
            RETURNING result_id
        """), {"assessment_id": assessment_id, "criterion": seed["criterion"]}).scalar_one()
        conn.execute(text("""
            INSERT INTO app_private.evidence_items
                (criterion_result_id, source_document_id, verbatim_quote, verification_status)
            VALUES (:result_id, :document_id, 'Synthetic evidence', 'VERIFIED')
        """), {"result_id": result_id, "document_id": document_id})
        ranking_id = conn.execute(text("""
            INSERT INTO app_private.ranking_runs (position_id, criteria_version_id, status)
            VALUES (:position_id, :cv, 'COMPLETED') RETURNING ranking_run_id
        """), {"position_id": position_id, "cv": seed["cv"]}).scalar_one()
        ranking_item_id = conn.execute(text("""
            INSERT INTO app_private.ranking_items
                (ranking_run_id, position_id, application_id, assessment_id, rank_number)
            VALUES (:ranking_id, :position_id, :app_id, :assessment_id, 1)
            RETURNING ranking_item_id
        """), {"ranking_id": ranking_id, "position_id": position_id, "app_id": app_id,
               "assessment_id": assessment_id}).scalar_one()
        share_id = conn.execute(text("""
            INSERT INTO app_private.shortlist_shares (position_id, created_by, shared_with, allow_cv_view)
            VALUES (:position_id, :hr, :hm, TRUE) RETURNING share_id
        """), {"position_id": position_id, "hr": seed["hr"], "hm": seed["hm"]}).scalar_one()
        conn.execute(text("""
            INSERT INTO app_private.shortlist_share_items
                (share_id, position_id, application_id, assessment_id, ranking_item_id)
            VALUES (:share_id, :position_id, :app_id, :assessment_id, :ranking_item_id)
        """), {"share_id": share_id, "position_id": position_id, "app_id": app_id,
               "assessment_id": assessment_id, "ranking_item_id": ranking_item_id})
        conn.execute(text("""
            INSERT INTO app_private.shortlist_feedback (share_id, application_id, feedback_from, content)
            VALUES (:share_id, :app_id, :hm, 'Synthetic feedback')
        """), {"share_id": share_id, "app_id": app_id, "hm": seed["hm"]})
        vector_literal = "[" + ",".join(["0"] * 1024) + "]"
        conn.execute(text("""
            INSERT INTO app_private.cv_chunk_embeddings
                (application_id, document_id, chunk_id, chunk_text_sha256, char_start, char_end,
                 embedding, embedding_model, embedding_dimension, index_version)
            VALUES (:app_id, :document_id, 'chunk-1', :sha, 0, 10,
                    CAST(:embedding AS vector), 'synthetic', 1024, 'test-v1')
        """), {"app_id": app_id, "document_id": document_id, "sha": "a" * 64,
               "embedding": vector_literal})
        conn.execute(text("""
            INSERT INTO app_private.application_private_notes (application_id, created_by, content)
            VALUES (:app_id, :hr, 'Synthetic HR note')
        """), {"app_id": app_id, "hr": seed["hr"]})
        operation_id = conn.execute(text("""
            INSERT INTO app_private.operations (position_id, capability, requested_by, status)
            VALUES (:position_id, 'CV_PROCESSING', :hr, 'COMPLETED') RETURNING operation_id
        """), {"position_id": position_id, "hr": seed["hr"]}).scalar_one()
        batch_id = conn.execute(text("""
            INSERT INTO app_private.cv_batches (position_id, uploaded_by, operation_id, status, total_files, total_size_bytes)
            VALUES (:position_id, :hr, :operation_id, 'COMPLETED', 1, 12) RETURNING batch_id
        """), {"position_id": position_id, "hr": seed["hr"], "operation_id": operation_id}).scalar_one()
        conn.execute(text("""
            INSERT INTO app_private.cv_batch_items
                (batch_id, original_filename, size_bytes, validation_result, application_id)
            VALUES (:batch_id, 'Candidate Synthetic.docx', 12, 'ACCEPTED', :app_id)
        """), {"batch_id": batch_id, "app_id": app_id})

    generated = client.post(f"/v1/retention/positions/{position_id}/cases/generate", headers=headers(seed["hr"]))
    assert generated.status_code == 200, generated.text
    assert generated.json()["created_count"] == 1
    case = generated.json()["cases"][0]
    case_id = case["retention_case_id"]
    assert case["application_opaque_id"] == opaque_id and case["is_due"] is True
    assert client.get(f"/v1/retention/positions/{position_id}/cases", headers=headers(seed["hm"])).status_code == 403
    assert client.post(f"/v1/retention/cases/{case_id}/confirm", headers=headers(seed["hr"]), json={}).status_code == 403

    with engine.begin() as conn:
        conn.execute(text("""
            INSERT INTO app_private.position_access_grants (position_id, user_id, permission_code)
            VALUES (:position_id, :user_id, 'CONFIRM_DELETION')
        """), {"position_id": position_id, "user_id": seed["hr"]})
    confirmed = client.post(f"/v1/retention/cases/{case_id}/confirm", headers=headers(seed["hr"]), json={"reason": " Synthetic approval "})
    assert confirmed.status_code == 200, confirmed.text
    assert confirmed.json()["status"] == "SCHEDULED_FOR_DELETION"
    assert client.post(f"/v1/retention/cases/{case_id}/execute", headers=headers(seed["hm"])).status_code == 403

    executed = client.post(f"/v1/retention/cases/{case_id}/execute", headers=headers(seed["hr"]))
    assert executed.status_code == 200, executed.text
    summary = executed.json()["result_summary"]
    assert executed.json()["status"] == "DELETED"
    assert summary["documents"] == summary["assessment_runs"] == summary["cv_chunk_embeddings"] == 1
    assert summary["storage_objects_deleted"] == 3
    assert not original_file.exists() and not extracted_file.exists()

    with engine.connect() as conn:
        for table in ("applications", "application_documents", "profile_versions", "assessment_runs",
                      "cv_chunk_embeddings", "application_private_notes", "shortlist_feedback"):
            column = "application_id"
            assert conn.execute(text(f"SELECT COUNT(*) FROM app_private.{table} WHERE {column} = :app_id"),
                                {"app_id": app_id}).scalar_one() == 0, table
        case_row = conn.execute(text("""
            SELECT status, application_id, application_opaque_id FROM app_private.application_retention_cases
            WHERE retention_case_id = :case_id
        """), {"case_id": case_id}).mappings().one()
        assert case_row["status"] == "DELETED" and case_row["application_id"] is None
        assert case_row["application_opaque_id"] == opaque_id
        job = conn.execute(text("""
            SELECT status, files_deleted, data_deleted, result_summary::text AS summary
            FROM app_private.deletion_jobs WHERE retention_case_id = :case_id
            ORDER BY created_at DESC LIMIT 1
        """), {"case_id": case_id}).mappings().one()
        assert job["status"] == "COMPLETED" and job["files_deleted"] and job["data_deleted"]
        assert "Candidate" not in job["summary"] and "Synthetic evidence" not in job["summary"]
        event = conn.execute(text("""
            SELECT result, completed_at FROM app_private.deletion_events
            WHERE application_opaque_id = :opaque_id ORDER BY confirmed_at DESC LIMIT 1
        """), {"opaque_id": opaque_id}).mappings().one()
        assert event["result"] == "COMPLETED" and event["completed_at"] is not None
        batch_item = conn.execute(text("""
            SELECT application_id, original_filename FROM app_private.cv_batch_items
            WHERE batch_id = :batch_id
        """), {"batch_id": batch_id}).mappings().one()
        assert batch_item["application_id"] is None and batch_item["original_filename"] == "[DELETED]"
        audit_rows = conn.execute(text("""
            SELECT event_hash, previous_event_hash FROM app_private.audit_events
            WHERE object_id = :case_id AND object_type = 'RETENTION_CASE' ORDER BY chain_sequence
        """), {"case_id": case_id}).mappings().all()
        assert len(audit_rows) >= 3 and all(row["event_hash"] for row in audit_rows)

    assert client.get("/v1/admin/audit/verify", headers=headers(seed["hr"])).status_code == 403
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO app_private.user_role_assignments(user_id,role_code) VALUES (:id,'ADMIN')"),
                     {"id": seed["other"]})
    verified = client.get("/v1/admin/audit/verify", headers=headers(seed["other"]))
    assert verified.status_code == 200, verified.text
    assert verified.json()["valid"] is True and verified.json()["checked_events"] >= len(audit_rows)

    # Trigger bảo vệ audit_events ném lỗi ở tầng DB -> phải là DBAPIError,
    # không phải Exception chung (bắt chung sẽ bỏ qua cả lỗi gõ sai cột).
    from sqlalchemy.exc import DBAPIError

    with pytest.raises(DBAPIError):
        with engine.begin() as conn:
            conn.execute(text("UPDATE app_private.audit_events SET outcome = 'TAMPERED' WHERE object_id = :case_id"),
                         {"case_id": case_id})

    # The append-only trigger is intentionally bypassed here as a database
    # operator could; verification must still detect that the stored row no
    # longer matches its hash chain instead of trusting the row silently.
    with engine.begin() as conn:
        conn.execute(text("ALTER TABLE app_private.audit_events DISABLE TRIGGER audit_events_append_only"))
        conn.execute(text("""
            UPDATE app_private.audit_events
            SET metadata = jsonb_set(COALESCE(metadata, '{}'::jsonb), '{tampered}', 'true'::jsonb)
            WHERE object_id = :case_id AND chain_sequence IS NOT NULL
        """), {"case_id": case_id})
        conn.execute(text("ALTER TABLE app_private.audit_events ENABLE TRIGGER audit_events_append_only"))
    tampered = client.get("/v1/admin/audit/verify", headers=headers(seed["other"]))
    assert tampered.status_code == 200 and tampered.json()["valid"] is False
    assert tampered.json()["broken_events"] >= 1


def test_audit_chain_restarts_after_fixture_clears_audit_events(seed):
    """Chuỗi hash phải bắt đầu lại ở 1 sau khi fixture xoá `audit_events`.

    `TRUNCATE app_private.positions CASCADE` xoá `audit_events` (nó có FK tới
    `positions`) nhưng để nguyên sequence `app_private.audit_event_chain_seq`:
    sequence này thuộc bảng bị xoá qua CASCADE, không phải bảng được truncate
    trực tiếp, nên PostgreSQL không đặt lại nó. Trigger `set_audit_event_hash`
    luôn dùng `nextval`, nên lần chạy thứ hai trên cùng DB thấy event đầu tiên
    mang `chain_sequence` nối tiếp lần trước — đo được 2998 → 3748 qua hai lần
    chạy đầy đủ. Chỉ lộ ra khi chạy hai lần liền trên cùng DB, không lộ khi mỗi
    lần dựng DB mới.

    Bất biến này là của nghiệp vụ, không phải của test: luồng purge
    (`app/services/test_data_purge.py`) chủ động đưa chuỗi mới về số nhỏ như vậy.

    Không khẳng định `chain_sequence == 1` được: cột này có DEFAULT
    `nextval(...)` *và* trigger cũng gọi `nextval(...)`, nên một lần INSERT tiêu
    hai số (đã ghim ở `test_test_data_purge.py`). Vì thế event đầu của chuỗi mới
    là 2 khi DEFAULT còn, là 1 khi luồng purge đã gỡ DEFAULT. Cái phải đúng
    trong cả hai trường hợp là sequence đã được đặt lại — nếu không nó sẽ là
    3748 như đo được, chứ không phải 1 hay 2.
    """
    with engine.begin() as conn:
        sequence = conn.execute(text(
            "SELECT last_value, is_called FROM app_private.audit_event_chain_seq"
        )).mappings().one()
        probe = conn.execute(text("""
            INSERT INTO app_private.audit_events (action_type, object_type, object_id, position_id, outcome)
            VALUES ('CHAIN_RESET_PROBE', 'POSITION', :pos, :pos, 'SUCCESS')
            RETURNING chain_sequence, previous_event_hash
        """), {"pos": seed["pos"]}).mappings().one()
    assert (sequence["last_value"], sequence["is_called"]) == (1, False), (
        "sequence app_private.audit_event_chain_seq không được đặt lại cùng lúc với "
        f"audit_events (last_value={sequence['last_value']}) — lần chạy sau sẽ nối tiếp chuỗi cũ"
    )
    assert probe["chain_sequence"] <= 2, f"chuỗi mới phải bắt đầu ở số nhỏ, đang là {probe['chain_sequence']}"
    assert probe["previous_event_hash"] is None


def test_retention_case_cannot_be_confirmed_before_due_date(client, seed):
    with engine.begin() as conn:
        conn.execute(text("""
            UPDATE app_private.positions
            SET status = 'CLOSED', closed_at = NOW() - INTERVAL '1 month'
            WHERE position_id = :position_id
        """), {"position_id": seed["pos"]})
        conn.execute(text("""
            INSERT INTO app_private.position_access_grants (position_id, user_id, permission_code)
            VALUES (:position_id, :user_id, 'CONFIRM_DELETION')
        """), {"position_id": seed["pos"], "user_id": seed["hr"]})

    generated = client.post(f"/v1/retention/positions/{seed['pos']}/cases/generate", headers=headers(seed["hr"]))
    assert generated.status_code == 200, generated.text
    assert generated.json()["created_count"] == 0 and generated.json()["cases"] == []

    # Generation intentionally skips applications that are not due yet.  A
    # future-dated case inserted by another operator path must still be refused
    # at confirmation time as a defence-in-depth check.
    case_id = uid()
    with engine.begin() as conn:
        conn.execute(text("""
            INSERT INTO app_private.application_retention_cases
                (retention_case_id, application_id, position_id, application_opaque_id,
                 policy_version, position_closed_at, due_date, status)
            VALUES (:case_id, :app_id, :position_id, repeat('a', 64), 'v1.0-12month',
                    NOW() - INTERVAL '1 month', NOW() + INTERVAL '11 months', 'PENDING')
        """), {"case_id": case_id, "app_id": seed["app"], "position_id": seed["pos"]})
    response = client.post(f"/v1/retention/cases/{case_id}/confirm", headers=headers(seed["hr"]),
                           json={"reason": "Too early"})
    assert response.status_code == 422


def test_retention_execute_does_not_delete_database_records_when_storage_fails(client, seed):
    with engine.begin() as conn:
        conn.execute(text("""
            UPDATE app_private.positions
            SET status = 'CLOSED', closed_at = NOW() - INTERVAL '13 months'
            WHERE position_id = :position_id
        """), {"position_id": seed["pos"]})
        conn.execute(text("""
            INSERT INTO app_private.application_documents
                (application_id, bucket, storage_path, original_filename, mime_type, size_bytes, file_processing_status)
            VALUES (:app_id, 'cv-originals', '../outside.docx', 'Synthetic.docx',
                    'application/vnd.openxmlformats-officedocument.wordprocessingml.document', 12, 'COMPLETED')
        """), {"app_id": seed["app"]})
        conn.execute(text("""
            INSERT INTO app_private.position_access_grants (position_id, user_id, permission_code)
            VALUES (:position_id, :user_id, 'CONFIRM_DELETION')
            ON CONFLICT DO NOTHING
        """), {"position_id": seed["pos"], "user_id": seed["hr"]})

    generated = client.post(f"/v1/retention/positions/{seed['pos']}/cases/generate", headers=headers(seed["hr"]))
    assert generated.status_code == 200, generated.text
    case_id = generated.json()["cases"][0]["retention_case_id"]
    confirmed = client.post(f"/v1/retention/cases/{case_id}/confirm", headers=headers(seed["hr"]),
                            json={"reason": "Storage failure fixture"})
    assert confirmed.status_code == 200, confirmed.text

    failed = client.post(f"/v1/retention/cases/{case_id}/execute", headers=headers(seed["hr"]))
    assert failed.status_code == 500
    with engine.connect() as conn:
        assert conn.execute(text("SELECT COUNT(*) FROM app_private.applications WHERE application_id = :id"),
                            {"id": seed["app"]}).scalar_one() == 1
        assert conn.execute(text("SELECT COUNT(*) FROM app_private.application_documents WHERE application_id = :id"),
                            {"id": seed["app"]}).scalar_one() == 1
        assert conn.execute(text("SELECT status FROM app_private.application_retention_cases WHERE retention_case_id = :id"),
                            {"id": case_id}).scalar_one() == "SCHEDULED_FOR_DELETION"
        job = conn.execute(text("""
            SELECT status, error FROM app_private.deletion_jobs
            WHERE retention_case_id = :id ORDER BY created_at DESC LIMIT 1
        """), {"id": case_id}).mappings().one()
        assert job["status"] == "PROCESSING" and "outside.docx" not in (job["error"] or "")
        assert (job["error"] or "").startswith("RECOVERY_REQUIRED:")


def test_cancelled_retention_case_can_be_regenerated_without_duplicating_open_cases(client, seed):
    with engine.begin() as conn:
        conn.execute(text("""
            UPDATE app_private.positions
            SET status = 'CLOSED', closed_at = NOW() - INTERVAL '13 months'
            WHERE position_id = :position_id
        """), {"position_id": seed["pos"]})
        conn.execute(text("""
            INSERT INTO app_private.position_access_grants (position_id, user_id, permission_code)
            VALUES (:position_id, :user_id, 'CONFIRM_DELETION')
            ON CONFLICT DO NOTHING
        """), {"position_id": seed["pos"], "user_id": seed["hr"]})

    generated = client.post(f"/v1/retention/positions/{seed['pos']}/cases/generate", headers=headers(seed["hr"]))
    assert generated.status_code == 200, generated.text
    first_case_id = generated.json()["cases"][0]["retention_case_id"]

    duplicate = client.post(f"/v1/retention/positions/{seed['pos']}/cases/generate", headers=headers(seed["hr"]))
    assert duplicate.status_code == 200 and duplicate.json()["created_count"] == 0

    cancelled = client.post(f"/v1/retention/cases/{first_case_id}/cancel", headers=headers(seed["hr"]), json={})
    assert cancelled.status_code == 200, cancelled.text
    assert cancelled.json()["status"] == "CANCELLED"

    regenerated = client.post(f"/v1/retention/positions/{seed['pos']}/cases/generate", headers=headers(seed["hr"]))
    assert regenerated.status_code == 200, regenerated.text
    assert regenerated.json()["created_count"] == 1
    assert regenerated.json()["cases"][0]["retention_case_id"] != first_case_id
    listed = client.get(f"/v1/retention/positions/{seed['pos']}/cases", headers=headers(seed["hr"]))
    assert listed.status_code == 200
    assert sorted(case["status"] for case in listed.json()) == ["CANCELLED", "PENDING"]


def _due_retention_case(client, seed, confirm=False):
    with engine.begin() as conn:
        conn.execute(text("UPDATE app_private.positions SET status='CLOSED', closed_at=NOW()-INTERVAL '13 months' WHERE position_id=:id"), {"id": seed["pos"]})
        conn.execute(text("INSERT INTO app_private.position_access_grants(position_id,user_id,permission_code) VALUES (:pos,:user,'CONFIRM_DELETION') ON CONFLICT DO NOTHING"), {"pos": seed["pos"], "user": seed["hr"]})
    response = client.post(f"/v1/retention/positions/{seed['pos']}/cases/generate", headers=headers(seed["hr"]))
    assert response.status_code == 200, response.text
    case = response.json()["cases"][0]["retention_case_id"]
    if confirm:
        response = client.post(f"/v1/retention/cases/{case}/confirm", headers=headers(seed["hr"]), json={})
        assert response.status_code == 200, response.text
    return case


@pytest.mark.parametrize("action", ["confirm", "execute"])
@pytest.mark.parametrize("change", ["reopened", "reclosed"])
def test_retention_rejects_changed_closure_before_storage(client, seed, monkeypatch, action, change):
    from app.services import retention
    case = _due_retention_case(client, seed, confirm=action == "execute")
    reopened = client.patch(f"/v1/positions/{seed['pos']}", headers=headers(seed["hr"]), json={"status": "OPEN"})
    assert reopened.status_code == 200, reopened.text
    if change == "reclosed":
        closed = client.patch(f"/v1/positions/{seed['pos']}", headers=headers(seed["hr"]), json={"status": "CLOSED"})
        assert closed.status_code == 200, closed.text
    calls = []
    monkeypatch.setattr(retention, "delete_storage_objects", lambda *args: calls.append(args))
    result = client.post(f"/v1/retention/cases/{case}/{action}", headers=headers(seed["hr"]), json={})
    assert result.status_code == 409, result.text
    assert not calls
    with engine.connect() as conn:
        assert conn.execute(text("SELECT COUNT(*) FROM app_private.applications WHERE application_id=:id"), {"id": seed["app"]}).scalar_one() == 1


@pytest.mark.parametrize("field", ["feedback", "note"])
def test_retention_blocks_shared_text_without_deleting_other_candidates(client, seed, monkeypatch, field):
    from app.services import retention
    other_app = uid()
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO app_private.applications(application_id, position_id, created_by) VALUES (:id,:pos,:hr)"), {"id": other_app, "pos": seed["pos"], "hr": seed["hr"]})
        share = conn.execute(text("INSERT INTO app_private.shortlist_shares(position_id,created_by,shared_with,note) VALUES (:pos,:hr,:hm,:note) RETURNING share_id"), {"pos": seed["pos"], "hr": seed["hr"], "hm": seed["hm"], "note": "shared note" if field == "note" else None}).scalar_one()
        for app_id in (seed["app"], other_app):
            conn.execute(text("INSERT INTO app_private.shortlist_share_items(share_id,position_id,application_id) VALUES (:share,:pos,:app)"), {"share": share, "pos": seed["pos"], "app": app_id})
        if field == "feedback":
            conn.execute(text("INSERT INTO app_private.shortlist_feedback(share_id,application_id,feedback_from,content) VALUES (:share,NULL,:hm,'shared feedback')"), {"share": share, "hm": seed["hm"]})
    case = _due_retention_case(client, seed, confirm=True)
    calls = []
    monkeypatch.setattr(retention, "delete_storage_objects", lambda *args: calls.append(args))
    response = client.post(f"/v1/retention/cases/{case}/execute", headers=headers(seed["hr"]))
    assert response.status_code == 409, response.text
    assert not calls
    with engine.connect() as conn:
        assert conn.execute(text("SELECT COUNT(*) FROM app_private.shortlist_share_items WHERE share_id=:id"), {"id": share}).scalar_one() == 2
        assert conn.execute(text("SELECT COUNT(*) FROM app_private.applications WHERE application_id IN (:a,:b)"), {"a": seed["app"], "b": other_app}).scalar_one() == 2
        if field == "feedback":
            assert conn.execute(text("SELECT COUNT(*) FROM app_private.shortlist_feedback WHERE share_id=:id AND application_id IS NULL"), {"id": share}).scalar_one() == 1


def test_retention_locks_reopen_cancel_and_feedback_during_storage(client, seed, monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Event

    from sqlalchemy.exc import DBAPIError

    from app.services import retention
    with engine.begin() as conn:
        share = conn.execute(text("INSERT INTO app_private.shortlist_shares(position_id,created_by,shared_with) VALUES (:pos,:hr,:hm) RETURNING share_id"), {"pos": seed["pos"], "hr": seed["hr"], "hm": seed["hm"]}).scalar_one()
        conn.execute(text("INSERT INTO app_private.shortlist_share_items(share_id,position_id,application_id) VALUES (:share,:pos,:app)"), {"share": share, "pos": seed["pos"], "app": seed["app"]})
    case = _due_retention_case(client, seed, confirm=True)
    entered, release = Event(), Event()
    def delete(*_):
        entered.set()
        assert release.wait(10)
        return {"storage_objects_deleted": 0, "storage_objects_missing": 0}
    monkeypatch.setattr(retention, "delete_storage_objects", delete)
    with ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(retention.execute_retention_case, case_id=case, actor_user_id=seed["hr"])
        try:
            assert entered.wait(10)
            for sql, params in [
                ("UPDATE app_private.positions SET status='OPEN',closed_at=NULL WHERE position_id=:id", {"id": seed["pos"]}),
                ("UPDATE app_private.application_retention_cases SET status='CANCELLED' WHERE retention_case_id=:id", {"id": case}),
                ("SELECT share_id FROM app_private.shortlist_shares WHERE share_id=:id FOR UPDATE", {"id": share}),
            ]:
                with pytest.raises(DBAPIError), engine.begin() as conn:
                    conn.execute(text("SET LOCAL lock_timeout='200ms'"))
                    conn.execute(text(sql), params)
        finally:
            release.set()
        assert future.result(timeout=10)["status"] == "DELETED"


def test_duplicate_signal_read_is_hr_only_and_position_scoped(client, seed):
    second = uid()
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO app_private.applications(application_id,position_id,created_by) VALUES (:id,:pos,:hr)"), {"id": second, "pos": seed["pos"], "hr": seed["hr"]})
        for one, two in ((seed["app"], second), (seed["app"], seed["app2"])):
            conn.execute(text("INSERT INTO app_private.duplicate_signals(position_id,application_id_1,application_id_2,signal_type,confidence) VALUES (:pos,:one,:two,'EMAIL_MATCH',0.98)"), {"pos": seed["pos"], "one": one, "two": two})
    url = f"/v1/positions/{seed['pos']}/duplicate-signals"
    response = client.get(url, headers=headers(seed["hr"]))
    assert response.status_code == 200, response.text
    assert len(response.json()) == 1
    assert {response.json()[0]["application_id_1"], response.json()[0]["application_id_2"]} == {seed["app"], second}
    for user in ("hm", "other", "hr2"):
        assert client.get(url, headers=headers(seed[user])).status_code == 403
    with engine.begin() as conn:
        conn.execute(text("UPDATE app_private.position_assignments SET revoked_at=NOW() WHERE position_id=:pos AND user_id=:hr"), {"pos": seed["pos"], "hr": seed["hr"]})
    assert client.get(url, headers=headers(seed["hr"])).status_code == 403


def test_retention_recovery_after_partial_storage_failure(client, seed, monkeypatch, tmp_path):
    from app.core.config import settings
    from app.services import retention
    monkeypatch.setattr(settings, "STORAGE_BACKEND", "local")
    monkeypatch.setattr(settings, "LOCAL_STORAGE_PATH", str(tmp_path))
    case = _due_retention_case(client, seed, confirm=True)
    original = tmp_path / "cv-originals" / "case" / "sample.pdf"
    original.parent.mkdir(parents=True)
    original.write_bytes(b"synthetic")
    with engine.begin() as conn:
        conn.execute(text("""INSERT INTO app_private.application_documents
            (application_id,bucket,storage_path,original_filename,mime_type,size_bytes,file_processing_status)
            VALUES (:app,'cv-originals','case/sample.pdf','sample.pdf','application/pdf',9,'COMPLETED')"""), {"app": seed["app"]})
    real_delete = retention.delete_storage_objects
    def partial(*args):
        real_delete(*args)
        raise retention.RetentionError("simulated storage failure", 502)
    monkeypatch.setattr(retention, "delete_storage_objects", partial)
    result = client.post(f"/v1/retention/cases/{case}/execute", headers=headers(seed["hr"]))
    assert result.status_code == 502, result.text
    assert not original.exists()
    listing = client.get(f"/v1/retention/positions/{seed['pos']}/cases", headers=headers(seed["hr"]))
    assert listing.json()[0]["execution_status"] == "PROCESSING"
    assert client.patch(f"/v1/positions/{seed['pos']}", headers=headers(seed["hr"]), json={"status":"OPEN"}).status_code == 409
    assert client.post(f"/v1/retention/cases/{case}/cancel", headers=headers(seed["hr"]), json={}).status_code == 409
    assert client.post(f"/v1/retention/cases/{case}/execute", headers=headers(seed["hr"])).status_code == 409
    url = f"/v1/retention/cases/{case}/recover"
    assert client.post(url, headers=headers(seed["hr"]), json={}).status_code == 422
    assert client.post(url, headers=headers(seed["hm"]), json={"confirmation":"EXECUTOR_STOPPED_AND_STORAGE_SETTLED"}).status_code == 403
    monkeypatch.setattr(retention, "delete_storage_objects", real_delete)
    recovered = client.post(url, headers=headers(seed["hr"]), json={"confirmation":"EXECUTOR_STOPPED_AND_STORAGE_SETTLED"})
    assert recovered.status_code == 200, recovered.text
    assert recovered.json()["status"] == "DELETED"
    assert recovered.json()["result_summary"]["storage_objects_missing"] == 1
    assert client.patch(f"/v1/positions/{seed['pos']}", headers=headers(seed["hr"]), json={"status":"OPEN"}).status_code == 200
    with engine.connect() as conn:
        assert conn.execute(text("SELECT COUNT(*) FROM app_private.audit_events WHERE action_type='RECOVER_RETENTION_DELETION' AND object_id=:id"), {"id": case}).scalar_one() == 1


def test_retention_connection_loss_keeps_fence(client, seed, monkeypatch):
    from app.services import retention
    case = _due_retention_case(client, seed, confirm=True)
    def kill_database_connection(*_):
        with engine.begin() as conn:
            pids = conn.execute(text("""SELECT pid FROM pg_stat_activity WHERE datname=current_database()
                AND pid <> pg_backend_pid() AND state='idle in transaction'
                AND query LIKE '%SELECT pr.extracted_text_storage_path%'""")).scalars().all()
            assert len(pids) == 1
            conn.execute(text("SELECT pg_terminate_backend(:pid)"), {"pid": pids[0]})
        return {"storage_objects_deleted": 0, "storage_objects_missing": 0}
    monkeypatch.setattr(retention, "delete_storage_objects", kill_database_connection)
    result = client.post(f"/v1/retention/cases/{case}/execute", headers=headers(seed["hr"]))
    assert result.status_code == 500, result.text
    with engine.connect() as conn:
        assert conn.execute(text("SELECT status FROM app_private.deletion_jobs WHERE retention_case_id=:id ORDER BY created_at DESC LIMIT 1"), {"id":case}).scalar_one() == "PROCESSING"
        assert conn.execute(text("SELECT COUNT(*) FROM app_private.applications WHERE application_id=:id"), {"id":seed["app"]}).scalar_one() == 1
    assert client.patch(f"/v1/positions/{seed['pos']}", headers=headers(seed["hr"]), json={"status":"OPEN"}).status_code == 409
    assert client.post(f"/v1/retention/cases/{case}/cancel", headers=headers(seed["hr"]), json={}).status_code == 409


def test_retention_blocks_active_operations_before_storage(client, seed, monkeypatch):
    from app.services import retention
    case = _due_retention_case(client, seed, confirm=True)
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO app_private.operations(position_id,capability,requested_by,status) VALUES (:pos,'CV_PROCESSING',:hr,'PENDING')"), {"pos":seed["pos"], "hr":seed["hr"]})
    calls = []
    monkeypatch.setattr(retention, "delete_storage_objects", lambda *_: calls.append(True))
    result = client.post(f"/v1/retention/cases/{case}/execute", headers=headers(seed["hr"]))
    assert result.status_code == 409 and not calls
    assert client.post(f"/v1/retention/cases/{case}/cancel", headers=headers(seed["hr"]), json={}).status_code == 200


def test_retention_blocks_new_general_feedback_after_purge(client, seed, monkeypatch):
    from app.services import retention
    other_app = uid()
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO app_private.applications(application_id,position_id,created_by) VALUES (:id,:pos,:hr)"), {"id":other_app, "pos":seed["pos"], "hr":seed["hr"]})
        share = conn.execute(text("INSERT INTO app_private.shortlist_shares(position_id,created_by,shared_with) VALUES (:pos,:hr,:hm) RETURNING share_id"), {"pos":seed["pos"], "hr":seed["hr"], "hm":seed["hm"]}).scalar_one()
        for application in (seed["app"], other_app):
            conn.execute(text("INSERT INTO app_private.shortlist_share_items(share_id,position_id,application_id) VALUES (:share,:pos,:app)"), {"share":share, "pos":seed["pos"], "app":application})
    case = _due_retention_case(client, seed, confirm=True)
    monkeypatch.setattr(retention, "delete_storage_objects", lambda *_: {"storage_objects_deleted":0, "storage_objects_missing":0})
    result = client.post(f"/v1/retention/cases/{case}/execute", headers=headers(seed["hr"]))
    assert result.status_code == 200, result.text
    detail = client.get(f"/v1/shortlist/{share}", headers=headers(seed["hm"]))
    assert detail.status_code == 200 and detail.json()["share_level_feedback_blocked"] is True
    url = f"/v1/shortlist/{share}/feedback"
    assert client.post(url, headers=headers(seed["hm"]), json={"content":"shared"}).status_code == 409
    specific = client.post(url, headers=headers(seed["hm"]), json={"content":"remaining candidate", "application_id":other_app})
    assert specific.status_code == 201, specific.text


def test_retention_recovery_rejects_live_executor(client, seed, monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Event

    from app.services import retention
    case = _due_retention_case(client, seed, confirm=True)
    entered, release = Event(), Event()
    def delete(*_):
        entered.set()
        assert release.wait(10)
        return {"storage_objects_deleted": 0, "storage_objects_missing": 0}
    monkeypatch.setattr(retention, "delete_storage_objects", delete)
    with ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(retention.execute_retention_case, case_id=case, actor_user_id=seed["hr"])
        try:
            assert entered.wait(10)
            result = client.post(f"/v1/retention/cases/{case}/recover", headers=headers(seed["hr"]),
                                 json={"confirmation":"EXECUTOR_STOPPED_AND_STORAGE_SETTLED"})
            assert result.status_code == 409, result.text
        finally:
            release.set()
        assert future.result(timeout=10)["status"] == "DELETED"


def test_duplicate_identity_detector_phone_and_missing_values():
    from app.services.matching import matching_engine
    apps = [
        {"application_id": "a", "identity": {"email": None, "phone": "0123000000"}},
        {"application_id": "b", "identity": {"email": "", "phone": "0123000000"}},
        {"application_id": "c", "identity": {"email": None, "phone": None}},
        {"application_id": "d", "identity": {"email": "", "phone": ""}},
    ]
    assert matching_engine.detect_duplicates(apps) == [("a", "b", .95, "PHONE_MATCH")]


def test_retention_crash_leaves_durable_fence_without_diagnostic(client, seed, monkeypatch):
    from app.services import retention
    case = _due_retention_case(client, seed, confirm=True)
    def crash(*_):
        raise SystemExit("simulated process death")
    monkeypatch.setattr(retention, "delete_storage_objects", crash)
    with pytest.raises(SystemExit):
        retention.execute_retention_case(case_id=case, actor_user_id=seed["hr"])
    with engine.connect() as conn:
        job = conn.execute(text("SELECT status,error FROM app_private.deletion_jobs WHERE retention_case_id=:id ORDER BY created_at DESC LIMIT 1"), {"id":case}).mappings().one()
        assert job["status"] == "PROCESSING" and job["error"] is None
    assert client.post(f"/v1/retention/cases/{case}/execute", headers=headers(seed["hr"])).status_code == 409
    assert client.patch(f"/v1/positions/{seed['pos']}", headers=headers(seed["hr"]), json={"status":"OPEN"}).status_code == 409


def test_retention_fence_blocks_feedback_and_new_work_after_failure(client, seed, monkeypatch):
    from app.services import retention
    with engine.begin() as conn:
        share = conn.execute(text("INSERT INTO app_private.shortlist_shares(position_id,created_by,shared_with) VALUES (:pos,:hr,:hm) RETURNING share_id"), {"pos":seed["pos"], "hr":seed["hr"], "hm":seed["hm"]}).scalar_one()
        conn.execute(text("INSERT INTO app_private.shortlist_share_items(share_id,position_id,application_id) VALUES (:share,:pos,:app)"), {"share":share, "pos":seed["pos"], "app":seed["app"]})
    case = _due_retention_case(client, seed, confirm=True)
    def fail(*_):
        raise retention.RetentionError("synthetic", 502)
    monkeypatch.setattr(retention, "delete_storage_objects", fail)
    assert client.post(f"/v1/retention/cases/{case}/execute", headers=headers(seed["hr"])).status_code == 502
    assert client.post(f"/v1/shortlist/{share}/feedback", headers=headers(seed["hm"]), json={"content":"shared"}).status_code == 409
    assert client.post(f"/v1/assessments/run/{seed['pos']}", headers=headers(seed["hr"])).status_code == 409
    assert client.post("/v1/shortlist/share", headers=headers(seed["hr"]), json={"position_id":seed["pos"], "shared_with_user_id":seed["hm"], "application_ids":[seed["app"]]}).status_code == 409


def test_llm_fallback_versions_are_pinned_ordered_and_secrets_stay_private(client, seed, monkeypatch):
    from cryptography.fernet import Fernet

    from app.core.config import settings
    from app.db.database import SessionLocal
    from app.services.ai_config import (
        get_active_runtime,
        hydrate_runtime_secret,
        runtime_snapshot,
    )
    monkeypatch.setattr(settings, "AI_CONFIG_ENCRYPTION_KEY", Fernet.generate_key().decode())
    monkeypatch.setattr(settings, "ALLOW_EXTERNAL_API", False)
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO app_private.user_role_assignments(user_id,role_code) VALUES (:id,'ADMIN')"), {"id": seed["other"]})
    admin = headers(seed["other"])

    def create(name, port, **kwargs):
        body = {"provider": "compatible", "provider_name": name, "model_name": name,
                "api_base": f"http://127.0.0.1:{port}/v1", "api_key": f"key-{name}-123456789", **kwargs}
        return client.post("/v1/admin/ai/config", headers=admin, json=body)

    fallback = create("backup", 11435)
    assert fallback.status_code == 201, fallback.text
    fallback_id = fallback.json()["config_id"]
    assert create("bad", 11434, fallback_config_ids=[fallback_id]).status_code == 400
    primary = create("primary", 11434, fallback_config_ids=[fallback_id], fallback_destinations_approved=True)
    assert primary.status_code == 201, primary.text
    primary_id = primary.json()["config_id"]
    assert client.post(f"/v1/admin/ai/config/{primary_id}/enable", headers=admin).status_code == 200
    active = client.get("/v1/admin/ai/active-config", headers=admin).json()["config"]
    assert [r["config_id"] for r in active["fallbacks"]] == [fallback_id]
    assert "key-primary" not in str(active) and "key-backup" not in str(active)
    db = SessionLocal()
    try:
        runtime = get_active_runtime(db)
        snapshot = runtime_snapshot(runtime)
        assert "key-primary" not in str(snapshot) and "key-backup" not in str(snapshot)
        restored = hydrate_runtime_secret(db, snapshot)
        assert restored["api_key"] == "key-primary-123456789"
        assert "api_key" not in restored["fallbacks"][0]
        backup = hydrate_runtime_secret(db, restored["fallbacks"][0])
        assert backup["api_key"] == "key-backup-123456789"
    finally:
        db.close()


def test_bge_ltr_admin_drafts_are_secret_safe_and_do_not_activate(client, seed, monkeypatch):
    from cryptography.fernet import Fernet

    from app.core.config import settings
    monkeypatch.setattr(settings, "AI_CONFIG_ENCRYPTION_KEY", Fernet.generate_key().decode())
    monkeypatch.setattr(settings, "SEMANTIC_RETRIEVAL_ENABLED", False)
    monkeypatch.setattr(settings, "LTR_MODE", "OFF")
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO app_private.user_role_assignments(user_id,role_code) VALUES (:id,'ADMIN')"), {"id": seed["other"]})
    admin = headers(seed["other"])
    body = {"provider_name": "Synthetic", "model_name": "bge-synthetic", "api_base": "https://example.test/v1",
            "api_key": "synthetic-provider-key-999", "dimension": 1024, "index_version": "synthetic-v1"}
    assert client.post('/v1/admin/ai/bge/drafts', headers=headers(seed['hr']), json=body).status_code == 403
    assert client.post('/v1/admin/ai/bge/drafts', headers=admin, json={**body, "dimension": 768}).status_code == 422
    response = client.post('/v1/admin/ai/bge/drafts', headers=admin, json=body)
    assert response.status_code == 201, response.text
    result = response.json()
    assert result['runtime_active'] is False and result['api_key_configured']
    assert 'synthetic-provider-key-999' not in response.text
    assert 'synthetic-provider-key-999' not in client.get('/v1/admin/ai/auxiliary-drafts', headers=admin).text
    with engine.connect() as conn:
        stored = conn.execute(text("SELECT api_key_ciphertext, config FROM app_private.ai_auxiliary_config_drafts WHERE config_id=:id"), {"id": result['config_id']}).mappings().one()
        assert 'synthetic-provider-key-999' not in str(stored)
        assert conn.execute(text("SELECT count(*) FROM app_private.audit_events WHERE object_id=:id AND action_type='CREATE_AI_AUXILIARY_DRAFT'"), {"id": result['config_id']}).scalar_one() == 1
    assert client.post('/v1/admin/ai/ltr/drafts', headers=admin, json={"mode": "SHADOW", "model_version": "absent"}).status_code == 400
    ltr = client.post('/v1/admin/ai/ltr/drafts', headers=admin, json={"mode": "OFF"})
    assert ltr.status_code == 201 and ltr.json()['runtime_active'] is False
    assert settings.SEMANTIC_RETRIEVAL_ENABLED is False and settings.LTR_MODE == "OFF"


def test_bge_route_set_is_ordered_audited_and_gated(client, seed, monkeypatch):
    from cryptography.fernet import Fernet

    from app.core.config import settings
    from app.db.database import SessionLocal
    from app.services.ai_config import runtime_snapshot
    from app.services.bge_routes import load_active_bge_chain, provider_for_pinned_route

    monkeypatch.setattr(settings, "AI_CONFIG_ENCRYPTION_KEY", Fernet.generate_key().decode())
    monkeypatch.setattr(settings, "ALLOW_EXTERNAL_API", True)
    monkeypatch.setattr(settings, "SEMANTIC_RETRIEVAL_ENABLED", False)
    monkeypatch.setattr(settings, "ALLOW_MANAGED_BGE_ROUTING", False)
    with engine.begin() as conn:
        conn.execute(text("UPDATE app_private.bge_route_sets SET status='DISABLED' WHERE status='ACTIVE'"))
        conn.execute(text("INSERT INTO app_private.user_role_assignments(user_id,role_code) VALUES (:id,'ADMIN')"), {"id": seed["other"]})
    admin = headers(seed["other"])
    ids = []
    for i in range(2):
        body = {"provider_name": f"Synthetic {i}", "model_name": "bge-test", "api_base": f"https://provider{i}.example/v1",
                "api_key": f"synthetic-key-{i}", "dimension": 1024, "index_version": "test"}
        response = client.post('/v1/admin/ai/bge/drafts', headers=admin, json=body)
        assert response.status_code == 201, response.text
        ids.append(response.json()['config_id'])
    path = '/v1/admin/ai/bge/route-set'
    assert client.post(path, headers=headers(seed['hr']), json={"route_config_ids": ids, "destinations_approved": True}).status_code == 403
    assert client.post(path, headers=admin, json={"route_config_ids": ids}).status_code == 400
    assert client.post(path, headers=admin, json={"route_config_ids": ids * 2, "destinations_approved": True}).status_code == 422
    response = client.post(path, headers=admin, json={"route_config_ids": ids, "destinations_approved": True})
    assert response.status_code == 201, response.text
    assert response.json()['enabled'] is True  # database control replaces legacy env flags
    # Egress policy is still enforced and an invalid change is atomic.
    monkeypatch.setattr(settings, "ALLOW_EXTERNAL_API", False)
    denied = client.post(path, headers=admin, json={"route_config_ids": ids, "destinations_approved": True})
    assert denied.status_code == 400
    assert client.get(path, headers=admin).json()['route_set']['route_set_id'] == response.json()['route_set_id']
    monkeypatch.setattr(settings, "ALLOW_EXTERNAL_API", True)
    selection = client.get(path, headers=admin)
    assert [r['config_id'] for r in selection.json()['route_set']['routes']] == ids
    assert 'synthetic-key' not in selection.text
    db = SessionLocal()
    try:
        chain = load_active_bge_chain(db)
        restored = runtime_snapshot({"bge_chain": chain})['bge_chain']
        assert provider_for_pinned_route(db, restored['routes'][1]).api_key == 'synthetic-key-1'
        with engine.connect() as conn:
            assert conn.execute(text("SELECT count(*) FROM app_private.audit_events WHERE object_id=:id AND action_type='SELECT_BGE_ROUTE_SET'"), {"id": response.json()['route_set_id']}).scalar_one() == 1
        reverse = client.post(path, headers=admin, json={"route_config_ids": ids[::-1], "destinations_approved": True})
        assert reverse.status_code == 201
        assert [r['config_id'] for r in restored['routes']] == ids  # existing pinned snapshot is immutable
        assert [r['config_id'] for r in load_active_bge_chain(db)['routes']] == ids[::-1]
    finally:
        db.close()
    # Two concurrent selections serialize; one active version remains and both are audited.
    import threading
    from concurrent.futures import ThreadPoolExecutor
    barrier = threading.Barrier(2)
    def change(order):
        barrier.wait(timeout=5)
        return client.post(path, headers=admin, json={"route_config_ids": order, "destinations_approved": True})
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(change, [ids, ids[::-1]]))
    assert [r.status_code for r in results] == [201, 201]
    with engine.connect() as conn:
        assert conn.execute(text("SELECT count(*) FROM app_private.bge_route_sets WHERE status='ACTIVE'")).scalar_one() == 1
        for result in results:
            assert conn.execute(text("SELECT count(*) FROM app_private.audit_events WHERE object_id=:id AND action_type='SELECT_BGE_ROUTE_SET'"), {'id': result.json()['route_set_id']}).scalar_one() == 1
    from sqlalchemy.exc import DBAPIError
    with pytest.raises(DBAPIError):
        with engine.begin() as conn:
            conn.execute(text("UPDATE app_private.bge_route_sets SET route_config_ids='[]'::jsonb WHERE route_set_id=:id"), {'id': results[0].json()['route_set_id']})
    from app.services.ai_runtime_controls import bge_pin_is_current, service_enabled
    db = SessionLocal()
    try:
        current = load_active_bge_chain(db)
        assert service_enabled(db, 'BGE') and bge_pin_is_current(db, current)
        assert not bge_pin_is_current(db, {**current, 'routes': current['routes'][::-1]})
        assert not bge_pin_is_current(db, restored)
        db.rollback()
    finally:
        db.close()
    assert client.post('/v1/admin/ai/bge/disable', headers=headers(seed['hr'])).status_code == 403
    assert client.post('/v1/admin/ai/bge/disable', headers=admin).status_code == 200
    assert client.get(path, headers=admin).json()['enabled'] is False
    db = SessionLocal()
    try:
        assert not bge_pin_is_current(db, current)
        assert not service_enabled(db, 'BGE')
    finally:
        db.close()
    # Re-enabling creates a new identity: a recovered old pin cannot revive.
    assert client.post(path, headers=admin, json={"route_config_ids": ids, "destinations_approved": True}).status_code == 201
    db = SessionLocal()
    try:
        assert not bge_pin_is_current(db, current)
        assert bge_pin_is_current(db, load_active_bge_chain(db))
    finally:
        db.close()
    with engine.connect() as conn:
        assert conn.execute(text("SELECT count(*) FROM app_private.audit_events WHERE action_type='DISABLE_BGE' AND actor_user_id=:user"), {'user': seed['other']}).scalar_one() == 1



def test_bge_pgvector_ignores_stale_chunk_hash_even_when_hash_matches_another_chunk(seed, monkeypatch):
    import asyncio

    from app.core.config import settings
    from app.db.database import SessionLocal
    from app.services.embedding import chunk_text_sha256, vector_literal
    from app.workers.processor import ProcessingWorker

    monkeypatch.setattr(settings, 'SEMANTIC_RETRIEVAL_ENABLED', True)
    diagnostics = []
    monkeypatch.setattr('app.workers.processor.record_semantic_run', lambda **data: diagnostics.append(data))
    document_id = uid()
    with engine.begin() as conn:
        conn.execute(text("""INSERT INTO app_private.application_documents
            (document_id, application_id, bucket, storage_path, original_filename, mime_type, size_bytes, file_processing_status)
            VALUES (:id, :app, 'synthetic', :path, 'cv.txt', 'text/plain', 10, 'COMPLETED')"""),
            {'id': document_id, 'app': seed['app'], 'path': document_id})
        conn.execute(text("""INSERT INTO app_private.cv_chunk_embeddings
            (application_id, document_id, chunk_id, chunk_text_sha256, char_start, char_end, embedding, embedding_model, index_version)
            VALUES (:app, :doc, 'c1', :hash, 0, 3, CAST(:vector AS vector), 'test-model', 'test-index')"""),
            {'app': seed['app'], 'doc': document_id, 'hash': chunk_text_sha256('old'),
             'vector': vector_literal([1.0] + [0.0] * 1023)})
    class Provider:
        model, dimension = 'test-model', 1024
        async def embed(self, texts, *, kind):
            vector = ([1.0, 0.0] if kind == 'query' else [0.0, 1.0]) + [0.0] * 1022
            return [vector for _ in texts]
    data = {'chunks': [{'chunk_id': 'c1', 'text': 'current', 'char_start': 0, 'char_end': 7},
                       {'chunk_id': 'c2', 'text': 'old', 'char_start': 0, 'char_end': 3}],
            'fallback_chunks': {'x': []}}
    db, loop = SessionLocal(), asyncio.new_event_loop()
    try:
        result = ProcessingWorker.__new__(ProcessingWorker)._semantic_fallback_one(
            db, loop, application_id=seed['app'], document_id=document_id, deterministic_result=data,
            unresolved_criteria=[{'criterion_id': 'x', 'name': 'test'}], provider=Provider(),
            index_version='test-index', top_k=1, min_similarity=-1)
        assert result['x'][0]['semantic_similarity'] == 0.0
        assert diagnostics[-1]['pgvector_status'] == 'AVAILABLE'
        assert db.execute(text("SELECT count(*) FROM app_private.cv_chunk_embeddings WHERE document_id=:id"), {'id': document_id}).scalar_one() == 3
    finally:
        db.rollback()
        db.close()
        loop.close()


def test_ltr_managed_shadow_approval_gates_rollback_and_worker(client, seed, tmp_path, monkeypatch):
    import json

    from app.core.config import settings
    from app.db.database import SessionLocal
    from app.services.ai_config import runtime_snapshot
    from app.services.ltr import FEATURE_NAMES, artifact_sha256
    from app.services.ltr_managed import current_selection, resolve_shadow
    from app.services.matching import matching_engine
    from app.workers.processor import llm_client, worker

    monkeypatch.setattr(settings, 'LOCAL_STORAGE_PATH', str(tmp_path))
    monkeypatch.setattr(settings, 'ALLOW_MANAGED_LTR_ROUTING', True)
    monkeypatch.setattr(settings, 'LTR_MODE', 'SHADOW')
    version = 'synthetic-' + uid()
    artifact = {'artifact_type': 'pairwise-logistic-ltr', 'model_version': version,
                'feature_names': list(FEATURE_NAMES), 'means': [0.0] * len(FEATURE_NAMES),
                'stds': [1.0] * len(FEATURE_NAMES), 'weights': [0.1] * len(FEATURE_NAMES),
                'training': {'test_examples': 25, 'test_groups': 3},
                'metrics': {'test': {'ndcg_at_10': .8, 'pairwise_accuracy': .8}}}
    with engine.begin() as conn:
        conn.execute(text("UPDATE app_private.ltr_managed_selections SET current=false, retired_at=NOW() WHERE current"))
        conn.execute(text("INSERT INTO app_private.user_role_assignments(user_id,role_code) VALUES (:id,'ADMIN')"), {'id': seed['other']})
        conn.execute(text("""INSERT INTO app_private.ltr_model_versions
            (model_version,artifact,metrics,feature_names,artifact_sha256,status,registered_by)
            VALUES (:version,CAST(:artifact AS jsonb),CAST(:metrics AS jsonb),CAST(:features AS jsonb),:hash,'DRAFT',:by)"""),
            {'version': version, 'artifact': json.dumps(artifact), 'metrics': json.dumps(artifact['metrics']),
             'features': json.dumps(artifact['feature_names']), 'hash': artifact_sha256(artifact), 'by': seed['hr']})
    admin = headers(seed['other'])
    assert client.post(f'/v1/admin/ltr/models/{version}/approve', headers=headers(seed['hr']), json={'reason': 'synthetic'}).status_code == 403
    draft = client.post('/v1/admin/ai/ltr/drafts', headers=admin, json={'mode': 'SHADOW', 'model_version': version})
    assert draft.status_code == 201, draft.text
    select = '/v1/admin/ai/ltr/selection'
    body = {'mode': 'SHADOW', 'draft_config_id': draft.json()['config_id'], 'reason': 'synthetic only', 'shadow_approved': True}
    assert client.post(select, headers=admin, json=body).status_code == 409  # DRAFT is not approved
    assert client.post(select, headers=headers(seed['hr']), json=body).status_code == 403
    assert client.post(select, headers=admin, json={**body, 'shadow_approved': False}).status_code == 400
    assert client.post(select, headers=admin, json={'mode': 'ACTIVE', 'model_version': version, 'reason': 'synthetic', 'active_approved': True}).status_code == 409
    review = client.post(f'/v1/admin/ltr/models/{version}/approve', headers=admin, json={'reason': 'synthetic review only'})
    assert review.status_code == 200, review.text
    assert client.post(select, headers=admin, json={'mode': 'ACTIVE', 'model_version': version, 'reason': 'synthetic', 'active_approved': True}).status_code == 409  # no scored SHADOW yet
    selected = client.post(select, headers=admin, json=body)
    assert selected.status_code == 201, selected.text
    selection_id = selected.json()['selection_id']
    db = SessionLocal()
    try:
        pinned = current_selection(db)
        assert runtime_snapshot({'ltr_selection': pinned})['ltr_selection'] == pinned
        assert resolve_shadow(db, pinned).model_version == version
        db.rollback()
        # Legacy environment flags no longer enable or disable managed LTR.
        monkeypatch.setattr(settings, 'LTR_MODE', 'OFF')
        monkeypatch.setattr(settings, 'ALLOW_MANAGED_LTR_ROUTING', False)
        assert resolve_shadow(db, pinned).model_version == version
        db.rollback()
    finally:
        db.close()

    # A changed artifact cannot reuse the approval or the pinned selection.
    tampered = {**artifact, 'weights': [0.2] * len(FEATURE_NAMES)}
    with engine.begin() as conn:
        conn.execute(text("UPDATE app_private.ltr_model_versions SET artifact=CAST(:artifact AS jsonb) WHERE model_version=:version"), {'artifact': json.dumps(tampered), 'version': version})
    assert client.post(select, headers=admin, json=body).status_code == 409
    assert client.get(select, headers=admin).json()['selection']['selection_id'] == selection_id
    db = SessionLocal()
    try:
        from app.services.ltr import LTRError
        with pytest.raises(LTRError):
            resolve_shadow(db, pinned)
    finally:
        db.rollback(); db.close()
    with engine.begin() as conn:
        conn.execute(text("UPDATE app_private.ltr_model_versions SET artifact=CAST(:artifact AS jsonb) WHERE model_version=:version"), {'artifact': json.dumps(artifact), 'version': version})
    # Once publication holds the selection lock, rollback waits instead of
    # changing that transaction's model mid-ranking.
    db = SessionLocal()
    try:
        assert resolve_shadow(db, pinned)
        from sqlalchemy.exc import OperationalError
        with engine.connect() as contender:
            contender.execute(text("SET LOCAL lock_timeout='150ms'"))
            with pytest.raises(OperationalError):
                contender.execute(text("UPDATE app_private.ltr_managed_selections SET current=false WHERE selection_id=:id"), {'id': selection_id})
            contender.rollback()
    finally:
        db.rollback(); db.close()
    from sqlalchemy.exc import DBAPIError
    with pytest.raises(DBAPIError):
        with engine.begin() as conn:
            conn.execute(text("UPDATE app_private.ltr_managed_selections SET reason='tampered' WHERE selection_id=:id"), {'id': selection_id})

    # Exercise the actual worker publication path with synthetic documents.
    async def extract(**kwargs):
        return {'education': [], 'work_history': [], 'skills': ['Python'], 'certifications': []}
    async def match(**kwargs):
        return {'findings': []}
    monkeypatch.setattr(llm_client, 'extract_candidate_profile', extract)
    monkeypatch.setattr(llm_client, 'match_criterion_evidence', match)
    approve = f"/v1/criteria/{seed['cv']}/approve"
    assert client.post(approve, headers=headers(seed['hr']), json={'action': 'APPROVE'}).status_code == 200
    assert client.post(approve, headers=headers(seed['hm']), json={'action': 'APPROVE'}).status_code == 200
    files = []
    for i in (5, 6):
        doc = Document(); doc.add_paragraph('WORK EXPERIENCE')
        doc.add_paragraph(f'Developed Python systems for {i} years, including reliable production services and automated testing.')
        data = io.BytesIO(); doc.save(data)
        files.append(('files', (f'candidate-{i}.docx', data.getvalue())))
    upload = client.post(f"/v1/applications/upload-batch/{seed['pos']}", headers=headers(seed['hr']), files=files)
    assert upload.status_code == 202, upload.text
    worker._process_pending_operations()
    with engine.connect() as conn:
        run = conn.execute(text("SELECT ranking_run_id, ltr_mode, ltr_model_version, ltr_selection_id FROM app_private.ranking_runs WHERE operation_id=:id"), {'id': upload.json()['operation_id']}).mappings().one()
        assert run['ltr_mode'] == 'SHADOW' and run['ltr_model_version'] == version and str(run['ltr_selection_id']) == selection_id
        pinned_snapshot = conn.execute(text("SELECT ai_config_snapshot FROM app_private.operations WHERE operation_id=:id"), {'id': upload.json()['operation_id']}).scalar_one()
        assert pinned_snapshot['ltr_selection']['selection_id'] == selection_id
        rows = conn.execute(text("""SELECT ri.application_id, ri.rank_number, ri.ltr_score,
            ar.matching_status, ar.matching_score, ar.evidence_coverage FROM app_private.ranking_items ri
            JOIN app_private.assessment_runs ar ON ar.assessment_id=ri.assessment_id
            WHERE ri.ranking_run_id=:id"""), {'id': run['ranking_run_id']}).mappings().all()
        assert len(rows) == 2 and all(row['ltr_score'] is not None for row in rows)
        baseline = matching_engine.rank_applications([{'application_id': row['application_id'],
            'latest_assessment': {'matching_status': row['matching_status'], 'matching_score': row['matching_score'],
                                  'evidence_coverage': row['evidence_coverage']}} for row in rows], [])
        assert {str(row['application_id']): row['rank_number'] for row in rows} == {str(row['application_id']): row['rank_number'] for row in baseline}
        assert conn.execute(text("SELECT count(*) FROM app_private.audit_events WHERE object_id=:id AND action_type='SELECT_LTR_MANAGED'"), {'id': selection_id}).scalar_one() == 1
    active_body = {'mode': 'ACTIVE', 'model_version': version, 'reason': 'synthetic active approval', 'active_approved': True}
    assert client.post(select, headers=headers(seed['hr']), json=active_body).status_code == 403
    assert client.post(select, headers=admin, json={**active_body, 'active_approved': False}).status_code == 400
    active = client.post(select, headers=admin, json=active_body)
    assert active.status_code == 201, active.text
    active_id = active.json()['selection_id']
    assert client.get(select, headers=admin).json()['enabled'] is True
    from app.services.ltr_managed import resolve_managed
    db = SessionLocal()
    try:
        active_pin = current_selection(db)
        assert active_pin['mode'] == 'ACTIVE'
        assert resolve_shadow(db, active_pin) is None
        assert resolve_managed(db, active_pin).model_version == version
        assert resolve_managed(db, pinned) is None  # selection changed
        from sqlalchemy.exc import OperationalError
        with engine.connect() as contender:
            contender.execute(text("SET LOCAL lock_timeout='150ms'"))
            with pytest.raises(OperationalError):
                contender.execute(text("UPDATE app_private.ai_runtime_controls SET enabled=false WHERE service_type='LTR'"))
            contender.rollback()
    finally:
        db.rollback(); db.close()
    queued_active = client.post(f"/v1/assessments/run/{seed['pos']}", headers=headers(seed['hr']))
    assert queued_active.status_code == 202
    worker._process_pending_operations()
    with engine.connect() as conn:
        run = conn.execute(text("SELECT ltr_mode, ltr_selection_id, ltr_model_version FROM app_private.ranking_runs WHERE operation_id=:id"), {'id': queued_active.json()['operation_id']}).mappings().one()
        assert run['ltr_mode'] == 'ACTIVE' and str(run['ltr_selection_id']) == active_id and run['ltr_model_version'] == version
        assert conn.execute(text("SELECT count(*) FROM app_private.ranking_items WHERE ranking_run_id=(SELECT ranking_run_id FROM app_private.ranking_runs WHERE operation_id=:id) AND ltr_score IS NOT NULL"), {'id': queued_active.json()['operation_id']}).scalar_one() == 2
    # Scoring errors in ACTIVE must publish the deterministic fallback, not a
    # partial/invalid LTR order, while leaving the control selection untouched.
    from app.services.ltr import LTRModel
    with monkeypatch.context() as patch:
        def fail_score(self, features):
            raise ValueError('synthetic score failure')
        patch.setattr(LTRModel, 'score', fail_score)
        failed_scoring = client.post(f"/v1/assessments/run/{seed['pos']}", headers=headers(seed['hr']))
        assert failed_scoring.status_code == 202
        worker._process_pending_operations()
    with engine.connect() as conn:
        fallback_run = conn.execute(text("SELECT ltr_mode, ltr_selection_id, ranking_run_id FROM app_private.ranking_runs WHERE operation_id=:id"), {'id': failed_scoring.json()['operation_id']}).mappings().one()
        assert fallback_run['ltr_mode'] == 'OFF' and fallback_run['ltr_selection_id'] is None
        assert conn.execute(text("SELECT count(*) FROM app_private.ranking_items WHERE ranking_run_id=:id AND ltr_score IS NOT NULL"), {'id': fallback_run['ranking_run_id']}).scalar_one() == 0
    assert client.get(select, headers=admin).json()['selection']['selection_id'] == active_id
    off = client.post(select, headers=admin, json={'mode': 'OFF', 'reason': 'synthetic rollback'})
    assert off.status_code == 201
    db = SessionLocal()
    try:
        assert resolve_shadow(db, pinned) is None  # old pin cannot revive a retired selection
        assert resolve_managed(db, active_pin) is None
    finally:
        db.close()
    queued = client.post(f"/v1/assessments/run/{seed['pos']}", headers=headers(seed['hr']))
    assert queued.status_code == 202
    worker._process_pending_operations()
    with engine.connect() as conn:
        row = conn.execute(text("SELECT ltr_mode, ltr_selection_id FROM app_private.ranking_runs WHERE operation_id=:id"), {'id': queued.json()['operation_id']}).mappings().one()
        assert row['ltr_mode'] == 'OFF' and row['ltr_selection_id'] is None


def test_cloudflare_reranker_controls_are_explicit_audited_and_fail_closed(client, seed, monkeypatch):
    from cryptography.fernet import Fernet

    from app.core.config import settings
    from app.db.database import SessionLocal
    from app.services.reranker import RerankerError, current_reranker, provider_for_pin
    monkeypatch.setattr(settings, 'AI_CONFIG_ENCRYPTION_KEY', Fernet.generate_key().decode())
    monkeypatch.setattr(settings, 'ALLOW_EXTERNAL_API', True)
    with engine.begin() as conn:
        conn.execute(text("UPDATE app_private.reranker_selections SET current=false, retired_at=NOW() WHERE current"))
        conn.execute(text("INSERT INTO app_private.user_role_assignments(user_id,role_code) VALUES (:id,'ADMIN')"), {'id': seed['other']})
        assert not conn.execute(text("SELECT has_table_privilege('authenticated','app_private.reranker_selections','SELECT')")).scalar_one()
        assert not conn.execute(text("SELECT has_table_privilege('service_role','app_private.reranker_selections','DELETE')")).scalar_one()
    admin = headers(seed['other'])
    body = {'provider_name': 'Synthetic Cloudflare', 'model_name': '@cf/baai/bge-m3',
            'api_base': 'https://api.cloudflare.com/client/v4/accounts/' + 'a'*32 + '/ai/v1',
            'api_key': 'synthetic-secret', 'dimension': 1024, 'index_version': 'test'}
    created = client.post('/v1/admin/ai/bge/drafts', headers=admin, json=body)
    assert created.status_code == 201, created.text
    cid = created.json()['config_id']
    path = '/v1/admin/ai/reranker'
    assert client.get(path, headers=admin).json()['enabled'] is False
    assert client.post(path+'/enable', headers=headers(seed['hr']), json={'bge_config_id': cid, 'destinations_approved': True}).status_code == 403
    assert client.post(path+'/enable', headers=admin, json={'bge_config_id': cid}).status_code == 400
    monkeypatch.setattr(settings, 'ALLOW_EXTERNAL_API', False)
    assert client.post(path+'/enable', headers=admin, json={'bge_config_id': cid, 'destinations_approved': True}).status_code == 400
    monkeypatch.setattr(settings, 'ALLOW_EXTERNAL_API', True)
    enabled = client.post(path+'/enable', headers=admin, json={'bge_config_id': cid, 'destinations_approved': True})
    assert enabled.status_code == 201, enabled.text
    assert 'synthetic-secret' not in client.get(path, headers=admin).text
    db = SessionLocal()
    try:
        pinned = current_reranker(db)
        assert provider_for_pin(db, pinned)[1] == 'synthetic-secret'
        assert client.post(path+'/disable', headers=admin).status_code == 200
        with pytest.raises(RerankerError): provider_for_pin(db, pinned)
    finally:
        db.close()
    with engine.connect() as conn:
        assert conn.execute(text("SELECT count(*) FROM app_private.audit_events WHERE action_type='ENABLE_RERANKER' AND object_id=:id"), {'id': enabled.json()['selection_id']}).scalar_one() == 1
        assert conn.execute(text("SELECT count(*) FROM app_private.audit_events WHERE action_type='DISABLE_RERANKER' AND actor_user_id=:id"), {'id': seed['other']}).scalar_one() == 1


def test_llm_prices_clone_pinning_and_estimated_usage(client, seed, monkeypatch):
    from cryptography.fernet import Fernet

    from app.core.config import settings
    from app.db.database import SessionLocal
    from app.services.ai_config import get_runtime_by_id
    from app.services.llm_usage import record_attempt
    monkeypatch.setattr(settings, 'AI_CONFIG_ENCRYPTION_KEY', Fernet.generate_key().decode())
    monkeypatch.setattr(settings, 'ALLOW_EXTERNAL_API', True)
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO app_private.user_role_assignments(user_id,role_code) VALUES (:id,'ADMIN')"), {'id': seed['other']})
        assert not conn.execute(text("SELECT has_table_privilege('authenticated','app_private.llm_usage_attempts','SELECT')")).scalar_one()
        assert not conn.execute(text("SELECT has_table_privilege('service_role','app_private.llm_usage_attempts','DELETE')")).scalar_one()
    admin = headers(seed['other'])
    body = {'provider': 'compatible', 'provider_name': 'Synthetic', 'model_name': 'test',
            'api_base': 'https://example.test/v1', 'api_key': 'synthetic-secret',
            'input_price_per_million_usd': '0.15', 'output_price_per_million_usd': '0.6'}
    original = client.post('/v1/admin/ai/config', headers=admin, json=body)
    assert original.status_code == 201, original.text
    oid = original.json()['config_id']
    assert 'synthetic-secret' not in original.text
    assert client.get('/v1/admin/ai/usage-summary', headers=headers(seed['hr'])).status_code == 403
    assert client.post('/v1/admin/ai/config', headers=admin, json={**body, 'input_price_per_million_usd': '-1'}).status_code == 422
    clone_body = {**body, 'api_key': None, 'reuse_config_id': oid, 'model_name': 'new-model', 'input_price_per_million_usd': '2'}
    clone = client.post('/v1/admin/ai/config', headers=admin, json=clone_body)
    assert clone.status_code == 201, clone.text
    assert clone.json()['api_key_configured']
    from app.services.llm_client import llm_client
    seen = []
    async def fake_connection(runtime):
        seen.append(runtime)
        return {'ok': True, 'message': 'synthetic'}
    monkeypatch.setattr(llm_client, 'test_provider_connection', fake_connection)
    tested = client.post('/v1/admin/ai/test-connection', headers=admin, json=clone_body)
    assert tested.status_code == 200 and tested.json()['ok']
    assert seen[0]['api_key'] == 'synthetic-secret' and seen[0]['model_name'] == 'new-model'
    assert 'synthetic-secret' not in tested.text
    assert client.post('/v1/admin/ai/test-connection', headers=admin, json={**clone_body, 'api_base': 'https://different.test/v1'}).status_code == 400
    denied = client.post('/v1/admin/ai/config', headers=admin, json={**clone_body, 'api_base': 'https://different.test/v1'})
    assert denied.status_code == 400
    primary = client.post('/v1/admin/ai/config', headers=admin, json={**clone_body, 'fallback_config_ids': [oid], 'fallback_destinations_approved': True})
    assert primary.status_code == 201, primary.text
    assert client.post('/v1/admin/ai/config/' + primary.json()['config_id'] + '/enable', headers=admin).status_code == 200
    import json

    from app.services.ai_config import get_active_runtime, runtime_snapshot
    db = SessionLocal()
    try:
        pinned = runtime_snapshot(get_active_runtime(db))
        assert pinned['input_price_per_million_usd'] == 2
        assert pinned['fallbacks'][0]['input_price_per_million_usd'] == .15
        assert 'synthetic-secret' not in json.dumps(pinned)
        old = get_runtime_by_id(db, oid, include_secret=False)
        newer = get_runtime_by_id(db, clone.json()['config_id'], include_secret=False)
        assert old['input_price_per_million_usd'] == .15 and newer['input_price_per_million_usd'] == 2
    finally:
        db.close()
    before = client.get('/v1/admin/ai/usage-summary', headers=admin).json()
    record_attempt(old, 'synthetic-test', True, {'usage': {'prompt_tokens': 1000000, 'completion_tokens': 500000}})
    record_attempt(newer, 'synthetic-test', False)
    after = client.get('/v1/admin/ai/usage-summary', headers=admin).json()
    assert after['attempts'] == before['attempts'] + 2
    assert after['priced_attempts'] == before['priced_attempts'] + 1
    assert after['unpriced_attempts'] == before['unpriced_attempts'] + 1
    from decimal import Decimal
    assert Decimal(str(after['estimated_usd'])) - Decimal(str(before['estimated_usd'] or 0)) == Decimal('0.45')
    with engine.connect() as conn:
        row = conn.execute(text("SELECT estimated_cost_usd, input_price_per_million_usd, output_price_per_million_usd FROM app_private.llm_usage_attempts WHERE config_id=:id"), {'id': oid}).one()
        assert row == (Decimal('0.45'), Decimal('0.15'), Decimal('0.6'))


def test_llm_operations_dashboard_aggregates_and_permissions(client, seed):
    from decimal import Decimal
    with engine.begin() as conn:
        conn.execute(text("TRUNCATE app_private.llm_usage_attempts"))
        conn.execute(text("INSERT INTO app_private.user_role_assignments(user_id,role_code) VALUES (:id,'ADMIN')"), {'id': seed['other']})
        conn.execute(text("""
            INSERT INTO app_private.llm_usage_attempts(provider, model_name, task_name, http_success,
                 input_tokens, output_tokens, estimated_cost_usd, duration_ms, http_status, failure_category)
            VALUES ('synthetic', 'test', 'synthetic', true, 100, 10, 0.5, 100, 200, NULL),
                   ('synthetic', 'test', 'synthetic', false, NULL, NULL, NULL, 200, 503, 'HTTP_ERROR'),
                   ('synthetic', 'test', 'synthetic', true, 10, 2, 0, NULL, 200, 'INVALID_JSON')
        """))
        conn.execute(text("""INSERT INTO app_private.llm_usage_attempts(created_at, provider, model_name, task_name, http_success)
                           VALUES(now()-interval '100 days', 'synthetic', 'old', 'synthetic', true)"""))
    path = '/v1/admin/ai/operations'
    assert client.get(path, headers=headers(seed['hr'])).status_code == 403
    admin = headers(seed['other'])
    assert client.get(path + '?days=91', headers=admin).status_code == 422
    assert client.get(path + '?limit=101', headers=admin).status_code == 422
    response = client.get(path + '?days=30&limit=1&offset=0', headers=admin)
    assert response.status_code == 200, response.text
    result = response.json()
    summary = result['summary']
    assert summary['attempts'] == 3 and summary['http_failed'] == 1
    assert summary['priced_attempts'] == 2 and summary['unpriced_attempts'] == 1
    assert Decimal(str(summary['estimated_usd'])) == Decimal('0.5')
    assert summary['input_tokens'] == 110 and summary['latency_samples'] == 2
    assert summary['errors_observed'] == 2 and len(result['events']) == 1
    assert result['daily'][0]['attempts'] == 3 and result['models'][0]['attempts'] == 3
    page2 = client.get(path + '?days=30&limit=1&offset=1', headers=admin).json()
    assert page2['summary'] == summary and page2['events'][0]['attempt_id'] != result['events'][0]['attempt_id']
    assert 'api_key' not in response.text and 'content' not in response.text


def test_monthly_llm_budget_warns_only_after_it_is_exceeded(client, seed):
    """Ngân sách LLM: chỉ tính tháng hiện tại và chỉ cảnh báo, không chặn lời gọi."""
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO app_private.user_role_assignments(user_id,role_code) VALUES (:id,'ADMIN')"), {'id': seed['other']})
        conn.execute(text("DELETE FROM app_private.llm_usage_attempts"))
        # Lượt của tháng trước không được tính: nếu cộng dồn cả đời thì cảnh báo
        # sẽ bật mãi sau tháng đầu tiên vượt ngân sách.
        conn.execute(text("""
            INSERT INTO app_private.llm_usage_attempts(created_at, provider, model_name, task_name, http_success, estimated_cost_usd)
            VALUES (date_trunc('month', NOW()) - interval '1 day', 'synthetic', 'old', 'synthetic', true, 100),
                   (now(), 'synthetic', 'test', 'synthetic', true, 0.50),
                   (now(), 'synthetic', 'test', 'synthetic', false, NULL)
        """))
    path = '/v1/admin/ai/usage-summary'
    admin = headers(seed['other'])
    assert client.get(path, headers=headers(seed['hr'])).status_code == 403

    summary = client.get(path, headers=admin).json()
    from decimal import Decimal
    assert Decimal(str(summary['month_estimated_usd'])) == Decimal('0.5'), 'chỉ tính tháng hiện tại'
    assert summary['month_priced_attempts'] == 1 and summary['month_unpriced_attempts'] == 1
    assert summary['month_started_at']
    assert summary['budget_usd_cents'] == 0 and summary['budget_exceeded'] is False, '0 = tắt cảnh báo'

    too_big = client.patch('/v1/admin/settings/llm_monthly_budget_usd_cents', headers=admin, json={'value': 1_000_001})
    assert too_big.status_code == 422, 'giới hạn chung của payload là 1.000.000 xu'
    saved = client.patch('/v1/admin/settings/llm_monthly_budget_usd_cents', headers=admin, json={'value': 40})
    assert saved.status_code == 200, saved.text
    summary = client.get(path, headers=admin).json()
    assert summary['budget_usd_cents'] == 40 and summary['budget_usd'] == 0.4
    assert summary['budget_exceeded'] is True, '0.50 vượt 0.40'

    client.patch('/v1/admin/settings/llm_monthly_budget_usd_cents', headers=admin, json={'value': 50})
    assert client.get(path, headers=admin).json()['budget_exceeded'] is False, \
        'bằng đúng ngân sách thì chưa vượt'

    # Trả lại mặc định và xoá lượt vừa chèn: bảng usage là trạng thái bền giữa
    # các test, nên không dọn thì test khác đọc phải số của test này.
    client.patch('/v1/admin/settings/llm_monthly_budget_usd_cents', headers=admin, json={'value': 0})
    with engine.begin() as conn:
        conn.execute(text("DELETE FROM app_private.llm_usage_attempts"))


def test_ai_audit_history_scopes_filters_and_paginates(client, seed):
    """Lịch sử thay đổi AI: đúng phạm vi, lọc được, phân trang, không lộ metadata lạ."""
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO app_private.user_role_assignments(user_id,role_code) VALUES (:id,'ADMIN')"), {'id': seed['other']})
        # `audit_events` bị xoá sẵn bởi TRUNCATE positions CASCADE trong fixture,
        # nên ở đây chỉ cần chèn; bảng append-only không cho DELETE từng dòng.
        conn.execute(text("""
            INSERT INTO app_private.audit_events(created_at, actor_user_id, action_type, object_type, outcome, metadata)
            VALUES (now() - interval '200 days', :hr, 'DISABLE_BGE', 'BGE_ROUTE_SET', 'OFF', NULL),
                   (now() - interval '3 minutes', :hr, 'CREATE_AI_CONFIG', 'AI_CONFIG', 'DRAFT',
                    '{"model_name": "m-old", "api_key": "must-not-leak"}'::jsonb),
                   (now() - interval '2 minutes', :hr, 'ENABLE_AI_CONFIG', 'AI_CONFIG', 'ACTIVE', NULL),
                   (now() - interval '1 minute', :other, 'UPDATE_APP_SETTING', 'APP_SETTING', 'SUCCESS',
                    '{"key": "llm_monthly_budget_usd_cents", "from": 0, "to": 2500}'::jsonb),
                   (now() - interval '1 minute', :other, 'UPDATE_APP_SETTING', 'APP_SETTING', 'SUCCESS',
                    '{"key": "deadline_soon_days", "from": 7, "to": 14}'::jsonb),
                   (now() - interval '1 minute', :hr, 'CREATE_DEPARTMENT', 'DEPARTMENT', 'SUCCESS', NULL)
        """), {'hr': seed['hr'], 'other': seed['other']})

    path = '/v1/admin/ai/audit'
    admin = headers(seed['other'])
    assert client.get(path, headers=headers(seed['hr'])).status_code == 403

    listing = client.get(path, headers=admin)
    assert listing.status_code == 200, listing.text
    body = listing.json()
    assert body['total'] == 3, 'chỉ thay đổi AI: không lẫn ngưỡng ngày của HR, phòng ban hay sự kiện 200 ngày trước'
    assert [event['action_type'] for event in body['events']] == [
        'UPDATE_APP_SETTING', 'ENABLE_AI_CONFIG', 'CREATE_AI_CONFIG',
    ], 'mới nhất trước'
    assert body['filters']['actions'] == [
        'CREATE_AI_CONFIG', 'ENABLE_AI_CONFIG', 'UPDATE_APP_SETTING',
    ], 'ô lọc lấy mã thao tác từ dữ liệu, không ghi cứng ở giao diện'
    assert [actor['actor_name'] for actor in body['filters']['actors']] == ['HR', 'OTHER']
    assert 'must-not-leak' not in listing.text, 'metadata phải qua danh sách trắng'
    assert body['events'][-1]['details'] == {'model_name': 'm-old'}
    assert body['events'][0]['details']['key'] == 'llm_monthly_budget_usd_cents'

    assert client.get(path + '?action=ENABLE_AI_CONFIG', headers=admin).json()['total'] == 1
    assert client.get(path + '?object_type=APP_SETTING', headers=admin).json()['total'] == 1
    by_actor = client.get(path + f'?actor_id={seed["hr"]}', headers=admin).json()
    assert by_actor['total'] == 2 and {e['actor_name'] for e in by_actor['events']} == {'HR'}
    assert client.get(path + '?days=365', headers=admin).json()['total'] == 4, 'cửa sổ thời gian phải mở được'

    page = client.get(path + '?limit=1&offset=1', headers=admin).json()
    assert page['total'] == 3 and page['limit'] == 1 and page['offset'] == 1
    assert [event['action_type'] for event in page['events']] == ['ENABLE_AI_CONFIG']
    assert page['filters']['actions'], 'danh sách lọc không được thu về đúng một thao tác đang chọn'

    for bad in ('?limit=0', '?offset=-1', '?days=0', '?limit=101'):
        assert client.get(path + bad, headers=admin).status_code == 422, bad


def test_change_hiring_manager_permissions_and_share_history(client, seed):
    new_hm = uid()
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO auth.users(id) VALUES (:id)"), {'id': new_hm})
        conn.execute(text("INSERT INTO app_private.user_profiles(user_id,display_name) VALUES (:id,'NEW HM')"), {'id': new_hm})
        conn.execute(text("INSERT INTO app_private.user_role_assignments(user_id,role_code) VALUES (:id,'HIRING_MANAGER')"), {'id': new_hm})
        conn.execute(text("UPDATE app_private.applications SET application_status='SHORTLIST' WHERE application_id=:id"), {'id': seed['app']})
    base = f"/v1/positions/{seed['pos']}"
    initial = client.get(base+'/hiring-managers', headers=headers(seed['hr'])).json()
    payload = {'hiring_manager_user_id': new_hm, 'expected_assignments': [row['version'] for row in initial]}
    assert client.get(base+'/hiring-managers', headers=headers(seed['hm'])).status_code == 403
    assert client.put(base+'/hiring-manager', headers=headers(seed['other']), json=payload).status_code == 403
    assert client.put(base+'/hiring-manager', headers=headers(seed['hr2']), json=payload).status_code == 403
    assert client.put(base+'/hiring-manager', headers=headers(seed['hm']), json=payload).status_code == 403
    share = client.post('/v1/shortlist/share', headers=headers(seed['hr']), json={
        'position_id': seed['pos'], 'shared_with_user_id': seed['hm'], 'application_ids': [seed['app']], 'allow_cv_view': False,
    }).json()['share_id']
    assert client.post(f'/v1/shortlist/{share}/feedback', headers=headers(seed['hm']), json={'content': 'synthetic'}).status_code == 201
    assert client.get(f'/v1/shortlist/{share}', headers=headers(seed['hm'])).status_code == 200
    assert client.put(base+'/hiring-manager', headers=headers(seed['hr']), json={**payload, 'expected_assignments': []}).status_code == 409
    response = client.put(base+'/hiring-manager', headers=headers(seed['hr']), json=payload)
    assert response.status_code == 200, response.text
    assert response.json()['changed'] and response.json()['revoked_shares'] == 1
    assert client.get(base, headers=headers(seed['hm'])).status_code == 403
    assert client.get(base, headers=headers(new_hm)).status_code == 200
    assert client.get(f'/v1/shortlist/{share}', headers=headers(seed['hm'])).status_code == 403
    assert client.get(f'/v1/shortlist/{share}', headers=headers(new_hm)).status_code == 403
    assert client.get(f"/v1/applications/{seed['app']}", headers=headers(new_hm)).status_code == 403
    hr_detail = client.get(f'/v1/shortlist/{share}', headers=headers(seed['hr']))
    assert hr_detail.status_code == 200 and hr_detail.json()['feedback'][0]['content'] == 'synthetic'
    assert client.put(base+'/hiring-manager', headers=headers(seed['hr']), json=payload).status_code == 409
    now = client.get(base+'/hiring-managers', headers=headers(seed['hr'])).json()
    back = client.put(base+'/hiring-manager', headers=headers(seed['hr']), json={
        'hiring_manager_user_id': seed['hm'], 'expected_assignments': [row['version'] for row in now]})
    assert back.status_code == 200, back.text
    assert client.get(f'/v1/shortlist/{share}', headers=headers(seed['hm'])).status_code == 403
    with engine.connect() as conn:
        assert conn.execute(text("SELECT status FROM app_private.shortlist_shares WHERE share_id=:id"), {'id': share}).scalar_one() == 'REVOKED'
        assert conn.execute(text("SELECT count(*) FROM app_private.audit_events WHERE action_type='CHANGE_HIRING_MANAGER' AND position_id=:id"), {'id': seed['pos']}).scalar_one() == 2
        assert conn.execute(text("SELECT count(*) FROM app_private.audit_events WHERE action_type='REVOKE_SHORTLIST' AND object_id=:id"), {'id': share}).scalar_one() == 1


@pytest.mark.parametrize('role', ['ADMIN', 'HR_LEAD'])
def test_change_hiring_manager_global_roles_and_validation(client, seed, role):
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO app_private.user_role_assignments(user_id,role_code) VALUES (:id,:role)"), {'id': seed['other'], 'role': role})
        conn.execute(text("INSERT INTO app_private.user_role_assignments(user_id,role_code) VALUES (:id,'HIRING_MANAGER')"), {'id': seed['hr2']})
    base = f"/v1/positions/{seed['pos']}"
    initial = client.get(base+'/hiring-managers', headers=headers(seed['other'])).json()
    payload = {'hiring_manager_user_id': seed['hr2'], 'expected_assignments': [row['version'] for row in initial]}
    assert client.get(base+'/hiring-managers', headers=headers(seed['other'])).status_code == 200
    assert client.put(base+'/hiring-manager', headers=headers(seed['other']), json={**payload, 'hiring_manager_user_id': seed['hr']}).status_code == 400
    assert client.put(base+'/hiring-manager', headers=headers(seed['other']), json=payload).status_code == 200
    now = client.get(base+'/hiring-managers', headers=headers(seed['other'])).json()
    same = client.put(base+'/hiring-manager', headers=headers(seed['other']), json={**payload, 'expected_assignments': [row['version'] for row in now]})
    assert same.status_code == 200 and same.json()['changed'] is False


def test_change_hm_does_not_overwrite_pending_criteria_or_history(client, seed):
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO app_private.user_role_assignments(user_id,role_code) VALUES (:id,'HIRING_MANAGER')"), {'id': seed['other']})
    criteria = f"/v1/criteria/{seed['cv']}/approve"
    assert client.post(criteria, headers=headers(seed['hr']), json={'action': 'APPROVE'}).json()['status'] == 'PENDING_HM_APPROVAL'
    base = f"/v1/positions/{seed['pos']}"
    versions = [row['version'] for row in client.get(base+'/hiring-managers', headers=headers(seed['hr'])).json()]
    assert client.put(base+'/hiring-manager', headers=headers(seed['hr']), json={'hiring_manager_user_id': seed['other'], 'expected_assignments': versions}).status_code == 200
    assert client.post(criteria, headers=headers(seed['hm']), json={'action': 'APPROVE'}).status_code == 403
    result = client.post(criteria, headers=headers(seed['other']), json={'action': 'APPROVE'})
    assert result.status_code == 200 and result.json()['status'] == 'APPROVED'
    history = client.get(f"/v1/criteria/{seed['cv']}/approval-events", headers=headers(seed['hr'])).json()
    assert len(history) == 2
    assert history[0]['reviewed_by'] == seed['hr'] and history[1]['reviewed_by'] == seed['other']


def test_hm_change_rejects_invalid_account_and_old_assignment_version(client, seed):
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO app_private.user_role_assignments(user_id,role_code) VALUES (:id,'HIRING_MANAGER')"), {'id': seed['other']})
        conn.execute(text("UPDATE app_private.user_profiles SET account_status='SUSPENDED' WHERE user_id=:id"), {'id': seed['other']})
    base = f"/v1/positions/{seed['pos']}"
    old_versions = [row['version'] for row in client.get(base+'/hiring-managers', headers=headers(seed['hr'])).json()]
    body = {'hiring_manager_user_id': seed['other'], 'expected_assignments': old_versions}
    assert client.put(base+'/hiring-manager', headers=headers(seed['hr']), json=body).status_code == 400
    with engine.begin() as conn:
        conn.execute(text("UPDATE app_private.user_profiles SET account_status='ACTIVE' WHERE user_id=:id"), {'id': seed['other']})
    assert client.put(base+'/hiring-manager', headers=headers(seed['hr']), json=body).status_code == 200
    new_versions = [row['version'] for row in client.get(base+'/hiring-managers', headers=headers(seed['hr'])).json()]
    assert client.put(base+'/hiring-manager', headers=headers(seed['hr']), json={'hiring_manager_user_id': seed['hm'], 'expected_assignments': new_versions}).status_code == 200
    assert client.put(base+'/hiring-manager', headers=headers(seed['hr']), json=body).status_code == 409


def test_change_hm_multiple_assignments_revokes_all_old_shares(client, seed):
    with engine.begin() as conn:
        for user in (seed['other'], seed['hr2']):
            conn.execute(text("INSERT INTO app_private.user_role_assignments(user_id,role_code) VALUES (:id,'HIRING_MANAGER')"), {'id': user})
        conn.execute(text("INSERT INTO app_private.position_assignments(position_id,user_id,position_role) VALUES (:pos,:id,'HIRING_MANAGER')"), {'pos': seed['pos'], 'id': seed['other']})
        conn.execute(text("UPDATE app_private.applications SET application_status='SHORTLIST' WHERE application_id=:id"), {'id': seed['app']})
    share_ids = []
    for hm in (seed['hm'], seed['other']):
        response = client.post('/v1/shortlist/share', headers=headers(seed['hr']), json={'position_id': seed['pos'],
            'shared_with_user_id': hm, 'application_ids': [seed['app']], 'allow_cv_view': False})
        assert response.status_code == 201
        share_ids.append(response.json()['share_id'])
    base = f"/v1/positions/{seed['pos']}"
    versions = [row['version'] for row in client.get(base+'/hiring-managers', headers=headers(seed['hr'])).json()]
    result = client.put(base+'/hiring-manager', headers=headers(seed['hr']), json={'hiring_manager_user_id': seed['hr2'], 'expected_assignments': versions})
    assert result.status_code == 200 and result.json()['revoked_shares'] == 2
    for hm, share in zip((seed['hm'], seed['other']), share_ids):
        assert client.get(f'/v1/shortlist/{share}', headers=headers(hm)).status_code == 403
    current = client.get(base+'/hiring-managers', headers=headers(seed['hr'])).json()
    assert [str(person['user_id']) for person in current] == [seed['hr2']]


def test_position_jd_v1_language_deadline_and_validation_in_real_db(client, seed):
    """Ngôn ngữ JD suy ra từ nội dung, KHÔNG lấy từ ô gửi lên.

    Ô "ngôn ngữ JD" đã bị bỏ ở commit 0e1c35f vì giá trị của nó không điều
    khiển gì. Trường vẫn nhận trong payload để client cũ không vỡ, nhưng bị
    bỏ qua. Test cũ khẳng định `language_code` bằng giá trị gửi lên, nên đỏ
    ngay khi hành vi đổi — đúng là test lỗi thời, không phải sản phẩm hỏng.
    """
    department_id = create_test_department()
    payload = {"department_id": department_id, "title": "UX synthetic", "jd_content": "Mô tả công việc giả", "hiring_manager_user_id": seed['hm']}
    english_jd = "Synthetic job description for a synthetic position"
    cases = [("vi", payload['jd_content'], 'vi'), ("en", english_jd, 'en')]
    for sent_language, jd_content, expected in cases:
        result = client.post('/v1/positions', headers=headers(seed['hr']), json={
            **payload, 'jd_content': jd_content, 'jd_language_code': sent_language,
            'application_deadline_at': '2031-01-01T03:00:00+07:00'})
        assert result.status_code == 201, result.text
        with engine.connect() as conn:
            row = conn.execute(text('''SELECT j.version_number,j.language_code,j.content_text,p.application_deadline_at
                FROM app_private.jd_versions j JOIN app_private.positions p ON p.position_id=j.position_id WHERE j.position_id=:p'''), {'p': result.json()['position_id']}).one()
        assert row.version_number == 1 and row.language_code == expected and row.content_text == jd_content
        assert row.application_deadline_at.isoformat() == '2030-12-31T20:00:00+00:00'
    # Gửi ngôn ngữ SAI so với nội dung: phải theo nội dung, không theo ô gửi lên.
    mismatch = client.post('/v1/positions', headers=headers(seed['hr']), json={
        **payload, 'jd_content': 'Mô tả tiếng Việt nhưng khai tiếng Anh', 'jd_language_code': 'en'})
    assert mismatch.status_code == 201, mismatch.text
    with engine.connect() as conn:
        assert conn.execute(text('SELECT language_code FROM app_private.jd_versions WHERE position_id=:p'), {'p': mismatch.json()['position_id']}).scalar_one() == 'vi'
    assert client.post('/v1/positions', headers=headers(seed['hr']), json={**payload, 'jd_content': '   '}).status_code == 400
    assert client.post('/v1/positions', headers=headers(seed['hr']), json={**payload, 'jd_language_code': 'fr'}).status_code == 422
    assert client.post('/v1/positions', headers=headers(seed['hr']), json={**payload, 'application_deadline_at': '2031-01-01T03:00:00'}).status_code == 400


def test_position_creation_rolls_back_jd_assignment_and_sequence_on_database_failure(client, seed):
    department_id = create_test_department()
    with engine.begin() as conn:
        conn.execute(text('''CREATE FUNCTION app_private.test_reject_hm_assignment() RETURNS trigger AS $$
            BEGIN IF NEW.position_role='HIRING_MANAGER' AND EXISTS (SELECT 1 FROM app_private.positions WHERE position_id=NEW.position_id AND title='UX rollback test')
              THEN RAISE EXCEPTION 'synthetic rollback' USING ERRCODE='23514'; END IF; RETURN NEW; END $$ LANGUAGE plpgsql'''))
        conn.execute(text('CREATE TRIGGER test_reject_hm_assignment BEFORE INSERT ON app_private.position_assignments FOR EACH ROW EXECUTE FUNCTION app_private.test_reject_hm_assignment()'))
    payload = {'department_id': department_id, 'title': 'UX rollback test', 'jd_content': 'JD synthetic', 'hiring_manager_user_id': seed['hm'], 'jd_language_code': 'vi'}
    try:
        result = client.post('/v1/positions', headers=headers(seed['hr']), json=payload)
        assert result.status_code == 409, result.text
        with engine.connect() as conn:
            assert conn.execute(text("SELECT COUNT(*) FROM app_private.positions WHERE title='UX rollback test'")).scalar_one() == 0
            assert conn.execute(text('SELECT next_sequence FROM app_private.departments WHERE department_id=:d'), {'d': department_id}).scalar_one() == 1
            assert conn.execute(text("SELECT COUNT(*) FROM app_private.jd_versions WHERE content_text='JD synthetic' AND language_code='vi'")).scalar_one() == 0
        result = client.post('/v1/positions', headers=headers(seed['hr']), json={**payload, 'title': 'UX retry after rollback'})
        assert result.status_code == 201 and result.json()['position_code'] == 'REQ-IT-001', result.text
    finally:
        with engine.begin() as conn:
            conn.execute(text('DROP TRIGGER test_reject_hm_assignment ON app_private.position_assignments'))
            conn.execute(text('DROP FUNCTION app_private.test_reject_hm_assignment()'))


def test_position_creation_is_idempotent_and_replays_the_same_position(client, seed):
    department_id = create_test_department()
    request_id = uid()
    payload = {"department_id": department_id, "title": "UX idempotent", "jd_content": "JD giả cho retry",
               "hiring_manager_user_id": seed['hm'], "jd_language_code": "vi", "request_id": request_id}
    first = client.post('/v1/positions', headers=headers(seed['hr']), json=payload)
    assert first.status_code == 201, first.text
    retry = client.post('/v1/positions', headers=headers(seed['hr']), json=payload)
    # A transport retry returns the original position rather than consuming another code.
    assert retry.status_code == 200 and retry.headers.get('Idempotent-Replay') == 'true'
    assert retry.json()['position_id'] == first.json()['position_id']
    with engine.connect() as conn:
        assert conn.execute(text("SELECT COUNT(*) FROM app_private.positions WHERE title='UX idempotent'")).scalar_one() == 1
        assert conn.execute(text('SELECT next_sequence FROM app_private.departments WHERE department_id=:d'), {'d': department_id}).scalar_one() == 2
        assert conn.execute(text('SELECT COUNT(*) FROM app_private.jd_versions WHERE content_text=:c'), {'c': payload['jd_content']}).scalar_one() == 1
        assert conn.execute(text('SELECT request_fingerprint FROM app_private.position_create_requests WHERE actor_user_id=:a AND request_id=:r'),
                            {'a': seed['hr'], 'r': request_id}).scalar_one() is not None
    conflict = client.post('/v1/positions', headers=headers(seed['hr']), json={**payload, 'title': 'UX idempotent changed'})
    assert conflict.status_code == 409, conflict.text
    # Another HR account cannot replay someone else's receipt, and a new key creates a new position.
    other_actor = client.post('/v1/positions', headers=headers(seed['hr2']), json={**payload, 'hiring_manager_user_id': seed['other']})
    assert other_actor.status_code in (201, 400, 403), other_actor.text
    fresh = client.post('/v1/positions', headers=headers(seed['hr']), json={**payload, 'request_id': uid(), 'title': 'UX idempotent copy'})
    assert fresh.status_code == 201 and fresh.json()['position_id'] != first.json()['position_id']
    assert fresh.json()['position_code'] != first.json()['position_code']


def test_position_creation_idempotency_hides_a_position_after_access_is_revoked(client, seed):
    department_id = create_test_department()
    request_id = uid()
    payload = {"department_id": department_id, "title": "UX access revocation", "jd_content": "JD giả",
               "hiring_manager_user_id": seed['hm'], "jd_language_code": "vi", "request_id": request_id}
    assert client.post('/v1/positions', headers=headers(seed['hr']), json=payload).status_code == 201
    with engine.begin() as conn:
        conn.execute(text("UPDATE app_private.position_assignments SET revoked_at=NOW() WHERE user_id=:u AND position_role='HR_RECRUITER'"), {'u': seed['hr']})
        conn.execute(text("UPDATE app_private.user_role_assignments SET revoked_at=NOW() WHERE user_id=:u AND role_code='HR_RECRUITER'"), {'u': seed['hr']})
    assert client.post('/v1/positions', headers=headers(seed['hr']), json=payload).status_code == 403
    # An unrelated HR still needs a valid Hiring Manager assignment.
    assert client.post('/v1/positions', headers=headers(seed['hr2']), json={**payload, 'request_id': uid(), 'hiring_manager_user_id': seed['other']}).status_code == 400


def test_concurrent_position_creation_keeps_department_codes_unique(client, seed):
    from concurrent.futures import ThreadPoolExecutor
    department_id = create_test_department()
    payload = {'department_id': department_id, 'title': 'Concurrent synthetic', 'jd_content': 'JD synthetic', 'hiring_manager_user_id': seed['hm'], 'jd_language_code': 'vi'}
    def create(_):
        with TestClient(app) as local_client:
            response = local_client.post('/v1/positions', headers=headers(seed['hr']), json=payload)
            return response.status_code, response.json()
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(create, range(4)))
    assert [status for status, _ in results] == [201] * 4, results
    assert sorted(data['position_code'] for _, data in results) == [f'REQ-IT-{n:03}' for n in range(1, 5)]
    with engine.connect() as conn:
        assert conn.execute(text('SELECT next_sequence FROM app_private.departments WHERE department_id=:d'), {'d': department_id}).scalar_one() == 5


def test_open_positions_kpi_ignores_a_position_whose_deadline_passed(client, seed):
    """KPI "Vị trí đang mở" trên Postgres thật: hạn ứng tuyển phải lọt ra khỏi CTE.

    Đây là test bắt lỗi nếu ai đó quên thêm ``application_deadline_at`` vào
    ``visible_positions``: khi đó mọi deadline đọc ra None và vị trí quá hạn vẫn
    bị tính là đang mở.
    """
    with engine.begin() as conn:
        deadline = conn.execute(
            text("SELECT now() - interval '1 day' FROM app_private.positions WHERE position_id = :id"),
            {"id": seed["pos"]},
        ).scalar_one()
        conn.execute(
            text("UPDATE app_private.positions SET application_deadline_at = :d WHERE position_id = :id"),
            {"d": deadline, "id": seed["pos"]},
        )

    body = client.get("/v1/dashboard/summary", headers=headers(seed["hr"])).json()

    assert body["open_positions"] == 0, "hạn đã qua thì cổng đã đóng, không còn là đang mở"
    assert body["open_positions_deadline_passed"] == 1


def test_work_queue_reports_a_passed_deadline_and_waiting_times(client, seed):
    """Hạn đã qua sinh việc ưu tiên cao; tuổi hồ sơ đọc từ a.created_at thật."""
    with engine.begin() as conn:
        conn.execute(
            text("UPDATE app_private.positions SET application_deadline_at = now() - interval '2 days' WHERE position_id = :id"),
            {"id": seed["pos"]},
        )
        conn.execute(
            text("UPDATE app_private.applications SET created_at = now() - interval '12 days' WHERE application_id = :id"),
            {"id": seed["app"]},
        )
        # Tiêu chí phải được duyệt thì Deadline mới thành việc của HR.
        conn.execute(
            text("UPDATE app_private.criteria_versions SET status = 'APPROVED' WHERE criteria_version_id = :id"),
            {"id": seed["cv"]},
        )

    body = client.get("/v1/dashboard/work-queue", headers=headers(seed["hr"])).json()
    deadline_items = [item for item in body["items"] if item["type"].startswith("POSITION_DEADLINE_")]

    assert [item["type"] for item in deadline_items] == ["POSITION_DEADLINE_PASSED"]
    assert deadline_items[0]["priority"] == "HIGH"
    assert deadline_items[0]["days_left"] == -2
    assert body["summary"]["positions_deadline_passed"] == 1
    assert body["summary"]["applications_waiting_over_threshold"] == 1
    assert body["summary"]["oldest_waiting_days"] == 12


def test_hr_settings_round_trip_and_reach_the_work_queue(client, seed):
    """Bảng settings thật trên Postgres: đọc, ghi, validate và ảnh hưởng tới work queue."""
    # Chỉ ADMIN đọc/ghi được: HR_RECRUITER chưa có role ADMIN bị từ chối ở cả hai.
    assert client.get("/v1/admin/settings", headers=headers(seed["hr"])).status_code == 403
    assert client.patch(
        "/v1/admin/settings/deadline_soon_days", headers=headers(seed["hr"]), json={"value": 5}
    ).status_code == 403

    with engine.begin() as conn:
        conn.execute(
            text("INSERT INTO app_private.user_role_assignments(user_id, role_code) VALUES (:id, 'ADMIN')"),
            {"id": seed["hr"]},
        )
        conn.execute(
            text("UPDATE app_private.positions SET application_deadline_at = now() + interval '10 days' WHERE position_id = :id"),
            {"id": seed["pos"]},
        )
        conn.execute(
            text("UPDATE app_private.criteria_versions SET status = 'APPROVED' WHERE criteria_version_id = :id"),
            {"id": seed["cv"]},
        )

    def deadline_items():
        queue = client.get("/v1/dashboard/work-queue", headers=headers(seed["hr"])).json()
        return [i["type"] for i in queue["items"] if i["type"].startswith("POSITION_DEADLINE_")]

    # 10 ngày nữa mới hết hạn: với ngưỡng 7 thì chưa có việc.
    assert deadline_items() == []

    saved = client.patch(
        "/v1/admin/settings/deadline_soon_days", headers=headers(seed["hr"]), json={"value": 14}
    )
    assert saved.status_code == 200, saved.text
    assert saved.json()["value"] == 14 and saved.json()["previous_value"] == 7

    # Ngưỡng 14 làm vị trí còn 10 ngày thành "sắp hết hạn", không cần deploy.
    assert deadline_items() == ["POSITION_DEADLINE_SOON"]
    queue = client.get("/v1/dashboard/work-queue", headers=headers(seed["hr"])).json()
    assert queue["summary"]["deadline_soon_days"] == 14, "API phải nói ngưỡng đang áp dụng"

    # Ngoài khoảng: 400 kèm thông điệp nêu khoảng, và không ghi gì.
    too_big = client.patch(
        "/v1/admin/settings/deadline_soon_days", headers=headers(seed["hr"]), json={"value": 61}
    )
    assert too_big.status_code == 400
    assert "1–60" in too_big.json()["detail"]
    after = {item["key"]: item["value"] for item in client.get("/v1/admin/settings", headers=headers(seed["hr"])).json()["settings"]}
    assert after["deadline_soon_days"] == 14, "400 thì không được ghi gì"

    # Mặc định đọc lên từ migration, không phải từ hằng số trong code.
    by_key = {item["key"]: item for item in client.get("/v1/admin/settings", headers=headers(seed["hr"])).json()["settings"]}
    assert by_key["deadline_soon_days"]["value"] == 14, "giá trị vừa lưu phải là giá trị đọc lại được"
    assert by_key["waiting_attention_days"]["value"] == 7
    assert by_key["waiting_attention_days"]["min"] == 1 and by_key["waiting_attention_days"]["max"] == 90

    # Khoá lạ: 400, không tạo dòng mới.
    unknown = client.patch(
        "/v1/admin/settings/not_a_setting", headers=headers(seed["hr"]), json={"value": 1}
    )
    assert unknown.status_code == 400

    with engine.connect() as conn:
        audit = conn.execute(text("""
            SELECT metadata FROM app_private.audit_events
            WHERE action_type = 'UPDATE_APP_SETTING' ORDER BY created_at DESC LIMIT 1
        """)).scalar_one()
        # jsonb: SQLAlchemy trả dict, nhưng chấp nhận cả chuỗi JSON để test không
        # phụ thuộc vào driver.
        record = audit if isinstance(audit, dict) else json.loads(audit)
        assert record["key"] == "deadline_soon_days"
        assert record["from"] == 7 and record["to"] == 14, "nhật ký phải ghi cả giá trị cũ và mới"


def test_hr_can_verify_a_criterion_and_the_queue_closes(client, seed):
    """HR xác minh bằng chứng trên Postgres thật: append-only, có audit, và hàng đợi đóng.

    Đây là lỗ hổng nghiệp vụ mà UX-02 đóng lại: trước đó không có endpoint/bảng/nút
    nào ghi nhận HR đã kiểm, nên hồ sơ chỉ rời hàng đợi "Cần xác minh" bằng cách loại
    hoặc chuyển sang phỏng vấn — tức HR bị ép ra quyết định tuyển dụng để dọn việc kỹ thuật.
    """
    with engine.begin() as conn:
        conn.execute(text("UPDATE app_private.criteria_versions SET status='APPROVED' WHERE criteria_version_id=:id"), {"id": seed["cv"]})
        document, profile, assessment = uid(), uid(), uid()
        conn.execute(text("""INSERT INTO app_private.application_documents(document_id,application_id,bucket,storage_path,original_filename,mime_type,size_bytes,file_processing_status)
            VALUES (:doc,:app,'cv-originals','synthetic','synthetic.pdf','application/pdf',100,'COMPLETED')"""),
                     {"doc": document, "app": seed["app"]})
        conn.execute(text("INSERT INTO app_private.profile_versions(profile_version_id,application_id,source_document_id,version_number,status) VALUES (:id,:app,:doc,1,'COMPLETED')"),
                     {"id": profile, "app": seed["app"], "doc": document})
        # Flagged so the row lands in the queue; coverage is high, which isolates
        # the cause to the flag rather than to the 0.7 threshold.
        conn.execute(text("""INSERT INTO app_private.assessment_runs(assessment_id,position_id,application_id,jd_version_id,criteria_version_id,profile_version_id,status,matching_status,evidence_coverage)
            VALUES (:id,:pos,:app,:jd,:cv,:profile,'COMPLETED','NEEDS_HR_VERIFICATION',0.95)"""),
                     {"id": assessment, "pos": seed["pos"], "app": seed["app"], "jd": seed["jd"], "cv": seed["cv"], "profile": profile})
        result_id = conn.execute(text("""INSERT INTO app_private.criterion_assessment_results(assessment_id,criterion_id,outcome,score,requires_hr_verification)
            VALUES (:assessment,:criterion,'UNCLEAR',NULL,TRUE) RETURNING result_id"""),
                                 {"assessment": assessment, "criterion": seed["criterion"]}).scalar_one()

    def queue_summary():
        return client.get("/v1/dashboard/work-queue", headers=headers(seed["hr"])).json()["summary"]

    before = queue_summary()
    assert before["applications_needing_verification"] == 1, before
    assert before["applications_verification_complete"] == 0, before

    # A rejection without a reason is refused before it reaches the table.
    assert client.post(
        f"/v1/assessments/results/{result_id}/review", headers=headers(seed["hr"]),
        json={"decision": "REJECTED"},
    ).status_code == 422

    # A hiring manager without an HR role on this position must not decide this.
    assert client.post(
        f"/v1/assessments/results/{result_id}/review", headers=headers(seed["hm"]),
        json={"decision": "CONFIRMED"},
    ).status_code == 403

    created = client.post(
        f"/v1/assessments/results/{result_id}/review", headers=headers(seed["hr"]),
        json={"decision": "REJECTED", "comment": "CV chỉ ghi 'lead', không có quy mô nhóm."},
    )
    assert created.status_code == 201, created.text
    first = created.json()
    assert first["decision"] == "REJECTED"
    assert first["comment"] == "CV chỉ ghi 'lead', không có quy mô nhóm."

    # The engine's own verdict is untouched: HR's decision is a second layer.
    with engine.begin() as conn:
        assert conn.execute(text("SELECT outcome FROM app_private.criterion_assessment_results WHERE result_id=:id"),
                            {"id": result_id}).scalar_one() == "UNCLEAR"
        assert conn.execute(text("SELECT count(*) FROM app_private.hr_criterion_reviews WHERE result_id=:id"),
                            {"id": result_id}).scalar_one() == 1
        # Status must never move because of a verification.
        assert conn.execute(text("SELECT application_status FROM app_private.applications WHERE application_id=:id"),
                            {"id": seed["app"]}).scalar_one() == "NEW"
        audit = conn.execute(text("""SELECT action_type, object_type, outcome FROM app_private.audit_events
            WHERE action_type='HR_EVIDENCE_REVIEW' AND object_id=:id"""), {"id": str(result_id)}).mappings().all()
    assert len(audit) == 1
    assert dict(audit[0]) == {"action_type": "HR_EVIDENCE_REVIEW", "object_type": "CRITERION_RESULT", "outcome": "SUCCESS"}

    # Every flagged criterion is reviewed -> the application leaves the queue, and
    # it is accounted for as finished work rather than disappearing.
    after = queue_summary()
    assert after["applications_needing_verification"] == 0, after
    assert after["applications_verification_complete"] == 1, after

    # A second look is a new row, not an overwrite.
    second = client.post(
        f"/v1/assessments/results/{result_id}/review", headers=headers(seed["hr"]),
        json={"decision": "CONFIRMED"},
    )
    assert second.status_code == 201
    with engine.begin() as conn:
        assert conn.execute(text("SELECT count(*) FROM app_private.hr_criterion_reviews WHERE result_id=:id"),
                            {"id": result_id}).scalar_one() == 2

    # The assessment response carries the reviews, newest first, so the profile can
    # show the decision without a second request per criterion.
    detail = client.get(f"/v1/applications/{seed['app']}", headers=headers(seed["hr"])).json()
    results = detail["latest_assessment"]["criterion_results"]
    assert [str(r["result_id"]) for r in results] == [str(result_id)], "result_id must reach the client"
    # Newest first: the confirmation, then the original rejection.
    assert [r["decision"] for r in results[0]["hr_reviews"]] == ["CONFIRMED", "REJECTED"]
    assert detail["application_status"] == "NEW"


# ---------------------------------------------------------------------------
# Rubric approval must leave a re-assessment behind
#
# Approving a new rubric makes the previous rubric SUPERSEDED, and every ranking
# query pins to the *latest APPROVED* rubric — so the old ranking rows vanish
# from the screen with no notice and no re-score. Uploads already assess and
# rank themselves (`_process_cv_batch` → `_run_assessments` → `_generate_ranking`),
# so approval was the only door left open. These tests drive the real endpoint
# and assert the `operations` row the worker will pick up.
# ---------------------------------------------------------------------------

def _draft_version(seed, *, version_number: int):
    """Một bộ tiêu chí DRAFT của vị trí đã có JD, đủ để duyệt."""
    version_id, item_id = uid(), uid()
    with engine.begin() as conn:
        conn.execute(text("""
            INSERT INTO app_private.criteria_versions
                (criteria_version_id, position_id, jd_version_id, version_number, status)
            VALUES (:id, :pos, :jd, :num, 'DRAFT')
        """), {"id": version_id, "pos": seed["pos"], "jd": seed["jd"], "num": version_number})
        conn.execute(text("""
            INSERT INTO app_private.criteria_items
                (criterion_id, criteria_version_id, name, description, category, weight_in_group, display_order)
            VALUES (:id, :version, 'Python', 'Kinh nghiệm Python', 'MUST_HAVE', 100, 1)
        """), {"id": item_id, "version": version_id})
    return version_id



def _approve(client, seed, version_id):
    """Duyệt hai bước HR → HM, đúng đường mà giao diện dùng.

    HR Recruiter không được duyệt trực tiếp (403), nên dùng DIRECT_APPROVE
    trong test này sẽ kiểm nhầm một cánh cửa quyền chứ không kiểm việc chấm lại.
    """
    first = client.post(f"/v1/criteria/{version_id}/approve",
                        headers=headers(seed["hr"]), json={"action": "APPROVE"})
    assert first.status_code == 200, first.text
    assert first.json()["status"] == "PENDING_HM_APPROVAL", first.text
    second = client.post(f"/v1/criteria/{version_id}/approve",
                         headers=headers(seed["hm"]), json={"action": "APPROVE"})
    assert second.status_code == 200, second.text
    assert second.json()["status"] == "APPROVED", second.text
    return second


def _rerun_operations(criteria_version_id):
    with engine.connect() as conn:
        return conn.execute(text("""
            SELECT operation_id, capability, status, requested_by
            FROM app_private.operations WHERE idempotency_key = :key
        """), {"key": f"rerubric:{criteria_version_id}"}).mappings().all()


def test_approving_a_rubric_queues_a_reassessment(client, seed):
    """Đây là điểm gãy: rubric mới được duyệt nhưng không ai chấm lại."""
    version_id = _draft_version(seed, version_number=107)
    _approve(client, seed, version_id)

    [operation] = _rerun_operations(version_id)
    assert operation["capability"] == "ASSESSMENT", (
        "phải là ASSESSMENT: worker chạy chấm điểm rồi tự xếp hạng trong cùng "
        "operation, nên một RANKING riêng sẽ chỉ xếp lại các điểm cũ"
    )
    assert operation["status"] == "PENDING", "worker chỉ nhặt PENDING/PROCESSING"
    # Người duyệt bước cuối (HM) là người thật sự làm rubric thành APPROVED,
    # nên họ là người "yêu cầu" lượt chấm lại — không phải HR đã duyệt trước đó.
    assert str(operation["requested_by"]) == str(seed["hm"])


def test_a_queued_rerun_does_not_block_the_next_approval(client, seed):
    """Lượt chấm lại do chính đường duyệt tạo ra không được chặn đường duyệt.

    Đây là lỗi bắt được khi viết test này: guard 409 chống "đổi rubric giữa lúc
    đang chấm" khớp *mọi* operation PENDING, nên lượt chấm lại vừa được xếp ở
    lần duyệt trước làm lần duyệt sau bị từ chối — tự khoá mình.
    """
    first_version = _draft_version(seed, version_number=108)
    _approve(client, seed, first_version)
    assert len(_rerun_operations(first_version)) == 1

    # Lượt chấm lại còn PENDING. Bộ tiêu chí kế tiếp vẫn phải duyệt được.
    second_version = _draft_version(seed, version_number=109)
    second = client.post(f"/v1/criteria/{second_version}/approve",
                         headers=headers(seed["hr"]), json={"action": "APPROVE"})
    assert second.status_code == 200, (
        "lượt chấm lại của lần duyệt trước đang PENDING đã chặn lần duyệt này: " + second.text)
    assert second.json()["status"] == "PENDING_HM_APPROVAL"


def test_a_real_inflight_operation_still_blocks_approval(client, seed):
    """Nới guard phải hẹp: chấm CV đang chạy vẫn phải chặn đổi rubric."""
    version_id = _draft_version(seed, version_number=110)
    with engine.begin() as conn:
        conn.execute(text("""
            INSERT INTO app_private.operations (position_id, capability, status)
            VALUES (:pos, 'CV_PROCESSING', 'PENDING')
        """), {"pos": seed["pos"]})
    def approve(user):
        return client.post(f"/v1/criteria/{version_id}/approve",
                           headers=headers(seed[user]), json={"action": "APPROVE"})

    # Guard gắn với bước làm rubric thành APPROVED — bước HM. HR vẫn duyệt
    # trước được (chưa có gì đổi), rồi HM bị chặn.
    hr_step = approve("hr")
    assert hr_step.status_code == 200 and hr_step.json()["status"] == "PENDING_HM_APPROVAL", hr_step.text
    hm_step = approve("hm")
    assert hm_step.status_code == 409, (
        "đang chấm CV mà cho đổi rubric thì lượt chấm đang chạy sẽ dùng bộ tiêu chí khác "
        "với bộ mà nó ghi vào ranking — đúng thứ guard này sinh ra để chặn")
    assert "đang xử lý" in hm_step.json()["detail"]


def test_rejecting_a_rubric_queues_nothing(client, seed):
    """Từ chối không đổi bộ đang dùng, nên không có gì để chấm lại."""
    version_id = _draft_version(seed, version_number=109)
    response = client.post(f"/v1/criteria/{version_id}/approve",
                           headers=headers(seed["hr"]),
                           json={"action": "REJECT", "comment": "Thiếu tiêu chí bắt buộc"})
    assert response.status_code == 200, response.text
    assert _rerun_operations(version_id) == []


def test_two_rubrics_get_two_separate_reruns(client, seed):
    """Rubric 100 rồi rubric 101: mỗi bộ là một lượt chấm, không gộp."""
    first_version = _draft_version(seed, version_number=110)
    _approve(client, seed, first_version)

    second_version = _draft_version(seed, version_number=111)
    _approve(client, seed, second_version)

    assert len(_rerun_operations(first_version)) == 1
    assert len(_rerun_operations(second_version)) == 1


def test_the_worker_can_pick_the_operation_up(client, seed):
    """Dòng vừa ghi phải lọt bộ lọc của worker, nếu không nó nằm đó mãi."""
    version_id = _draft_version(seed, version_number=112)
    _approve(client, seed, version_id)

    with engine.connect() as conn:
        picked = conn.execute(text("""
            SELECT operation_id FROM app_private.operations
            WHERE status IN ('PENDING', 'PROCESSING')
              AND capability IN ('CV_PROCESSING', 'ASSESSMENT', 'RANKING')
              AND operation_id = (SELECT operation_id FROM app_private.operations
                                  WHERE idempotency_key = :key)
        """), {"key": f"rerubric:{version_id}"}).first()
    assert picked is not None, "worker nhặt theo capability; lệch tên là operation chết trong hàng đợi"


def test_the_response_tells_the_ui_a_rerun_started(client, seed):
    """Không trả về id thì giao diện không biết vì sao bảng xếp hạng trống."""
    version_id = _draft_version(seed, version_number=113)
    response = _approve(client, seed, version_id)
    assert response.json().get("rerun_operation_id"), (
        "giao diện cần biết có lượt chấm lại đang chạy thay vì hiện danh sách rỗng"
    )


def test_upload_supersedes_a_pending_rerun_instead_of_being_blocked(client, seed):
    """Upload phải đi tiếp, và lượt chấm lại đang chờ phải biến mất.

    Lỗi bắt được khi chạy cả bộ: guard 409 của upload khớp mọi operation
    PENDING, nên vừa duyệt rubric xong là không tải được CV nữa — trong khi
    upload tự chấm mọi CV kèm rubric hiện hành, tức là nó *chính là* lượt chấm
    lại. Chặn nó là chặn đúng việc cần làm.
    """
    import io

    from docx import Document

    version_id = _draft_version(seed, version_number=114)
    _approve(client, seed, version_id)
    assert len(_rerun_operations(version_id)) == 1

    document = Document()
    document.add_paragraph("Lập trình viên Python, 5 năm kinh nghiệm.")
    content = io.BytesIO()
    document.save(content)
    upload = client.post(f"/v1/applications/upload-batch/{seed['pos']}",
                         headers=headers(seed["hr"]),
                         files={"files": ("candidate.docx", content.getvalue())})
    assert upload.status_code == 202, (
        "upload bị chặn bởi lượt chấm lại mà chính nó sẽ thực hiện: " + upload.text)
    assert _rerun_operations(version_id) == [], (
        "lượt chấm lại phải được dọn, không để chạy chồng lên lượt chấm của upload")


def test_a_real_upload_inflight_still_blocks_a_second_upload(client, seed):
    """Nới guard phải hẹp: đang nhận CV thì vẫn phải chặn nhận thêm lô nữa."""
    # Vị trí phải có rubric APPROVED trước, nếu không upload trả 400 (chưa
    # duyệt tiêu chí) và test này kiểm nhầm cửa.
    _approve(client, seed, _draft_version(seed, version_number=115))
    with engine.begin() as conn:
        conn.execute(text("""
            INSERT INTO app_private.operations (position_id, capability, status)
            VALUES (:pos, 'CV_PROCESSING', 'PENDING')
        """), {"pos": seed["pos"]})
    upload = client.post(f"/v1/applications/upload-batch/{seed['pos']}",
                         headers=headers(seed["hr"]),
                         files={"files": ("candidate.docx", b"not-a-real-docx")})
    assert upload.status_code == 409


def test_confirming_evidence_recomputes_and_publishes_a_rank(client, seed):
    """Xác nhận bằng chứng phải đổi độ phủ, trạng thái và số thứ hạng.

    Trước đây `/review` chỉ ghi `hr_criterion_reviews`: hàng đợi trên dashboard
    đóng nhưng hồ sơ vẫn 0 hạng và vẫn báo "cần xác minh" ở mọi chỗ khác.
    """
    from app.core.config import settings

    with engine.begin() as conn:
        conn.execute(text("UPDATE app_private.criteria_versions SET status='APPROVED' WHERE criteria_version_id=:id"), {"id": seed["cv"]})
        document, profile, assessment = uid(), uid(), uid()
        conn.execute(text("""INSERT INTO app_private.application_documents(document_id,application_id,bucket,storage_path,original_filename,mime_type,size_bytes,file_processing_status)
            VALUES (:doc,:app,'cv-originals','synthetic','synthetic.pdf','application/pdf',100,'COMPLETED')"""),
                     {"doc": document, "app": seed["app"]})
        conn.execute(text("INSERT INTO app_private.profile_versions(profile_version_id,application_id,source_document_id,version_number,status) VALUES (:id,:app,:doc,1,'COMPLETED')"),
                     {"id": profile, "app": seed["app"], "doc": document})
        # Độ phủ dưới ngưỡng: hồ sơ chưa từng được xếp hạng.
        conn.execute(text("""INSERT INTO app_private.assessment_runs(assessment_id,position_id,application_id,jd_version_id,criteria_version_id,profile_version_id,status,matching_status,matching_score,evidence_coverage)
            VALUES (:id,:pos,:app,:jd,:cv,:profile,'COMPLETED','NEEDS_HR_VERIFICATION',80,0.40)"""),
                     {"id": assessment, "pos": seed["pos"], "app": seed["app"], "jd": seed["jd"],
                      "cv": seed["cv"], "profile": profile})
        result_id = conn.execute(text("""INSERT INTO app_private.criterion_assessment_results(assessment_id,criterion_id,outcome,score,requires_hr_verification)
            VALUES (:assessment,:criterion,'UNCLEAR',NULL,TRUE) RETURNING result_id"""),
                                 {"assessment": assessment, "criterion": seed["criterion"]}).scalar_one()

    before = client.get(f"/v1/applications/{seed['app']}", headers=headers(seed["hr"])).json()["latest_assessment"]
    assert float(before["evidence_coverage"]) < settings.MIN_EVIDENCE_COVERAGE
    assert client.get(f"/v1/assessments/ranking/latest/{seed['pos']}", headers=headers(seed["hr"])).json() == []

    created = client.post(
        f"/v1/assessments/results/{result_id}/review", headers=headers(seed["hr"]),
        json={"decision": "CONFIRMED"},
    )
    assert created.status_code == 201, created.text
    body = created.json()
    # Response mang con số mới — giao diện không phải gọi lại ba endpoint.
    assert body["matching_status"] == "MEETS_MANDATORY"
    assert float(body["evidence_coverage"]) == 1.0

    after = client.get(f"/v1/applications/{seed['app']}", headers=headers(seed["hr"])).json()["latest_assessment"]
    assert after["matching_status"] == "MEETS_MANDATORY"
    assert float(after["evidence_coverage"]) == 1.0
    assert after["coverage_threshold"] == settings.MIN_EVIDENCE_COVERAGE

    ranking = client.get(f"/v1/assessments/ranking/latest/{seed['pos']}", headers=headers(seed["hr"])).json()
    row = next(item for item in ranking if item["application_id"] == seed["app"])
    assert row["rank_number"] == 1, "hồ sơ đã đủ độ phủ thì phải có số thứ hạng ngay"
    assert row["coverage_threshold"] == settings.MIN_EVIDENCE_COVERAGE
    assert row["needs_verification"] is False

    with engine.connect() as conn:
        assert conn.execute(text("SELECT requires_hr_verification FROM app_private.criterion_assessment_results WHERE result_id=:id"),
                            {"id": result_id}).scalar_one() is False


def test_a_review_survives_a_reassessment(client, seed, tmp_path, monkeypatch):
    """Review của HR phải theo hồ sơ sang assessment mới.

    Review gắn với `result_id`; mỗi lần chấm lại sinh dòng kết quả mới. Không chép
    sang thì HR vừa xác nhận xong, máy chấm lại, và hồ sơ quay về hàng "cần xác
    minh" cho đúng việc vừa trả lời.
    """
    from app.core.config import settings
    from app.schemas.criteria import CriterionRating
    from app.services.matching import matching_engine
    from app.workers.processor import llm_client, worker

    monkeypatch.setattr(settings, "LOCAL_STORAGE_PATH", str(tmp_path))
    monkeypatch.setitem(matching_engine.SCORE_MAP, CriterionRating.STRONG_MATCH, 95)

    async def extract(**kwargs):
        return {"education": [], "work_history": [], "skills": ["Python"], "certifications": []}

    async def match(**kwargs):
        return {"findings": [{
            "criterion_id": kwargs["rubric"][0]["criterion_id"], "outcome": "STRONG_MATCH",
            "confidence": .9, "confidence_band": "HIGH",
            "evidence": {"verbatim_quote": "Developed Python systems for five years", "page_number": 1},
        }]}

    monkeypatch.setattr(llm_client, "extract_candidate_profile", extract)
    monkeypatch.setattr(llm_client, "match_criterion_evidence", match)
    document = Document()
    document.add_paragraph("Developed Python systems for five years. test@example.com")
    content = io.BytesIO()
    document.save(content)

    with engine.begin() as conn:
        conn.execute(text("UPDATE app_private.criteria_versions SET status='APPROVED' WHERE criteria_version_id=:id"), {"id": seed["cv"]})
    response = client.post(
        f"/v1/applications/upload-batch/{seed['pos']}", headers=headers(seed["hr"]),
        files=[("files", ("candidate.docx", content.getvalue(), "application/octet-stream"))],
    )
    assert response.status_code == 202, response.text
    worker._process_pending_operations()

    with engine.connect() as conn:
        app_id = str(conn.execute(text("""SELECT application_id FROM app_private.cv_batch_items
            WHERE batch_id=(SELECT batch_id FROM app_private.cv_batches WHERE operation_id=:op)
              AND application_id IS NOT NULL"""), {"op": response.json()["operation_id"]}).scalar_one())
        first_result = str(conn.execute(text("""SELECT r.result_id FROM app_private.criterion_assessment_results r
            JOIN app_private.assessment_runs ar ON ar.assessment_id = r.assessment_id
            WHERE ar.application_id=:app AND ar.status='COMPLETED'"""), {"app": app_id}).scalar_one())

    reviewed = client.post(
        f"/v1/assessments/results/{first_result}/review", headers=headers(seed["hr"]),
        json={"decision": "CONFIRMED"},
    )
    assert reviewed.status_code == 201, reviewed.text

    # Đổi ngưỡng phủ làm fingerprint đổi ⇒ lần chấm lại thật sự tạo assessment mới
    # (cùng CV thì hệ thống tái sử dụng assessment cũ, và review đương nhiên còn).
    monkeypatch.setattr(settings, "MIN_EVIDENCE_COVERAGE", 0.6)
    with engine.begin() as conn:
        conn.execute(text("""UPDATE app_private.application_documents SET file_processing_status='NEEDS_HR_REVIEW'
            WHERE application_id=:app"""), {"app": app_id})
    queued = client.post(f"/v1/applications/{app_id}/reprocess", headers=headers(seed["hr"]))
    assert queued.status_code == 202, queued.text
    worker._process_pending_operations()

    with engine.connect() as conn:
        assessments = [str(row) for row in conn.execute(text("""SELECT assessment_id FROM app_private.assessment_runs
            WHERE application_id=:app AND status='COMPLETED' ORDER BY created_at DESC, assessment_id DESC"""),
            {"app": app_id}).scalars().all()]
        assert len(assessments) == 2, assessments
        rows = conn.execute(text("""SELECT r.result_id, rv.decision, rv.reviewed_by
            FROM app_private.criterion_assessment_results r
            LEFT JOIN app_private.hr_criterion_reviews rv ON rv.result_id = r.result_id
            WHERE r.assessment_id=:assessment"""), {"assessment": assessments[0]}).mappings().all()
        assert len(rows) == 1
        assert rows[0]["decision"] == "CONFIRMED", "review phải sống qua lần chấm lại"
        assert str(rows[0]["reviewed_by"]) == seed["hr"], "không được đổi người đã xem"
        assert str(rows[0]["result_id"]) != first_result, "review mới phải trỏ tới kết quả mới"


def test_two_reviews_update_one_ranking_snapshot_instead_of_publishing_more(client, seed):
    """Mỗi cú bấm của HR không được sinh thêm một `ranking_runs`.

    Ảnh chụp là của (vị trí × phiên bản rubric); sửa nó tại chỗ. Nếu mỗi cú bấm
    tạo một lần chạy mới, lịch sử xếp hạng đầy những bản chỉ khác nhau một dòng
    và mỗi bản lại được coi là "đã công bố".
    """
    second_criterion = uid()
    with engine.begin() as conn:
        conn.execute(text("UPDATE app_private.criteria_versions SET status='APPROVED' WHERE criteria_version_id=:id"), {"id": seed["cv"]})
        conn.execute(text("""INSERT INTO app_private.criteria_items(criterion_id,criteria_version_id,name,description,category,weight_in_group,display_order)
            VALUES (:id,:cv,'SQL','SQL experience','MUST_HAVE',100,2)"""),
                     {"id": second_criterion, "cv": seed["cv"]})
        document, profile, assessment = uid(), uid(), uid()
        conn.execute(text("""INSERT INTO app_private.application_documents(document_id,application_id,bucket,storage_path,original_filename,mime_type,size_bytes,file_processing_status)
            VALUES (:doc,:app,'cv-originals','synthetic','synthetic.pdf','application/pdf',100,'COMPLETED')"""),
                     {"doc": document, "app": seed["app"]})
        conn.execute(text("INSERT INTO app_private.profile_versions(profile_version_id,application_id,source_document_id,version_number,status) VALUES (:id,:app,:doc,1,'COMPLETED')"),
                     {"id": profile, "app": seed["app"], "doc": document})
        conn.execute(text("""INSERT INTO app_private.assessment_runs(assessment_id,position_id,application_id,jd_version_id,criteria_version_id,profile_version_id,status,matching_status,evidence_coverage)
            VALUES (:id,:pos,:app,:jd,:cv,:profile,'COMPLETED','NEEDS_HR_VERIFICATION',0.00)"""),
                     {"id": assessment, "pos": seed["pos"], "app": seed["app"], "jd": seed["jd"],
                      "cv": seed["cv"], "profile": profile})
        results = conn.execute(text("""INSERT INTO app_private.criterion_assessment_results(assessment_id,criterion_id,outcome,score,requires_hr_verification)
            VALUES (:assessment,:c1,'UNCLEAR',NULL,TRUE), (:assessment,:c2,'UNCLEAR',NULL,TRUE)
            RETURNING result_id"""), {"assessment": assessment, "c1": seed["criterion"],
                                     "c2": second_criterion}).scalars().all()

    def snapshot():
        with engine.connect() as conn:
            runs = conn.execute(text("""SELECT ranking_run_id FROM app_private.ranking_runs
                WHERE position_id=:pos ORDER BY created_at"""), {"pos": seed["pos"]}).scalars().all()
            items = conn.execute(text("""SELECT rank_number, evidence_coverage FROM app_private.ranking_items
                WHERE position_id=:pos AND application_id=:app"""),
                {"pos": seed["pos"], "app": seed["app"]}).mappings().all()
        return [str(run) for run in runs], items

    assert client.post(
        f"/v1/assessments/results/{results[0]}/review", headers=headers(seed["hr"]),
        json={"decision": "CONFIRMED"}).status_code == 201
    runs_after_first, items_after_first = snapshot()
    assert len(runs_after_first) == 1
    assert len(items_after_first) == 1, "một hồ sơ, một dòng trong ảnh chụp"
    assert float(items_after_first[0]["evidence_coverage"]) == 0.5
    assert items_after_first[0]["rank_number"] is None, "0.5 vẫn dưới ngưỡng phủ"

    assert client.post(
        f"/v1/assessments/results/{results[1]}/review", headers=headers(seed["hr"]),
        json={"decision": "CONFIRMED"}).status_code == 201
    runs_after_second, items_after_second = snapshot()

    assert runs_after_second == runs_after_first, "cùng một ảnh chụp, không sinh lần chạy mới"
    assert len(items_after_second) == 1, "cập nhật dòng cũ, không nhân bản"
    assert float(items_after_second[0]["evidence_coverage"]) == 1.0
    assert items_after_second[0]["rank_number"] == 1, "đủ phủ thì có hạng ngay trong ảnh chụp đó"


# ---------------------------------------------------------------------------
# C2: cột độ phủ bắt buộc phải được ghi thật, không chỉ tính trong bộ nhớ
#
# Test đơn vị ở `test_phase1_unit.py` kiểm phép tính. Ở đây kiểm đường ghi:
# giá trị phải nằm trên chính dòng `assessment_runs` mà worker tạo, nếu không
# thì mọi truy vấn của hàng đợi (lọc theo cột này) sẽ không bao giờ thấy gì.
# ---------------------------------------------------------------------------

def test_the_worker_records_mandatory_coverage_and_the_flag(client, seed, monkeypatch):
    """Worker phải ghi `mandatory_coverage` + `needs_mandatory_review`.

    Một must-have nặng 55% còn UNCLEAR, ba must-have còn lại và toàn bộ
    nice-to-have đều rõ:
      * coverage chung = 0.835  → qua ngưỡng 0.7
      * coverage must-have = 0.45 → dưới ngưỡng, phải có cờ
    Đây đúng là ca mà luật cũ xử sai: hồ sơ có 3/4 must-have rõ nhưng vẫn
    không được xếp hạng, và không cờ nào nói vì sao.
    """
    import io

    from docx import Document

    # Lấy từ module worker: đó là tên mà đường chấm thật sự tra tới, nên patch
    # vào đây mới có tác dụng (cùng cách các test khác trong file này làm).
    from app.workers.processor import llm_client, worker

    with engine.begin() as conn:
        conn.execute(text("UPDATE app_private.criteria_versions SET status='APPROVED' WHERE criteria_version_id=:id"),
                     {"id": seed["cv"]})
        # Trọng số 40/25/20/15 (tổng 100). Chọn 40% cho tiêu chí không trả lời
        # là có chủ ý, không phải tuỳ tiện:
        #
        #   cov must-have = 1 - 0.40 = 0.60   → DƯỚI ngưỡng (ca cần kiểm)
        #   cov chung     = 0.7*0.60 + 0.3*1.0 = 0.72  → TRÊN ngưỡng
        #
        # Đó là khoảng duy nhất tách được hai cổng. Với 30% thì must-have ra đúng
        # 0.70 (bằng ngưỡng, không dưới); với 45% thì coverage chung tụt còn 0.68
        # và cả hai cổng cùng chặn — test đỏ ở chỗ không nói được gì.
        conn.execute(text("UPDATE app_private.criteria_items SET weight_in_group=40 WHERE criterion_id=:id"),
                     {"id": seed["criterion"]})
        for index, (name, weight) in enumerate((("REST", 25), ("SQL", 20), ("Tests", 15)), start=2):
            conn.execute(text("""
                INSERT INTO app_private.criteria_items
                    (criterion_id, criteria_version_id, name, description, category, weight_in_group, display_order)
                VALUES (:id, :cv, :name, :name, 'MUST_HAVE', :w, :order)
            """), {"id": uid(), "cv": seed["cv"], "name": name, "w": weight, "order": index})
        conn.execute(text("""
            INSERT INTO app_private.criteria_items
                (criterion_id, criteria_version_id, name, description, category, weight_in_group, display_order)
            VALUES (:id, :cv, 'Docker', 'Docker', 'NICE_TO_HAVE', 100, 9)
        """), {"id": uid(), "cv": seed["cv"]})
        # Đọc id **bên trong** khối `with`: biến `conn` đóng khi ra khỏi đây, và
        # một cursor đọc sau đó trả rỗng — lỗi này từng làm test "không trả lời"
        # một tiêu chí mà thực ra chấm hết, nên assertion coverage đỏ một cách
        # khó hiểu.
        must_ids = [str(row[0]) for row in conn.execute(text("""
            SELECT criterion_id FROM app_private.criteria_items
            WHERE criteria_version_id=:cv AND category='MUST_HAVE' ORDER BY display_order
        """), {"cv": seed["cv"]})]
        nice_ids = [str(row[0]) for row in conn.execute(text("""
            SELECT criterion_id FROM app_private.criteria_items
            WHERE criteria_version_id=:cv AND category='NICE_TO_HAVE'
        """), {"cv": seed["cv"]})]

    # Tiêu chí nặng nhất (40% của nhóm bắt buộc) không có bằng chứng; phần còn lại khớp.
    #
    # Quan trọng: CV phải **không** chứa từ khoá của tiêu chí này. Worker chạy
    # `deterministic_matcher` trước mô hình, và rule sẽ tự chấm STRONG_MATCH khi
    # thấy từ khoá — đè lên `UNCLEAR` mà bản giả lập trả về. Lần đầu test này đỏ
    # vì đúng lý do đó (coverage must-have ra 1.0 chứ không phải 0.45).
    unanswered = must_ids[0]

    async def extract(**kwargs):
        return {"education": [], "work_history": [], "skills": ["Python"], "certifications": []}

    async def match(**kwargs):
        findings = []
        for criterion in kwargs["rubric"]:
            criterion_id = str(criterion["criterion_id"])
            if criterion_id == unanswered:
                findings.append({"criterion_id": criterion_id, "outcome": "UNCLEAR",
                                 "confidence": 0.3, "confidence_band": "LOW"})
            elif criterion_id in nice_ids:
                findings.append({"criterion_id": criterion_id, "outcome": "MATCH",
                                 "confidence": 0.9, "confidence_band": "HIGH",
                                 "evidence": {"verbatim_quote": "Docker deployment", "page_number": 1}})
            else:
                findings.append({"criterion_id": criterion_id, "outcome": "STRONG_MATCH",
                                 "confidence": 0.9, "confidence_band": "HIGH",
                                 "evidence": {"verbatim_quote": "Developed Python systems", "page_number": 1}})
        return {"findings": findings}

    monkeypatch.setattr(llm_client, "extract_candidate_profile", extract)
    monkeypatch.setattr(llm_client, "match_criterion_evidence", match)
    document = Document()
    # Câu này cố ý **không** nhắc tới từ khoá của tiêu chí `unanswered` (tiêu
    # chí "Python Application Development Experience"): tài liệu seed gắn tiêu
    # chí đó với từ khoá khác, và câu "Developed backend systems" vẫn làm rule
    # chấm được các tiêu chí còn lại.
    document.add_paragraph("Developed backend systems for five years. REST API and SQL and unit tests and Docker deployment.")
    content = io.BytesIO()
    document.save(content)
    upload = client.post(f"/v1/applications/upload-batch/{seed['pos']}", headers=headers(seed["hr"]),
                         files={"files": ("candidate.docx", content.getvalue())})
    assert upload.status_code == 202, upload.text
    worker._process_pending_operations()

    with engine.connect() as conn:
        row = conn.execute(text("""
            SELECT ar.evidence_coverage, ar.mandatory_coverage, ar.needs_mandatory_review,
                   ar.matching_status
            FROM app_private.assessment_runs ar
            JOIN app_private.cv_batch_items bi ON bi.application_id = ar.application_id
            JOIN app_private.cv_batches b ON b.batch_id = bi.batch_id
            WHERE b.operation_id = :op AND ar.status = 'COMPLETED'
            LIMIT 1
        """), {"op": upload.json()["operation_id"]}).mappings().one()

    assert float(row["evidence_coverage"]) >= 0.7, "ca test chỉ có nghĩa khi coverage chung đã qua ngưỡng"
    assert row["mandatory_coverage"] is not None, "cột phải được ghi, không phải để NULL"
    assert float(row["mandatory_coverage"]) < 0.7
    assert row["needs_mandatory_review"] is True, (
        "một câu hỏi bắt buộc nặng 55% còn treo phải hiện thành cờ riêng")
    assert row["matching_status"] == "MEETS_MANDATORY", (
        "cờ must-have không được kéo matching_status — nếu kéo thì hồ sơ vẫn "
        "không có số thứ hạng và C2 vô nghĩa")


def test_absence_override_and_span_source_reach_the_database(client, seed, monkeypatch):
    """Hai thứ máy tự quyết phải để lại dấu vết đọc được, không chỉ trong log.

    1. Quy tắc vắng mặt đổi kết luận của mô hình ⇒ phải có dòng `audit_events`.
       Log bị xoay vòng; còn câu hỏi "vì sao hồ sơ này 0 điểm ở tiêu chí đó"
       vẫn được hỏi vài tháng sau.
    2. Mức khớp của trích dẫn (`EXACT` / `TOLERANT`) ⇒ phải có trên
       `evidence_items.span_source`. Trước đây nó được tính rồi bỏ đi, nên HR
       đọc một câu lệch vài chữ mà không biết vì sao.
    """
    import io

    from docx import Document

    from app.workers.processor import llm_client, worker

    with engine.begin() as conn:
        conn.execute(text("UPDATE app_private.criteria_versions SET status='APPROVED' WHERE criteria_version_id=:id"),
                     {"id": seed["cv"]})
        # Đặt requirement_spec để quy tắc vắng mặt có cái đối chiếu: tiêu chí
        # "Kubernetes" không hề có trong CV, nên máy phải kết luận NO_MATCH.
        conn.execute(text("""
            INSERT INTO app_private.criteria_items
                (criterion_id, criteria_version_id, name, description, category,
                 weight_in_group, display_order, requirement_spec)
            VALUES (:id, :cv, 'Kubernetes', 'Kinh nghiệm Kubernetes', 'MUST_HAVE', 30, 2,
                    CAST(:spec AS jsonb))
        """), {"id": uid(), "cv": seed["cv"],
               "spec": '{"kind": "SKILL", "terms": ["Kubernetes", "K8s"]}'})
        missing_id = str(conn.execute(text("""
            SELECT criterion_id FROM app_private.criteria_items
            WHERE criteria_version_id=:cv AND name='Kubernetes'
        """), {"cv": seed["cv"]}).scalar_one())

    async def extract(**kwargs):
        return {"education": [], "work_history": [], "skills": ["Python"], "certifications": []}

    async def match(**kwargs):
        findings = []
        for criterion in kwargs["rubric"]:
            criterion_id = str(criterion["criterion_id"])
            if criterion_id == missing_id:
                # Máy không chắc — đây là ca quy tắc vắng mặt được phép lật.
                findings.append({"criterion_id": criterion_id, "outcome": "UNCLEAR",
                                 "confidence": 0.9, "confidence_band": "HIGH",
                                 "reasoning": "Kinh nghiệm Kubernetes"})
            else:
                findings.append({"criterion_id": criterion_id, "outcome": "MATCH",
                                 "confidence": 0.9, "confidence_band": "HIGH",
                                 "evidence": {"verbatim_quote": "Developed backend systems",
                                              "page_number": 1}})
        return {"findings": findings}

    monkeypatch.setattr(llm_client, "extract_candidate_profile", extract)
    monkeypatch.setattr(llm_client, "match_criterion_evidence", match)

    document = Document()
    # Phải dài hơn ngưỡng 50 ký tự của `document_processor` — dưới ngưỡng đó
    # file bị từ chối ngay ở bước đọc, và test sẽ kiểm tra nhầm một đường khác.
    document.add_paragraph(
        "Developed backend systems for five years. Built reliable automated "
        "testing pipelines and mentored junior engineers."
    )
    content = io.BytesIO()
    document.save(content)
    upload = client.post(f"/v1/applications/upload-batch/{seed['pos']}", headers=headers(seed["hr"]),
                         files={"files": ("candidate.docx", content.getvalue())})
    assert upload.status_code == 202, upload.text
    worker._process_pending_operations()
    operation_id = upload.json()["operation_id"]

    with engine.connect() as conn:
        audit = conn.execute(text("""
            SELECT action_type, outcome, metadata
            FROM app_private.audit_events
            WHERE action_type = 'ABSENCE_RULE_OVERRIDE'
              AND object_id = (SELECT application_id FROM app_private.cv_batch_items
                               WHERE batch_id = (SELECT batch_id FROM app_private.cv_batches
                                                 WHERE operation_id = :op))
        """), {"op": operation_id}).mappings().all()
        spans = conn.execute(text("""
            SELECT DISTINCT e.span_source
            FROM app_private.evidence_items e
            JOIN app_private.criterion_assessment_results r ON r.result_id = e.criterion_result_id
            JOIN app_private.assessment_runs ar ON ar.assessment_id = r.assessment_id
            JOIN app_private.cv_batch_items bi ON bi.application_id = ar.application_id
            JOIN app_private.cv_batches b ON b.batch_id = bi.batch_id
            WHERE b.operation_id = :op
        """), {"op": operation_id}).scalars().all()

    assert len(audit) == 1, (
        "quy tắc vắng mặt lật kết luận của mô hình mà không để lại dấu vết nào "
        "đọc được ngoài log")
    assert audit[0]["outcome"] == "SUCCESS"
    recorded = audit[0]["metadata"].get("criteria") if isinstance(audit[0]["metadata"], dict) else None
    assert recorded and recorded[0]["reason"] == "ABSENT_FROM_CV", (
        "metadata phải nói vì sao, và nó đã đối chiếu những cách viết nào")
    assert "checked_variants" in recorded[0]

    assert spans, "phải có ít nhất một trích dẫn do máy tìm"
    assert None not in spans or "EXACT" in spans, (
        f"mức khớp phải được ghi; nhận được {spans}")


def test_completed_assessment_stores_langfuse_trace_id_in_snapshot(client, seed, tmp_path, monkeypatch):
    """Một hồ sơ phải dẫn được tới đúng trace mà không cần migration.

    `provider_model_snapshot` đã là JSONB, nên trace id nằm ở đó. Chưa bật
    observability thì không ghi gì — một khoá rỗng còn tệ hơn không có khoá.
    """
    from app.core.config import settings
    from app.services import langfuse_observability as observability
    from app.workers.processor import llm_client, worker

    TRACE_ID = "trace-synthetic-4f2a"

    class Span:
        trace_id = TRACE_ID
        def update(self, **kwargs): pass
        def score(self, **kwargs): pass

    class Context:
        def __enter__(self): return Span()
        def __exit__(self, *args): return False

    class Client:
        def start_as_current_observation(self, **kwargs): return Context()

    async def extract(**kwargs):
        return {"education": [], "work_history": [], "skills": ["Python"], "certifications": []}

    async def match(**kwargs):
        return {"findings": []}

    monkeypatch.setattr(settings, "LOCAL_STORAGE_PATH", str(tmp_path))
    monkeypatch.setattr(llm_client, "extract_candidate_profile", extract)
    monkeypatch.setattr(llm_client, "match_criterion_evidence", match)
    observability.reset_observability_client(Client())
    try:
        with engine.begin() as conn:
            conn.execute(text("UPDATE app_private.criteria_versions SET status='APPROVED' WHERE criteria_version_id=:id"),
                         {"id": seed["cv"]})
        document = Document()
        document.add_paragraph("Developed Python systems for five years. test@example.com")
        content = io.BytesIO(); document.save(content)
        upload = client.post(f"/v1/applications/upload-batch/{seed['pos']}",
                             headers=headers(seed["hr"]),
                             files={"files": ("candidate.docx", content.getvalue())})
        assert upload.status_code == 202, upload.text
        worker._process_pending_operations()

        with engine.connect() as conn:
            snapshot = conn.execute(text("""
                SELECT provider_model_snapshot FROM app_private.assessment_runs
                WHERE status='COMPLETED'
            """)).scalar_one()
        assert snapshot["langfuse_trace_id"] == TRACE_ID
        assert snapshot["runtime"]["model_name"], "snapshot cũ vẫn còn nguyên, chỉ thêm khoá"
    finally:
        observability.reset_observability_client(None)


def test_application_detail_returns_langfuse_trace_link_for_hr(client, seed, monkeypatch):
    """Đọc `langfuse_trace_id` đã lưu và dựng liên kết trace.

    Snapshot vẫn bị rút gọn cho người không phải ADMIN, nhưng liên kết trace là
    công cụ vận hành của HR nên đi kèm riêng — không kéo theo base URL, config id
    hay khoá.
    """
    from app.core.config import settings

    monkeypatch.setattr(settings, "LANGFUSE_BASE_URL", "https://langfuse.example")
    monkeypatch.setattr(settings, "LANGFUSE_HOST", None)
    monkeypatch.setattr(settings, "LANGFUSE_PROJECT_ID", "project-synthetic")

    document, profile, assessment = uid(), uid(), uid()
    trace_id = "trace-read-9c1d"
    with engine.begin() as conn:
        conn.execute(text("UPDATE app_private.criteria_versions SET status='APPROVED' WHERE criteria_version_id=:id"),
                     {"id": seed["cv"]})
        conn.execute(text("""INSERT INTO app_private.application_documents(document_id,application_id,bucket,storage_path,original_filename,mime_type,size_bytes,file_processing_status)
            VALUES (:doc,:app,'cv-originals','synthetic','synthetic.pdf','application/pdf',100,'COMPLETED')"""),
                     {"doc": document, "app": seed["app"]})
        conn.execute(text("INSERT INTO app_private.profile_versions(profile_version_id,application_id,source_document_id,version_number,status) VALUES (:id,:app,:doc,1,'COMPLETED')"),
                     {"id": profile, "app": seed["app"], "doc": document})
        conn.execute(text("""INSERT INTO app_private.assessment_runs(assessment_id,position_id,application_id,jd_version_id,criteria_version_id,profile_version_id,status,matching_status,matching_score,evidence_coverage,provider_model_snapshot)
            VALUES (:id,:pos,:app,:jd,:cv,:profile,'COMPLETED','MEETS_MANDATORY',88,0.9,CAST(:snapshot AS jsonb))"""),
                     {"id": assessment, "pos": seed["pos"], "app": seed["app"], "jd": seed["jd"],
                      "cv": seed["cv"], "profile": profile,
                      "snapshot": json.dumps({"runtime": {"model_name": "synthetic-model"},
                                              "langfuse_trace_id": trace_id})})

    detail = client.get(f"/v1/applications/{seed['app']}", headers=headers(seed["hr"]))
    assert detail.status_code == 200, detail.text
    latest = detail.json()["latest_assessment"]
    assert latest["langfuse_trace_url"] == f"https://langfuse.example/project/project-synthetic/traces/{trace_id}"
    assert "langfuse_trace_id" not in (latest["provider_model_snapshot"] or {}), "snapshot vẫn rút gọn"
    assert "runtime" not in (latest["provider_model_snapshot"] or {}), "không lộ base URL/config id"

    single = client.get(f"/v1/assessments/{assessment}", headers=headers(seed["hr"]))
    assert single.status_code == 200, single.text
    assert single.json()["langfuse_trace_url"].endswith(f"/traces/{trace_id}")


def test_admin_recent_assessments_list_feeds_the_trace_button(client, seed, monkeypatch):
    """Tab "Chất lượng AI" phải có đường từ một con số xấu tới đúng trace.

    Số tổng hợp một mình không đủ: p95 xấu mà không có dòng nào để bấm thì Admin
    phải mở Langfuse và dò metadata. Endpoint này đọc PostgreSQL (chỉ liên kết
    lấy từ snapshot), nên nó phải dùng được cả khi Langfuse đang chết — đúng lúc
    cần chẩn đoán nhất.
    """
    from app.core.config import settings
    from app.services import langfuse_observability as observability

    # `seed` không có tài khoản ADMIN (nó dựng HR/HIRING_MANAGER). Endpoint này
    # là công cụ chẩn đoán nên chỉ ADMIN đọc được — tạo đúng vai trò đó.
    admin_id = uid()
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO auth.users(id,email) VALUES (:id,:email)"),
                     {"id": admin_id, "email": f"{admin_id}@example.org"})
        conn.execute(text("INSERT INTO app_private.user_profiles(user_id,display_name) VALUES (:id,'ADMIN')"),
                     {"id": admin_id})
        conn.execute(text("INSERT INTO app_private.user_role_assignments(user_id,role_code) VALUES (:id,'ADMIN')"),
                     {"id": admin_id})

    # Dựng sẵn một assessment đã xong với snapshot có trace id + môi trường.
    with engine.begin() as conn:
        document = str(conn.execute(text("""
            INSERT INTO app_private.application_documents
                (document_id, application_id, document_type, bucket, storage_path,
                 original_filename, mime_type, size_bytes, file_processing_status)
            VALUES (:id, :app, 'CV', 'local',
                    :path, 'cv.docx',
                    'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
                    1024, 'COMPLETED')
            RETURNING document_id
        """), {"id": uid(), "app": seed["app"], "path": f"{uid()}/cv.docx"}).scalar_one())
        profile = str(conn.execute(text("""
            INSERT INTO app_private.profile_versions
                (profile_version_id, application_id, source_document_id, version_number, status)
            VALUES (:id, :app, :doc, 1, 'COMPLETED') RETURNING profile_version_id
        """), {"id": uid(), "app": seed["app"], "doc": document}).scalar_one())
        assessment_id = str(conn.execute(text("""
            INSERT INTO app_private.assessment_runs
                (assessment_id, position_id, application_id, jd_version_id, criteria_version_id,
                 profile_version_id, status, matching_status, matching_score, evidence_coverage,
                 completed_at, provider_model_snapshot)
            VALUES (:id, :pos, :app, (SELECT jd_version_id FROM app_private.criteria_versions
                                      WHERE criteria_version_id = :cv),
                    :cv, :profile, 'COMPLETED', 'MEETS_MANDATORY', 82.5, 0.9, NOW(),
                    CAST(:snap AS jsonb))
            RETURNING assessment_id
        """), {"id": uid(), "pos": seed["pos"], "app": seed["app"], "cv": seed["cv"],
               "profile": profile,
               "snap": '{"actual_model": "model-x", "langfuse_trace_id": "trace-abc",'
                       ' "langfuse_environment": "staging"}'}).scalar_one())

    monkeypatch.setattr(settings, "LANGFUSE_PROJECT_ID", "proj-1")
    monkeypatch.setattr(observability, "resolved_base_url", lambda: "https://langfuse.example")

    response = client.get("/v1/admin/ai-observability/assessments?days=7", headers=headers(admin_id))
    assert response.status_code == 200, response.text
    items = response.json()["items"]
    row = next(item for item in items if item["assessment_id"] == assessment_id)
    assert row["trace_url"] == "https://langfuse.example/project/proj-1/traces/trace-abc"
    assert row["environment"] == "staging", (
        "nhãn môi trường phải đọc từ snapshot của lần chấm, không suy từ cấu hình")
    assert row["matching_score"] == 82.5
    assert row["position_title"] is not None

    # Đổi cấu hình sau khi chấm: nhãn của lần chấm CŨ không được đổi theo.
    monkeypatch.setattr(settings, "LANGFUSE_ENVIRONMENT", "production")
    again = client.get("/v1/admin/ai-observability/assessments?days=7", headers=headers(admin_id))
    row_again = next(i for i in again.json()["items"] if i["assessment_id"] == assessment_id)
    assert row_again["environment"] == "staging"


def test_admin_recent_assessments_requires_admin(client, seed):
    """Danh sách này là công cụ chẩn đoán, không phải dữ liệu cho mọi vai trò."""
    assert client.get("/v1/admin/ai-observability/assessments",
                      headers=headers(seed["hr"])).status_code == 403


def _seed_verdicts(seed, groups):
    """Dựng assessment + result + verdict thật cho từng nhóm (model, prompt_version).

    `groups` là list của (model, prompt_version, [(machine, decided), ...]).
    Trả về số assessment đã tạo để test kiểm được cột đếm.
    """
    from app.db.database import engine
    from sqlalchemy import text

    created = []
    with engine.begin() as conn:
        # WHOA: một `assessment_runs` để lại giữa các bài test có thể làm đỏ bài
        # khác. Worker (`_process_pending_operations`) nhặt operation PENDING **cũ
        # nhất trong toàn DB** cho ba capability CV_PROCESSING/ASSESSMENT/RANKING,
        # và có test chạy worker trong subprocess. `seed` chỉ TRUNCATE `positions`
        # nên dữ liệu dựng ở đây sống sang bài sau.
        #
        # Vì vậy operation gắn với assessment giả dùng capability `DELETION`: nó
        # hợp lệ theo CHECK constraint nhưng nằm ngoài danh sách worker nhặt.
        # Không dùng NULL — cột này có thể bị ràng buộc NOT NULL ở nơi khác.
        operation = str(conn.execute(text("""
            INSERT INTO app_private.operations(capability, status)
            VALUES ('DELETION', 'COMPLETED') RETURNING operation_id
        """)).scalar_one())
        for model, prompt_version, pairs in groups:
            document = str(conn.execute(text("""
                INSERT INTO app_private.application_documents
                    (document_id, application_id, document_type, bucket, storage_path,
                     original_filename, mime_type, size_bytes, file_processing_status)
                VALUES (:id, :app, 'CV', 'local', :path, 'cv.docx', 'application/pdf', 1024, 'COMPLETED')
                RETURNING document_id
            """), {"id": uid(), "app": seed["app"], "path": f"{uid()}/cv.docx"}).scalar_one())
            profile = str(conn.execute(text("""
                INSERT INTO app_private.profile_versions
                    (profile_version_id, application_id, source_document_id, version_number, status)
                VALUES (:id, :app, :doc, :version, 'COMPLETED') RETURNING profile_version_id
            """), {"id": uid(), "app": seed["app"], "doc": document,
                   "version": len(created) + 1}).scalar_one())
            assessment = str(conn.execute(text("""
                INSERT INTO app_private.assessment_runs
                    (assessment_id, position_id, application_id, jd_version_id, criteria_version_id,
                     profile_version_id, operation_id, status, prompt_version, completed_at,
                     provider_model_snapshot)
                VALUES (:id, :pos, :app, :jd, :cv, :profile, :op, 'COMPLETED', :prompt, NOW(),
                        CAST(:snap AS jsonb))
                RETURNING assessment_id
            """), {"id": uid(), "pos": seed["pos"], "app": seed["app"], "jd": seed["jd"],
                   "cv": seed["cv"], "profile": profile, "op": operation, "prompt": prompt_version,
                   "snap": '{"actual_model": "%s"}' % model}).scalar_one())
            for index, (machine, decided) in enumerate(pairs):
                # Mỗi kết quả cần một tiêu chí riêng: DB có unique
                # (assessment_id, criterion_id). Dùng chung một tiêu chí thì chỉ
                # chèn được một dòng và test sẽ đỏ ở chỗ không liên quan.
                criterion = str(conn.execute(text("""
                    INSERT INTO app_private.criteria_items
                        (criterion_id, criteria_version_id, name, description, category,
                         weight_in_group, display_order)
                    VALUES (:id, :cv, :name, 'mô tả', 'MUST_HAVE', 100, :order)
                    RETURNING criterion_id
                """), {"id": uid(), "cv": seed["cv"], "name": f"Tiêu chí {index}",
                       "order": index + 1}).scalar_one())
                result = str(conn.execute(text("""
                    INSERT INTO app_private.criterion_assessment_results
                        (assessment_id, criterion_id, outcome, score, decision_source)
                    VALUES (:assessment, :criterion, :outcome, 50, 'LLM')
                    RETURNING result_id
                """), {"assessment": assessment, "criterion": criterion,
                       "outcome": machine}).scalar_one())
                # DB bắt hạ cấp phải nêu lý do (`..._downgrade_needs_reason`).
                # Test cũng không được lách luật đó: dữ liệu không thể có trên
                # production thì cũng không được dùng để chứng minh số liệu đúng.
                from app.services.hr_verdicts import verdict_direction
                needs_reason = verdict_direction(machine, decided) == "DOWNGRADE"
                conn.execute(text("""
                    INSERT INTO app_private.hr_criterion_verdicts
                        (result_id, app_position_id, decided_outcome, machine_outcome,
                         machine_source, comment, reviewed_by)
                    VALUES (:result, :pos, :decided, :machine, 'LLM', :comment, :user)
                """), {"result": result, "pos": seed["pos"], "decided": decided,
                       "machine": machine, "user": seed["hr"],
                       "comment": "HR sửa sau khi đọc CV" if needs_reason else None})
            created.append(assessment)
    return created


def test_quality_breakdown_counts_only_what_hr_actually_changed(client, seed):
    """Thước đo là "HR có phải sửa máy không", không phải số máy tự tính.

    Dựng hai model: một model bị sửa 3/4 tiêu chí, một model không bị sửa lần
    nào. Nếu SQL đếm sai chiều (hoặc đếm cả dòng không đổi) thì hai nhóm sẽ ra
    cùng một con số và phép kiểm này đỏ.
    """
    from app.services.ai_quality_breakdown import read_breakdown

    _seed_verdicts(seed, [
        ("model-yếu", "v1", [("MATCH", "NO_MATCH"), ("STRONG_MATCH", "MATCH"),
                             ("UNCLEAR", "NO_MATCH"), ("MATCH", "MATCH")]),
        ("model-tốt", "v2", [("MATCH", "MATCH"), ("NO_MATCH", "NO_MATCH"),
                             ("STRONG_MATCH", "STRONG_MATCH")]),
    ])

    payload = read_breakdown(30)
    assert payload["available"] is True
    by_model = {group["model"]: group for group in payload["groups"]}

    weak = by_model["model-yếu"]
    assert weak["reviewed_criteria"] == 4
    assert weak["changed_criteria"] == 3
    assert weak["downgraded_criteria"] == 3, "cả ba thay đổi đều là hạ cấp"
    assert weak["upgraded_criteria"] == 0
    assert weak["prompt_version"] == "v1"
    assert weak["changed_rate"] == 0.75
    assert weak["small_sample"] is True, "4 tiêu chí thì phải gắn cờ mẫu nhỏ"

    good = by_model["model-tốt"]
    assert good["reviewed_criteria"] == 3
    assert good["changed_criteria"] == 0
    assert good["changed_rate"] == 0.0, "0/3 là 0%, không phải None"
    assert good["assessments"] == 1

    # Một model không được lẫn sang nhóm của model kia chỉ vì cùng prompt_version.
    assert by_model["model-yếu"]["assessments"] == 1
    assert len(payload["groups"]) == 2
    assert payload["daily"] and payload["daily"][0]["reviewed_criteria"] == 7


def test_quality_breakdown_separates_the_same_model_across_prompt_versions(client, seed):
    """Đổi prompt là một biến thể riêng, không được gộp vào model.

    Gộp lại thì "prompt mới có tốt hơn không" không bao giờ trả lời được — đúng
    câu hỏi mà bảng này tồn tại để trả lời.
    """
    from app.services.ai_quality_breakdown import read_breakdown

    _seed_verdicts(seed, [
        ("cùng-model", "p1", [("MATCH", "NO_MATCH")]),
        ("cùng-model", "p2", [("MATCH", "MATCH")]),
    ])

    groups = [g for g in read_breakdown(30)["groups"] if g["model"] == "cùng-model"]
    assert len(groups) == 2, "hai prompt version phải là hai dòng"
    by_prompt = {g["prompt_version"]: g for g in groups}
    assert by_prompt["p1"]["changed_criteria"] == 1
    assert by_prompt["p2"]["changed_criteria"] == 0


def test_quality_breakdown_is_admin_only_and_survives_a_broken_database(client, seed):
    """Tab chẩn đoán: HR thường không đọc được, và DB lỗi thì trả available=False."""
    assert client.get("/v1/admin/ai-observability/quality-by-model",
                      headers=headers(seed["hr"])).status_code == 403

    from app.services import ai_quality_breakdown
    original = ai_quality_breakdown.SessionLocal

    class Broken:
        def execute(self, *args, **kwargs):
            raise RuntimeError("db down")

        def close(self):
            pass

    ai_quality_breakdown.SessionLocal = Broken
    try:
        assert ai_quality_breakdown.read_breakdown(7)["available"] is False
    finally:
        ai_quality_breakdown.SessionLocal = original


def test_anomalies_endpoint_returns_a_real_answer_when_data_is_thin(client, seed):
    """Với dữ liệu mỏng, câu trả lời đúng là "không đủ dữ liệu" — không phải cảnh báo.

    Endpoint phải nói được điều đó thay vì trả danh sách rỗng (đọc thành "ổn") hoặc
    một cảnh báo đỏ từ hai dòng dữ liệu.
    """
    admin_id = uid()
    with engine.begin() as conn:
        # Bảng này KHÔNG nằm trong CASCADE của `positions`, nên nó là trạng thái
        # sót lại giữa các bài test. Không dọn thì bài này đỏ hay xanh tuỳ vào
        # thứ tự chạy — đúng kiểu hỏng chỉ lộ ra ở lần chạy thứ hai.
        conn.execute(text("TRUNCATE app_private.llm_usage_attempts"))
        conn.execute(text("INSERT INTO auth.users(id,email) VALUES (:id,:email)"),
                     {"id": admin_id, "email": f"{admin_id}@example.org"})
        conn.execute(text("INSERT INTO app_private.user_profiles(user_id,display_name) VALUES (:id,'ADMIN')"),
                     {"id": admin_id})
        conn.execute(text("INSERT INTO app_private.user_role_assignments(user_id,role_code) VALUES (:id,'ADMIN')"),
                     {"id": admin_id})

    response = client.get("/v1/admin/ai-observability/anomalies?days=7", headers=headers(admin_id))
    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["available"] is True
    assert payload["warning_count"] == 0
    # Mọi chỉ số đều phải xuất hiện, kể cả khi không đủ mẫu: thiếu một dòng nghĩa
    # là chỉ số đó âm thầm không được theo dõi.
    assert len(payload["findings"]) == 5
    assert {item["state"] for item in payload["findings"]} == {"insufficient_data"}
    assert payload["thresholds"]["min_samples"] > 0
    # Cửa sổ so sánh phải dài bằng cửa sổ hiện tại, nếu không mọi tỷ lệ đều lệch.
    assert payload["window"] == {"current_days": 7, "baseline_days": 7}


def test_anomalies_endpoint_is_admin_only(client, seed):
    assert client.get("/v1/admin/ai-observability/anomalies",
                      headers=headers(seed["hr"])).status_code == 403


def test_cost_distinguishes_unknown_from_zero(client, seed):
    """Ba trạng thái phải khác nhau: chưa chấm xong, chấm bằng RULE (0 đồng), có giá.

    Gộp "không có bản ghi" với "0 đồng" sẽ làm báo cáo chi phí trông rẻ hơn thực
    tế — và không ai phát hiện, vì cả hai đều là một con số.
    """
    from app.db.database import engine

    def uid():  # noqa: D103 - helper cục bộ, cùng quy ước với file test khác
        from uuid import uuid4
        return str(uuid4())

    admin_id = uid()
    with engine.begin() as conn:
        conn.execute(text("TRUNCATE app_private.llm_usage_attempts"))
        conn.execute(text("INSERT INTO auth.users(id,email) VALUES (:id,:email)"),
                     {"id": admin_id, "email": f"{admin_id}@example.org"})
        conn.execute(text("INSERT INTO app_private.user_profiles(user_id,display_name) VALUES (:id,'ADMIN')"),
                     {"id": admin_id})
        conn.execute(text("INSERT INTO app_private.user_role_assignments(user_id,role_code) VALUES (:id,'ADMIN')"),
                     {"id": admin_id})
        document = str(conn.execute(text("""
            INSERT INTO app_private.application_documents
                (document_id, application_id, document_type, bucket, storage_path,
                 original_filename, mime_type, size_bytes, file_processing_status)
            VALUES (:id, :app, 'CV', 'local', :path, 'cv.pdf', 'application/pdf', 1024, 'COMPLETED')
            RETURNING document_id
        """), {"id": uid(), "app": seed["app"], "path": f"{uid()}/cv.pdf"}).scalar_one())
        profile = str(conn.execute(text("""
            INSERT INTO app_private.profile_versions
                (profile_version_id, application_id, source_document_id, version_number, status)
            VALUES (:id, :app, :doc, 1, 'COMPLETED') RETURNING profile_version_id
        """), {"id": uid(), "app": seed["app"], "doc": document}).scalar_one())
        operation = str(conn.execute(text("""
            INSERT INTO app_private.operations(capability, status) VALUES ('DELETION','COMPLETED')
            RETURNING operation_id
        """)).scalar_one())

        def make_run():
            return str(conn.execute(text("""
                INSERT INTO app_private.assessment_runs
                    (assessment_id, position_id, application_id, jd_version_id, criteria_version_id,
                     profile_version_id, operation_id, status, matching_status, completed_at,
                     provider_model_snapshot)
                VALUES (:id, :pos, :app, :jd, :cv, :profile, :op, 'COMPLETED', 'MEETS_MANDATORY', NOW(),
                        CAST('{"actual_model":"gpt-4o-mini"}' AS jsonb))
                RETURNING assessment_id
            """), {"id": uid(), "pos": seed["pos"], "app": seed["app"], "jd": seed["jd"],
                   "cv": seed["cv"], "profile": profile, "op": operation}).scalar_one())

        priced, free, legacy = make_run(), make_run(), make_run()
        # Có giá: 2 lần gọi, cả hai có giá ⇒ 0.25 USD.
        for cost in ("0.10", "0.15"):
            conn.execute(text("""
                INSERT INTO app_private.llm_usage_attempts
                    (provider, model_name, task_name, http_success, estimated_cost_usd,
                     assessment_id, operation_id)
                VALUES ('openai','gpt-4o-mini','hra.assessment.llm', true, :cost, :aid, :op)
            """), {"cost": cost, "aid": priced, "op": operation})
        # Chấm toàn bằng RULE: không gọi LLM lần nào ⇒ không có dòng usage.
        # (không chèn gì cho `free`)
        # Dòng có lần gọi nhưng chưa nhập giá ⇒ tổng là None, không phải 0.
        conn.execute(text("""
            INSERT INTO app_private.llm_usage_attempts
                (provider, model_name, task_name, http_success, estimated_cost_usd,
                 assessment_id, operation_id)
            VALUES ('openai','gpt-4o-mini','hra.assessment.llm', true, NULL, :aid, :op)
        """), {"aid": legacy, "op": operation})

    response = client.get("/v1/admin/ai-observability/assessments?days=7&limit=50",
                          headers={"x-test-user": admin_id})
    assert response.status_code == 200, response.text
    by_id = {item["assessment_id"]: item for item in response.json()["items"]}

    assert by_id[priced]["cost_usd"] == pytest.approx(0.25)
    assert by_id[priced]["cost_attempts"] == 2
    assert by_id[priced]["cost_priced_attempts"] == 2

    assert by_id[free]["cost_usd"] is None, "không có lần gọi nào là 'không rõ', không phải $0"
    assert by_id[free]["cost_attempts"] == 0

    assert by_id[legacy]["cost_usd"] is None, "có lần gọi nhưng chưa có giá thì tổng chưa biết"
    assert by_id[legacy]["cost_attempts"] == 1
    assert by_id[legacy]["cost_priced_attempts"] == 0


def test_admin_can_toggle_and_reorder_active_fallback_chain(client, seed, monkeypatch):
    """Gạt công tắc trên thẻ route chỉ đổi chuỗi tham chiếu của phiên bản ACTIVE.

    Nội dung model/khóa của từng phiên bản vẫn bất biến, nên thao tác này không
    làm sai lệch cấu hình mà tác vụ đã ghim.
    """
    from cryptography.fernet import Fernet

    from app.core.config import settings

    monkeypatch.setattr(settings, "AI_CONFIG_ENCRYPTION_KEY", Fernet.generate_key().decode())
    monkeypatch.setattr(settings, "ALLOW_EXTERNAL_API", False)
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO app_private.user_role_assignments(user_id,role_code) VALUES (:id,'ADMIN')"),
                     {"id": seed["other"]})
    admin = headers(seed["other"])

    def create(name, port, **kwargs):
        return client.post("/v1/admin/ai/config", headers=admin, json={
            "provider": "compatible", "provider_name": name, "model_name": name,
            "api_base": f"http://127.0.0.1:{port}/v1", "api_key": f"key-{name}-123456789", **kwargs})

    backup_a = create("backupA", 11435).json()["config_id"]
    backup_b = create("backupB", 11436).json()["config_id"]
    primary = create("primary", 11434, fallback_config_ids=[backup_a],
                     fallback_destinations_approved=True).json()["config_id"]
    assert client.post(f"/v1/admin/ai/config/{primary}/enable", headers=admin).status_code == 200

    def chain(ids, who=None):
        return client.post("/v1/admin/ai/chain", headers=who or admin, json={"fallback_config_ids": ids})

    assert chain([backup_b, backup_a]).status_code == 200
    active = client.get("/v1/admin/ai/active-config", headers=admin).json()["config"]
    assert [route["config_id"] for route in active["fallbacks"]] == [backup_b, backup_a]

    assert chain([backup_a]).status_code == 200
    active = client.get("/v1/admin/ai/active-config", headers=admin).json()["config"]
    assert [route["config_id"] for route in active["fallbacks"]] == [backup_a]

    assert chain([backup_a, backup_a]).status_code == 422
    assert chain([str(uid())]).status_code == 400
    assert chain([primary]).status_code == 400
    active = client.get("/v1/admin/ai/active-config", headers=admin).json()["config"]
    assert [route["config_id"] for route in active["fallbacks"]] == [backup_a], "chuỗi phải giữ nguyên khi yêu cầu sai"

    with engine.connect() as conn:
        model = conn.execute(text("SELECT model_name FROM app_private.ai_configuration_versions WHERE config_id=:id"),
                             {"id": backup_a}).scalar_one()
    assert model == "backupA", "không được sửa nội dung phiên bản khi đổi chuỗi"

    assert chain([backup_a], headers(seed["hr"])).status_code == 403


def test_admin_stores_multiple_provider_keys_in_order_and_reuses_them(client, seed, monkeypatch):
    """Nhiều API key của một nhà cung cấp: mã hoá từng khóa, giữ thứ tự, dùng lại được."""
    from cryptography.fernet import Fernet

    from app.core.config import settings
    from app.services.ai_secrets import decrypt_api_keys

    monkeypatch.setattr(settings, "AI_CONFIG_ENCRYPTION_KEY", Fernet.generate_key().decode())
    monkeypatch.setattr(settings, "ALLOW_EXTERNAL_API", False)
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO app_private.user_role_assignments(user_id,role_code) VALUES (:id,'ADMIN')"),
                     {"id": seed["other"]})
    admin = headers(seed["other"])

    keys = ["first-key-1111", "second-key-2222", "third-key-3333"]
    payload = {"provider": "compatible", "provider_name": "Multi Key", "model_name": "vendor/custom-model",
               "api_base": "http://127.0.0.1:11435/v1", "api_keys": keys, "temperature_default": 0.2}
    created = client.post("/v1/admin/ai/config", headers=admin, json=payload)
    assert created.status_code == 201, created.text
    body = created.json()
    assert body["api_key_configured"] is True
    assert body["api_key_count"] == 3
    assert body["api_key_hint"].endswith("1111"), "hint lấy theo khóa đầu"
    assert "first-key-1111" not in created.text and "second-key-2222" not in created.text

    with engine.connect() as conn:
        stored = conn.execute(text("""
            SELECT api_key_ciphertext, api_key_ciphertexts FROM app_private.ai_configuration_versions
            WHERE config_id=:id
        """), {"id": body["config_id"]}).mappings().one()
    assert stored["api_key_ciphertext"] is None, "phiên bản mới chỉ dùng cột danh sách"
    assert len(stored["api_key_ciphertexts"]) == 3
    assert "first-key-1111" not in str(stored["api_key_ciphertexts"])
    assert decrypt_api_keys(stored["api_key_ciphertexts"]) == keys, "giữ đúng thứ tự khóa để xoay vòng"

    listed = client.get("/v1/admin/ai/config", headers=admin).json()
    assert next(item for item in listed if item["config_id"] == body["config_id"])["api_key_count"] == 3

    assert client.post(f"/v1/admin/ai/config/{body['config_id']}/enable", headers=admin).status_code == 200
    active = client.get("/v1/admin/ai/active-config", headers=admin).json()["config"]
    assert active["api_key_count"] == 3

    reused = client.post("/v1/admin/ai/config", headers=admin, json={
        **{k: v for k, v in payload.items() if k != "api_keys"},
        "reuse_config_id": body["config_id"],
    })
    assert reused.status_code == 201, reused.text
    assert reused.json()["api_key_count"] == 3, "dùng lại Base URL phải chép cả danh sách khóa"

    # Quản lý từng khóa: đổi thứ tự, đổi ghi chú, tắt tạm và thêm khóa mới bằng
    # cách tham chiếu vị trí — không phải gõ lại cả danh sách.
    managed = client.post("/v1/admin/ai/config", headers=admin, json={
        **{k: v for k, v in payload.items() if k != "api_keys"},
        "reuse_config_id": body["config_id"],
        "api_key_slots": [
            {"reuse_index": 2, "label": "  Khóa dự án C  ", "enabled": True},
            {"reuse_index": 0, "label": None, "enabled": False},
            {"value": "fourth-key-4444", "label": "Khóa mới", "enabled": True},
        ],
    })
    assert managed.status_code == 201, managed.text
    managed_body = managed.json()
    assert managed_body["api_key_count"] == 3
    assert managed_body["api_key_enabled_count"] == 2
    assert [slot["enabled"] for slot in managed_body["api_key_slots"]] == [True, False, True]
    assert managed_body["api_key_slots"][0]["label"] == "Khóa dự án C", "ghi chú được chuẩn hoá"
    assert managed_body["api_key_slots"][0]["hint"].endswith("3333")
    assert managed_body["api_key_hint"].endswith("3333"), "hint lấy khóa đang bật đầu tiên"
    assert "fourth-key-4444" not in managed.text and "first-key-1111" not in managed.text
    with engine.connect() as conn:
        managed_stored = conn.execute(text("""
            SELECT api_key_ciphertexts FROM app_private.ai_configuration_versions
            WHERE config_id=:id
        """), {"id": managed_body["config_id"]}).scalar_one()
    assert decrypt_api_keys(managed_stored) == [
        "third-key-3333", "first-key-1111", "fourth-key-4444",
    ], "giữ thứ tự; khóa tắt vẫn lưu nhưng không dùng"

    listed_managed = next(item for item in client.get("/v1/admin/ai/config", headers=admin).json()
                          if item["config_id"] == managed_body["config_id"])
    assert listed_managed["api_key_enabled_count"] == 2
    assert [slot["label"] for slot in listed_managed["api_key_slots"]] == [
        "Khóa dự án C", None, "Khóa mới",
    ]

    no_keys = {k: v for k, v in payload.items() if k != "api_keys"}
    assert client.post("/v1/admin/ai/config", headers=admin, json={
        **no_keys, "reuse_config_id": managed_body["config_id"],
        "api_key_slots": [{"reuse_index": 0, "enabled": False}],
    }).status_code == 400, "không thể lưu phiên bản chỉ có khóa tắt"
    assert client.post("/v1/admin/ai/config", headers=admin, json={
        **no_keys, "reuse_config_id": managed_body["config_id"],
        "api_key_slots": [{"reuse_index": 9}],
    }).status_code == 400, "vị trí khóa dùng lại phải tồn tại"
    assert client.post("/v1/admin/ai/config", headers=admin, json={
        **payload, "reuse_config_id": managed_body["config_id"],
        "api_key_slots": [{"reuse_index": 0}],
    }).status_code == 400, "không gửi cả api_keys và api_key_slots"
    new_only = client.post("/v1/admin/ai/config", headers=admin, json={
        **no_keys,
        "api_key_slots": [{"value": "one-key-1111"}, {"value": "two-key-2222", "enabled": False}],
    })
    assert new_only.status_code == 201, new_only.text
    assert new_only.json()["api_key_enabled_count"] == 1, "khóa mới không cần phiên bản nguồn"

    both = client.post("/v1/admin/ai/config", headers=admin, json={
        **payload, "api_key": "single-key-4444",
    })
    assert both.status_code == 400
