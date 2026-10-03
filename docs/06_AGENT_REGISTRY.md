# 06 - Agent Registry

## 1. Architectural Role & Two-Tier Control Model
Agents in BizCrew AI are **stateless execution units** managed deterministically by the orchestrator.
The architecture distinguishes between two execution layers:
1. **Control Plane (`orchestrator`):** Manages cross-domain workflow synthesis and direct operator interaction.
2. **Worker Agents:** 5 specialized stateless domain workers executing bounded business capabilities.

- The LLM does **NOT** select or invoke agents directly.
- The LLM selects capabilities from the fixed 25-capability taxonomy.
- The Orchestrator resolves the capability to its designated layer/agent via this static Agent Registry.

## 2. Fixed MVP Worker Agents
The worker workforce comprises five specialized domain agents:

| Agent Name | Primary Business Domain | Permitted Action Classes | Responsibilities |
|---|---|---|---|
| **Customer Agent** | Customer Data & CRM | `read`, `draft`, `modify` | Customer segmentation, profile management, activity histories. |
| **Finance Agent** | Invoicing, Receivables & Accounting | `read`, `draft` | Sales analysis, expense summarization, revenue trends, profit calculation. |
| **Inventory Agent** | Stock & Product Management | `read`, `draft`, `money` | Stock levels, threshold alerts, reorder planning, supplier order dispatches. |
| **Marketing Agent** | Campaigns & Copywriting | `read`, `draft` | Campaign design, promotional copy drafting, audience targeting. |
| **Communication Agent** | Multi-Channel Dispatch | `draft`, `send` | Message preparation, batch dispatch via SMTP/Mailpit, WhatsApp, and Meta. |

---

## 3. Authoritative Capability-to-Agent Mapping (25 Capabilities)

### Control Plane (`orchestrator`)
- `request_owner_clarification` (`read` - Automatic, `ui_prompt`)
- `compile_report` (`draft` - Automatic, `report_builder`)

### Customer Agent (`customer_agent`)
- `detect_inactive_customers` (`read`)
- `segment_customers` (`read`)
- `get_purchase_history` (`read`)
- `update_customer_segment` (`modify` - Approval Required)

### Finance Agent (`finance_agent`)
- `analyze_sales` (`read`)
- `compute_revenue_trend` (`read`)
- `summarize_expenses` (`read`)
- `list_pending_payments` (`read`)
- `estimate_campaign_cost` (`read`)
- `analyze_profit` (`read`)

### Inventory Agent (`inventory_agent`)
- `get_stock_level` (`read`)
- `detect_low_stock` (`read`)
- `predict_stockout` (`read`)
- `rank_product_movement` (`read`)
- `prepare_reorder_list` (`draft`)
- `place_supplier_order` (`money` - Approval Required)

### Marketing Agent (`marketing_agent`)
- `create_offer` (`draft`)
- `generate_ad_copy` (`draft`)
- `measure_campaign_response` (`read`)

### Communication Agent (`communication_agent`)
- `prepare_message_batch` (`draft`)
- `send_message_batch` (`send` - Approval Required)
- `check_delivery_status` (`read`)
- `publish_social_post` (`send` - Approval Required)

---

## 4. Agent Execution Contract
Agents must be strictly stateless and follow this execution lifecycle:
1. Receive validated inputs, tenant context (`business_id`), and authorized tool handles.
2. Execute business logic or tool call.
3. Return schema-conforming outputs.
4. Persist no session state across executions.
