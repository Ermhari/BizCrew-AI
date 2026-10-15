import uuid
import pytest
from fastapi.testclient import TestClient
from backend.app.main import app
from backend.app.core.tenant import TenantContext
from backend.app.db.session import SessionLocal
from backend.app.db.models.core import Business, User, BusinessUser
from backend.app.db.repositories.business_repo import BusinessRepository

client = TestClient(app)

@pytest.fixture
def api_tenant():
    session = SessionLocal()
    biz = Business(business_id=uuid.uuid4(), name="API Test Store", slug=f"api-{uuid.uuid4().hex[:4]}")
    user = User(user_id=uuid.uuid4(), email=f"api-{uuid.uuid4().hex[:4]}@test.local", full_name="API User", role="owner")
    session.add_all([biz, user])
    session.flush()
    bu = BusinessUser(business_id=biz.business_id, user_id=user.user_id, tenant_role="owner")
    session.add(bu)
    session.commit()
    tenant = TenantContext(business_id=biz.business_id, user_id=user.user_id, user_email=user.email)
    BusinessRepository(session, tenant).seed_demo_data()
    try:
        yield tenant, session
    finally:
        session.rollback()
        session.close()

def test_api_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "HEALTHY"
    assert data["database"] == "CONNECTED"
    assert data["registries"]["capabilities_count"] == 25
    assert data["registries"]["agents_count"] == 7

def test_api_workflows_and_audit(api_tenant):
    tenant, _ = api_tenant
    headers = {
        "X-Business-ID": str(tenant.business_id),
        "X-User-ID": str(tenant.user_id),
        "X-User-Email": tenant.user_email
    }

    # 1. Submit Slice A workflow
    post_res = client.post(
        "/workflows",
        json={"goal": "How much did I sell last month?"},
        headers=headers
    )
    assert post_res.status_code == 201
    res_data = post_res.json()
    assert res_data["status"] == "COMPLETED"
    wf_id = res_data["workflow_id"]

    # 2. Get workflow detail
    get_res = client.get(f"/workflows/{wf_id}", headers=headers)
    assert get_res.status_code == 200
    wf_data = get_res.json()
    assert wf_data["workflow_id"] == wf_id
    assert wf_data["status"] == "COMPLETED"

    # 3. Get workflow tasks
    tasks_res = client.get(f"/workflows/{wf_id}/tasks", headers=headers)
    assert tasks_res.status_code == 200
    tasks = tasks_res.json()
    assert len(tasks) >= 2
    assert all(t["status"] == "COMPLETED" for t in tasks)

    # 4. Get audit trail
    audit_res = client.get(f"/workflows/{wf_id}/audit", headers=headers)
    assert audit_res.status_code == 200
    audit_data = audit_res.json()
    assert audit_data["event_count"] > 0
    event_types = [e["event_type"] for e in audit_data["events"]]
    assert "WORKFLOW_CREATED" in event_types
    assert "PLAN_PROPOSED" in event_types
    assert "PLAN_VALIDATED" in event_types
    assert "WORKFLOW_COMPLETED" in event_types

def test_api_approval_lifecycle_and_resume(api_tenant):
    tenant, _ = api_tenant
    headers = {
        "X-Business-ID": str(tenant.business_id),
        "X-User-ID": str(tenant.user_id),
        "X-User-Email": tenant.user_email
    }

    # 1. Submit Slice B workflow requiring approval
    res = client.post(
        "/workflows",
        json={"goal": "Win back customers who haven't purchased recently."},
        headers=headers
    )
    assert res.status_code == 201
    data = res.json()
    assert data["status"] == "WAITING_APPROVAL"
    wf_id = data["workflow_id"]
    approval_id = data["approval_id"]
    pending_task = data["pending_task"]

    # 2. Inspect approval request
    appr_res = client.get(f"/approvals/{approval_id}", headers=headers)
    assert appr_res.status_code == 200
    appr_data = appr_res.json()
    assert appr_data["status"] == "WAITING_APPROVAL"

    # 3. Operator approves
    approve_post = client.post(
        f"/approvals/{approval_id}/approve",
        json={"reason": "Approved via web API test"},
        headers=headers
    )
    assert approve_post.status_code == 200
    assert approve_post.json()["status"] == "APPROVED"

    # 4. Resume workflow
    resume_res = client.post(
        f"/workflows/{wf_id}/resume",
        json={"approved_tokens": {pending_task: approval_id}},
        headers=headers
    )
    assert resume_res.status_code == 200
    resume_data = resume_res.json()
    assert resume_data["status"] == "COMPLETED"
