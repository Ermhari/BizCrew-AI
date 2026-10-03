# 09 - LLM Planning

## 1. LLM Role & Model
- **Model:** GLM-5.3-Flash.
- **Responsibility:** Probabilistic intent parsing, capability matching, initial DAG plan generation, and bounded re-planning proposals.

## 2. Strict Plan Contract
The LLM generates JSON conforming strictly to the following minimal structure:
```json
{
  "goal": "Re-engage customers who have not ordered in 60 days with a 10% discount",
  "tasks": [
    {
      "task_id": "t1",
      "capability": "get_inactive_customers",
      "inputs": {
        "days_inactive": 60
      },
      "depends_on": []
    },
    {
      "task_id": "t2",
      "capability": "draft_reengagement_email",
      "inputs": {
        "customer_list": "$t1.customer_list",
        "discount_percent": 10
      },
      "depends_on": ["t1"]
    },
    {
      "task_id": "t3",
      "capability": "send_batch_email",
      "inputs": {
        "drafts": "$t2.drafts"
      },
      "depends_on": ["t2"]
    }
  ]
}
```

## 3. Forbidden LLM Fields
The LLM must **NEVER** output:
- `business_id` (Injected solely by trusted code)
- `workflow_id` (Generated securely by orchestrator)
- `agent` (Resolved deterministically via registry)
- `tool` (Resolved deterministically via registry/permissions)
- `action_class` (Enforced from fixed capability definitions)
- `requires_approval` (Calculated deterministically by policy)
- `approved_ref` (Injected only upon human cryptographic sign-off)

## 4. Reference Grammar
Downstream tasks reference upstream task outputs using the grammar:
`$<task_id>.<field_name>` (e.g. `$t1.customer_list`).
The orchestrator resolves and validates these references prior to task execution.

## 5. Privacy & Prompt Injection Defenses
- **Data Minimization:** Raw customer PII (names, phone numbers, email addresses) is not sent to the LLM during planning. The planner receives only capability schemas, business rules, and aggregate descriptors.
- **Untrusted Input Handling:** Natural language business inputs or customer-provided text are treated as untrusted data strings, wrapped in strict structural delimiters, and never executed as system instructions.

## 6. Planning Prompts & Correction Loop
- **Max Correction Attempts:** 2 attempts. If the LLM generates an invalid DAG after 2 correction cycles, the system stops and requests user clarification.
- **Prompt Templates:** [WAITING FOR APPROVED SPECIFICATION]
