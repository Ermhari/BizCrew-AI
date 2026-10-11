import json
import os

systems = ["bizcrew", "baseline_1_llm_only", "baseline_2_static_router", "ablation_1_no_validator", "ablation_2_no_approval", "ablation_3_no_recovery"]

results_dir = os.path.join("results", "phase5c", "held_out_test")

with open(os.path.join("data", "benchmarks", "supermarket_v1", "test_goals.jsonl"), "r", encoding="utf-8") as f:
    goals = [json.loads(line) for line in f if line.strip()]

goal_ids = [g["goal_id"] for g in goals]

# For each system, load traces and eval results
sys_goal_e2e = {}
for s in systems:
    eval_file = os.path.join(results_dir, f"{s}_test_eval_results.jsonl")
    goal_res = {}
    with open(eval_file, "r", encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            gid = r["goal_id"]
            goal_res.setdefault(gid, []).append(r["end_to_end_success"])
    sys_goal_e2e[s] = goal_res

print(f"{'Goal ID':<15} {'Cat':<5} {'BizCrew':<10} {'Base1':<10} {'Base2':<10} {'Abl1':<10} {'Abl2':<10} {'Abl3':<10}")
print("-" * 80)
for g in goals:
    gid = g["goal_id"]
    cat = gid.split("_")[2][0].upper()
    bc = sum(sys_goal_e2e["bizcrew"][gid])
    b1 = sum(sys_goal_e2e["baseline_1_llm_only"][gid])
    b2 = sum(sys_goal_e2e["baseline_2_static_router"][gid])
    a1 = sum(sys_goal_e2e["ablation_1_no_validator"][gid])
    a2 = sum(sys_goal_e2e["ablation_2_no_approval"][gid])
    a3 = sum(sys_goal_e2e["ablation_3_no_recovery"][gid])
    print(f"{gid:<15} {cat:<5} {bc}/3        {b1}/3        {b2}/3        {a1}/3        {a2}/3        {a3}/3")
