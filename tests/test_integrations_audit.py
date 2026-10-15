import os
import uuid
import pytest
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.core.config import settings
from backend.app.core.tenant import TenantContext
from backend.app.db.session import SessionLocal
from backend.app.db.models.core import Business, User, BusinessUser
from backend.app.db.models.domain import Customer, Product
from backend.app.db.repositories.business_repo import BusinessRepository
from backend.app.planner.glm_client import GLMClient
from backend.app.tools.all_tools import (
    SMTPMailpitTool, WhatsAppSimulatorTool, MetaSimulatorTool, CSVParserTool
)
from backend.app.orchestration.orchestrator import Orchestrator

client = TestClient(app)


@pytest.fixture
def test_business_env():
    session = SessionLocal()
    biz_id = uuid.uuid4()
    biz = Business(
        business_id=biz_id,
        name=f"Integration Audit Store {biz_id.hex[:6]}",
        slug=f"audit-store-{biz_id.hex[:6]}"
    )
    user = User(
        user_id=uuid.uuid4(),
        email=f"auditor-{biz_id.hex[:6]}@bizcrew.local",
        full_name="Audit Engineer",
        role="owner"
    )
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


# -----------------------------------------------------------------------------
# 1. Dataset & Business Data Tests
# -----------------------------------------------------------------------------
def test_dataset_discovery_and_integrity():
    workspace_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    raw_dir = os.path.join(workspace_root, "datasets", "raw")
    primary_csv = os.path.join(raw_dir, "Indian FMCG Retail Sales  Customer  Inventory (2024).csv")
    secondary_csv = os.path.join(raw_dir, "Supermart Grocery Sales - Retail Analytics Dataset.csv")

    assert os.path.exists(primary_csv), "Primary FMCG dataset missing"
    assert os.path.exists(secondary_csv), "Secondary Supermart dataset missing"
    assert os.path.getsize(primary_csv) > 20_000_000, "Primary dataset file is truncated"
    assert os.path.getsize(secondary_csv) > 900_000, "Secondary dataset file is truncated"


def test_csv_parser_tool_end_to_end(test_business_env):
    tenant, db = test_business_env
    tool = CSVParserTool()

    # Test raw content parsing and DB import
    sample_csv = "customer_id,name,email,total_spend\ncust_imp_1,Meera N,meera@example.local,1500.50\n"
    res = tool.execute(
        params={"csv_content": sample_csv, "import_to_db": True},
        tenant_context=tenant,
        task_id="t_import",
        workflow_id=str(uuid.uuid4()),
        db_session=db
    )
    assert res["status"] == "SUCCESS"
    assert res["parsed_rows_count"] == 1
    assert res["records_imported"] == 1

    # Verify record in PostgreSQL
    imported_cust = db.query(Customer).filter(
        Customer.customer_id == "cust_imp_1",
        Customer.business_id == tenant.business_id
    ).first()
    assert imported_cust is not None
    assert imported_cust.name == "Meera N"
    assert "imported" in imported_cust.segment_tags


# -----------------------------------------------------------------------------
# 2. PostgreSQL Tests
# -----------------------------------------------------------------------------
def test_postgresql_tenant_isolation_and_persistence(test_business_env):
    tenant, db = test_business_env

    # Read records seeded for this tenant
    repo = BusinessRepository(db, tenant)
    custs = repo.get_inactive_customers(inactive_days=30)
    assert custs["inactive_count"] > 0
    assert len(custs["customer_ids"]) > 0

    # Ensure other tenant cannot see these customer records
    foreign_tenant = TenantContext(business_id=uuid.uuid4(), user_id=uuid.uuid4(), user_email="foreign@test.local")
    foreign_repo = BusinessRepository(db, foreign_tenant)
    foreign_custs = foreign_repo.get_inactive_customers(inactive_days=30)
    # Foreign tenant has 0 seeded records until seed_demo_data is called for it
    assert foreign_custs["inactive_count"] == 0


# -----------------------------------------------------------------------------
# 3. GLM / LLM Planner Tests
# -----------------------------------------------------------------------------
def test_glm_client_mode_and_mock_fallback():
    client_glm = GLMClient()
    health = client_glm.check_connection_health()

    assert "mode" in health
    assert "status" in health
    assert health["mode"] in ("mock", "live", "auto")

    # In default mock mode, generate_plan produces a valid DAG plan
    plan, p_hash, r_hash = client_glm.generate_plan("How much did I sell last month?")
    assert plan["goal"] == "How much did I sell last month?"
    assert len(plan["tasks"]) > 0
    assert p_hash is not None
    assert r_hash is not None


# -----------------------------------------------------------------------------
# 4. Meta Platform (Instagram & Facebook) Health Checks
# -----------------------------------------------------------------------------
def test_meta_instagram_and_facebook_health_checks():
    meta_tool = MetaSimulatorTool()
    ig_health = meta_tool.check_instagram_health()
    fb_health = meta_tool.check_facebook_health()

    assert ig_health["platform"] == "Instagram Professional"
    assert fb_health["platform"] == "Facebook Page"
    # When tokens not present, status must report SIMULATOR / SANDBOX ONLY or NOT CONFIGURED truthfully
    assert ig_health["status"] in ("SIMULATOR / SANDBOX ONLY", "NOT CONFIGURED", "CONNECTED & VERIFIED")
    assert fb_health["status"] in ("SIMULATOR / SANDBOX ONLY", "NOT CONFIGURED", "CONNECTED & VERIFIED")


# -----------------------------------------------------------------------------
# 5. Email & WhatsApp Health Checks
# -----------------------------------------------------------------------------
def test_smtp_and_whatsapp_health_checks():
    smtp_tool = SMTPMailpitTool()
    smtp_health = smtp_tool.check_health()
    assert "status" in smtp_health
    assert "is_sandbox" in smtp_health

    wa_tool = WhatsAppSimulatorTool()
    wa_health = wa_tool.check_health()
    assert "connector" in wa_health
    assert wa_health["status"] in ("SIMULATOR / SANDBOX ONLY", "NOT CONFIGURED", "CONNECTED & VERIFIED")


# -----------------------------------------------------------------------------
# 6. Integration Health API Endpoint
# -----------------------------------------------------------------------------
def test_integrations_health_api_endpoint():
    response = client.get("/health/integrations")
    assert response.status_code == 200
    data = response.json()
    assert data["overall_status"] == "HEALTHY"
    components = data["components"]
    assert "dataset" in components
    assert "postgresql" in components
    assert "glm_llm" in components
    assert "instagram" in components
    assert "facebook" in components
    assert "email" in components
    assert "whatsapp" in components

    assert components["dataset"]["live_connection"] == "CONNECTED & VERIFIED"
    assert components["postgresql"]["live_connection"] == "CONNECTED & VERIFIED"


# -----------------------------------------------------------------------------
# 7. End-to-End Workflow with Persisted Business Data
# -----------------------------------------------------------------------------
def test_end_to_end_workflow_with_real_business_data(test_business_env):
    tenant, db = test_business_env
    orchestrator = Orchestrator()

    # Execute sales analysis goal against persisted tenant records
    res = orchestrator.submit_goal(
        goal="Show last month's sales",
        tenant_context=tenant,
        db=db
    )

    assert res["status"] == "COMPLETED"
    assert "outputs" in res
    assert "t1" in res["outputs"]
    sales_output = res["outputs"]["t1"]
    assert "total_gross_sales" in sales_output
    assert sales_output["total_gross_sales"] > 0
    assert sales_output["total_orders"] > 0


# -----------------------------------------------------------------------------
# 8. CSV Upload API Endpoint Test
# -----------------------------------------------------------------------------
def test_import_business_data_api_endpoint(test_business_env):
    tenant, db = test_business_env
    headers = {
        "X-Business-ID": str(tenant.business_id),
        "X-User-ID": str(tenant.user_id),
        "X-User-Email": tenant.user_email
    }

    csv_data = "sku,Category,Sub Category,Selling_Price,Stock_On_Hand\nSKU-API-1,Beverages,Organic Tea,120.0,45\n"
    files = {"file": ("products.csv", csv_data.encode("utf-8"), "text/csv")}

    response = client.post(
        f"/businesses/{tenant.business_id}/import-data",
        headers=headers,
        files=files
    )

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "SUCCESS"
    assert data["rows_parsed"] == 1
    assert data["records_imported"] == 1

    # Verify product in database
    p = db.query(Product).filter(
        Product.sku == "SKU-API-1",
        Product.business_id == tenant.business_id
    ).first()
    assert p is not None
    assert p.name == "Organic Tea"
    assert float(p.retail_price) == 120.0
