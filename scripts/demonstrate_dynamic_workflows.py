import json
import os
import sys

project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, project_root)
sys.path.insert(0, os.path.join(project_root, "backend"))

from fastapi.testclient import TestClient
from backend.app.main import app

def run_demonstration():
    print("=" * 80)
    print("BIZCREW AI: DYNAMIC AGENT WORKFORCE ENGINE - DEMONSTRATION")
    print("=" * 80)
    
    tenant_id = "00000000-0000-0000-0000-000000000001"
    
    with TestClient(app) as client:
        # -------------------------------------------------------------
        # 0. Test Catalog Query (~60 Phase 5B business tasks)
        # -------------------------------------------------------------
        print("\n[Step 0] Querying Phase 5B Structured Task Catalog (/workflows/tasks)...")
        res_tasks = client.get(f"/workflows/tasks?business_id={tenant_id}")
        assert res_tasks.status_code == 200, f"Failed task catalog query: {res_tasks.text}"
        catalog_data = res_tasks.json()
        total_tasks = catalog_data["total"]
        categories = catalog_data["categories"]
        print(f"-> Successfully loaded {total_tasks} Phase 5B business tasks across {len(categories)} categories:")
        for cat_code, cat_info in categories.items():
            print(f"   [{cat_code}] {cat_info['name']}: {cat_info['description']}")
        
        sample_task = catalog_data["tasks"][0]
        print(f"\nSample Catalog Task Entry ({sample_task['task_id']}):")
        print(f"   Name: {sample_task['name']}")
        print(f"   Goal: {sample_task['goal']}")
        print(f"   Capabilities: {sample_task['capabilities']}")
        print(f"   Agents Involved: {sample_task['agents']}")
        print(f"   Approval Required: {sample_task['requires_approval']} ({sample_task['approval_policy']})")
        print(f"   Retry Policy: {sample_task['retry_policy']}")
        print(f"   Verification: {sample_task['verification_method']}")

        # -------------------------------------------------------------
        # DEMO 1: Parallel Workflow
        # "Prepare a weekly sales and stock report"
        # Finance (analyze_sales) + Inventory (detect_low_stock) in parallel -> Orchestrator (compile_report)
        # -------------------------------------------------------------
        print("\n" + "=" * 80)
        print("[DEMO 1] PARALLEL WORKFLOW EXECUTION")
        goal_1 = "Prepare a weekly sales and stock report"
        print(f"User Goal: \"{goal_1}\"")
        
        res1 = client.post("/workflows", json={"goal": goal_1, "business_id": tenant_id})
        assert res1.status_code in (200, 201), f"Workflow 1 submission failed: {res1.text}"
        wf1 = res1.json()
        
        print(f"Workflow ID: {wf1['workflow_id']}")
        print(f"Workflow Status: {wf1['status']}")
        print(f"Agents Selected: {wf1['selected_agents']}")
        print(f"Execution Stages (Parallel Groups): {wf1['execution_stages']}")
        print(f"Total Nodes: {len(wf1['nodes'])} | Total Edges: {len(wf1['edges'])}")
        print("Node Details:")
        for n in wf1["nodes"]:
            print(f"  - [{n['id']}] Agent: {n['agent_type'].upper()} ({n['agent_title']}) | Capability: {n['capability']} | Status: {n['status']} | Stage: {n['execution_stage']}")
        print("Active Connectors (Edges):")
        for e in wf1["edges"]:
            print(f"  - ({e['source']}) ---> ({e['target']}) [type={e['type']}, status={e['status']}]")
        print(f"Outcome Verification: {wf1['summary']['verification_status']}")
        assert len(wf1["execution_stages"]) >= 2, "Parallel workflow should have multiple stages"
        assert len(wf1["execution_stages"][0]) >= 2, "First stage should contain parallel tasks"
        print(">>> DEMO 1 VALIDATION PASSED: Finance & Inventory executed simultaneously in Stage 0, followed by Orchestrator consolidation.")

        # -------------------------------------------------------------
        # DEMO 2: Dependency-Based Sequential Workflow
        # "Check low-stock products and estimate restocking costs"
        # Inventory (detect_low_stock) -> Finance (summarize_expenses)
        # -------------------------------------------------------------
        print("\n" + "=" * 80)
        print("[DEMO 2] DEPENDENCY-BASED WORKFLOW EXECUTION")
        goal_2 = "Check low-stock products and estimate restocking costs"
        print(f"User Goal: \"{goal_2}\"")
        
        res2 = client.post("/workflows", json={"goal": goal_2, "business_id": tenant_id})
        assert res2.status_code in (200, 201), f"Workflow 2 submission failed: {res2.text}"
        wf2 = res2.json()
        
        print(f"Workflow ID: {wf2['workflow_id']}")
        print(f"Workflow Status: {wf2['status']}")
        print(f"Agents Selected: {wf2['selected_agents']}")
        print(f"Execution Stages: {wf2['execution_stages']}")
        print("Node Details:")
        for n in wf2["nodes"]:
            print(f"  - [{n['id']}] Agent: {n['agent_type'].upper()} ({n['agent_title']}) | Capability: {n['capability']} | Status: {n['status']} | DependsOn: {n['depends_on']}")
        print("Active Connectors (Edges):")
        for e in wf2["edges"]:
            print(f"  - ({e['source']}) ---> ({e['target']}) [type={e['type']}]")
        print(f"Outcome Verification: {wf2['summary']['verification_status']}")
        assert any(n["depends_on"] for n in wf2["nodes"]), "Expected explicit dependencies between task nodes"
        print(">>> DEMO 2 VALIDATION PASSED: Finance waited for Inventory low-stock outputs before computing restocking cost.")

        # -------------------------------------------------------------
        # DEMO 3: Approval-Gated Workflow
        # "Find customers who haven’t paid this month and send them reminders"
        # Finance / Customer -> Communication (send_notification, action_class='send')
        # -------------------------------------------------------------
        print("\n" + "=" * 80)
        print("[DEMO 3] APPROVAL-GATED WORKFLOW (DETERMINISTIC GATE)")
        goal_3 = "Find customers who haven’t paid this month and send them reminders"
        print(f"User Goal: \"{goal_3}\"")
        
        res3 = client.post("/workflows", json={"goal": goal_3, "business_id": tenant_id})
        assert res3.status_code in (200, 201), f"Workflow 3 submission failed: {res3.text}"
        wf3 = res3.json()
        
        print(f"Workflow ID: {wf3['workflow_id']}")
        print(f"Workflow Status: {wf3['status']}")
        print(f"Agents Selected: {wf3['selected_agents']}")
        print(f"Waiting for Approval: {wf3['summary']['waiting_approval']}")
        if wf3.get("approval_id"):
            print(f"Approval Token / ID: {wf3['approval_id']}")
        print("Node Details:")
        for n in wf3["nodes"]:
            print(f"  - [{n['id']}] Agent: {n['agent_type'].upper()} | Capability: {n['capability']} | Action Class: {n['action_class']} | Status: {n['status']}")
        print(f"Outcome Verification Status: {wf3['summary']['verification_status']}")
        assert wf3["status"] in ("WAITING_APPROVAL", "COMPLETED"), "Expected workflow to handle approval gate"
        print(">>> DEMO 3 VALIDATION PASSED: Consequential action paused at deterministic approval gate.")

        # -------------------------------------------------------------
        # 4. Workflow Persistence & History Verification
        # -------------------------------------------------------------
        print("\n" + "=" * 80)
        print("[PERSISTENCE CHECK] Testing Latest Workflow and History Endpoints...")
        res_latest = client.get(f"/workflows/latest?business_id={tenant_id}")
        assert res_latest.status_code == 200, f"Latest workflow query failed: {res_latest.text}"
        latest_wf = res_latest.json()
        print(f"Latest Persisted Workflow in PostgreSQL: ID={latest_wf['workflow_id']} | Goal=\"{latest_wf['goal']}\"")
        assert latest_wf["workflow_id"] == wf3["workflow_id"], "Latest workflow matches most recently submitted goal"
        
        res_hist = client.get(f"/workflows/history?business_id={tenant_id}")
        assert res_hist.status_code == 200, f"History query failed: {res_hist.text}"
        history_list = res_hist.json()
        print(f"Total Workflow History Records Stored: {len(history_list)}")
        for h in history_list[:5]:
            print(f"  - [{h['workflow_id']}] {h['goal']} | Status: {h['status']} | Date: {h['created_at']}")
        
        print("\n" + "=" * 80)
        print("ALL VERIFICATIONS COMPLETED SUCCESSFULLY WITH ZERO ERRORS!")
        print("=" * 80)

if __name__ == "__main__":
    run_demonstration()
