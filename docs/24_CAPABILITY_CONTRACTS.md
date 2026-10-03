# 24 - Capability Contract Catalogue (Fixed 25-Taxonomy)

## 1. Specification Overview & Governance
This document specifies the formal input/output contracts, security boundaries, and execution parameters for all 25 canonical business capabilities in BizCrew AI.

### Architectural Rules (Non-Negotiable):
1. **Fixed Taxonomy:** Exactly 25 capabilities. No capabilities may be added, renamed, merged, or split.
2. **Two-Tier Agent & Control Model:**
   - **Control Plane (`orchestrator`):** Owns workflow-level execution capabilities that bridge multiple domains or interact with the system operator: `request_owner_clarification` and `compile_report`.
   - **Worker Agents:** 5 specialized stateless domain workers (`customer_agent`, `finance_agent`, `inventory_agent`, `marketing_agent`, `communication_agent`).
3. **Execution vs. Persistence Separation:**
   - PostgreSQL is the primary persistence and state layer. It is **not** the execution tool for non-database capabilities.
   - Distinct execution tools are mapped strictly per capability (`cost_calculator`, `moving_average`, `template_renderer`, `llm_generate`, `report_builder`, `ui_prompt`, `supplier_api`/`supplier_simulator`, `smtp_mailpit`, `whatsapp_simulator`, `meta_simulator`).
4. **Schema Separation:**
   - **LLM Plan Contract:** GLM-5.3-Flash outputs only `goal`, and `tasks` (`task_id`, `capability`, `inputs`, `depends_on`).
   - **Deterministic Code Enrichment:** The orchestrator resolves and injects `business_id`, `workflow_id`, `agent_id`, `tool`, `action_class`, `permissions`, `approval_requirement`, `verification_rule`, and `execution_state`.
5. **Reference Resolution Grammar:** Downstream tasks legally reference validated upstream output fields via `$<task_id>.<field_name>` (e.g. `$t1.customer_ids`). References are resolved against `workflow_outputs` before task execution.
6. **Approval Derivation:** Action classes `send`, `money`, and `modify` strictly require operator approval (`requires_approval: true`). Action classes `read` and `draft` proceed automatically (`requires_approval: false`).
7. **Verification Layering:** Distinguishes structural `schema_validation` from deterministic `business_rule_validation` (checking Business Memory limits like discount caps), `sql_reaggregation`, and `simulator_ledger`.

---

## 2. Summary Master Matrix

| # | Capability Name | Owning Layer / Agent | Action Class | Requires Approval | Execution Tool(s) | Verification Rule |
|---|---|---|---|---|---|---|
| 1 | `analyze_sales` | `finance_agent` | `read` | No | `postgres_repo` | `sql_reaggregation` |
| 2 | `compute_revenue_trend` | `finance_agent` | `read` | No | `postgres_repo` | `sql_reaggregation` |
| 3 | `summarize_expenses` | `finance_agent` | `read` | No | `postgres_repo` | `sql_reaggregation` |
| 4 | `list_pending_payments` | `finance_agent` | `read` | No | `postgres_repo` | `sql_reaggregation` |
| 5 | `estimate_campaign_cost` | `finance_agent` | `read` | No | `cost_calculator` | `deterministic_calculation` |
| 6 | `analyze_profit` | `finance_agent` | `read` | No | `postgres_repo` | `sql_reaggregation` |
| 7 | `detect_inactive_customers` | `customer_agent` | `read` | No | `postgres_repo` | `sql_reaggregation` |
| 8 | `segment_customers` | `customer_agent` | `read` | No | `postgres_repo` | `sql_reaggregation` |
| 9 | `get_purchase_history` | `customer_agent` | `read` | No | `postgres_repo` | `sql_reaggregation` |
| 10 | `update_customer_segment` | `customer_agent` | `modify` | **Yes** | `postgres_repo` | `database_reread` |
| 11 | `get_stock_level` | `inventory_agent` | `read` | No | `postgres_repo` | `sql_reaggregation` |
| 12 | `detect_low_stock` | `inventory_agent` | `read` | No | `postgres_repo` | `sql_reaggregation` |
| 13 | `predict_stockout` | `inventory_agent` | `read` | No | `postgres_repo`, `moving_average` | `sql_reaggregation` |
| 14 | `rank_product_movement` | `inventory_agent` | `read` | No | `postgres_repo` | `sql_reaggregation` |
| 15 | `prepare_reorder_list` | `inventory_agent` | `draft` | No | `postgres_repo` | `schema_validation` |
| 16 | `place_supplier_order` | `inventory_agent` | `money` | **Yes** | `supplier_api`, `supplier_simulator` | `supplier_ledger` |
| 17 | `create_offer` | `marketing_agent` | `draft` | No | `llm_generate` | `business_rule_validation` |
| 18 | `generate_ad_copy` | `marketing_agent` | `draft` | No | `llm_generate` | `schema_validation` |
| 19 | `measure_campaign_response` | `marketing_agent` | `read` | No | `postgres_repo` | `sql_reaggregation` |
| 20 | `prepare_message_batch` | `communication_agent` | `draft` | No | `template_renderer` | `schema_validation` |
| 21 | `send_message_batch` | `communication_agent` | `send` | **Yes** | `smtp_mailpit`, `whatsapp_simulator` | `simulator_ledger` |
| 22 | `check_delivery_status` | `communication_agent` | `read` | No | `smtp_mailpit`, `whatsapp_simulator` | `simulator_ledger` |
| 23 | `publish_social_post` | `communication_agent` | `send` | **Yes** | `meta_simulator` | `simulator_ledger` |
| 24 | `request_owner_clarification`| `orchestrator` | `read` | No | `ui_prompt` | `ui_response_received` |
| 25 | `compile_report` | `orchestrator` | `draft` | No | `report_builder` | `schema_validation` |

---

## 3. Individual Capability Contracts

### 3.1 Finance Agent Capabilities

#### Capability 01: `analyze_sales`
- **Purpose:** Aggregates gross sales, net sales, order volume, and average order value across an historical window.
- **Owning Agent:** `finance_agent`
- **Action Class:** `read` (Automatic, no approval required)
- **Required Permissions:** `finance:sales:read`
- **Tenant Scope:** Mandatory `business_id` scoping
- **Allowed Tools:** `postgres_repo`
- **Side-Effect Behavior:** None (Read-only query)
- **Verification Rule:** `sql_reaggregation` (Independent re-computation of sales sums)
- **Retry Policy:** Up to 3 retries with exponential backoff on transient DB timeouts.
- **Allowed Feeder Capabilities:** None (Root data extraction)
- **Input Specification:**
  - `start_date` (`string`, format: date, required): Window start date (YYYY-MM-DD).
  - `end_date` (`string`, format: date, required): Window end date (YYYY-MM-DD).
  - `category_id` (`string`, optional): Product category filter.
- **Output Specification:**
  - `total_gross_sales` (`number`): Sum total of gross transactions.
  - `total_net_sales` (`number`): Net transaction sum after discounts/refunds.
  - `total_orders` (`integer`): Count of completed orders.
  - `average_order_value` (`number`): Net sales / order count.
  - `top_product_ids` (`array of strings`): Top selling product IDs.
- **Referenceable Fields:** `$tX.total_gross_sales`, `$tX.total_net_sales`, `$tX.total_orders`, `$tX.average_order_value`, `$tX.top_product_ids`

#### Capability 02: `compute_revenue_trend`
- **Purpose:** Calculates revenue directionality and growth rate over consecutive historical intervals.
- **Owning Agent:** `finance_agent`
- **Action Class:** `read` (Automatic)
- **Required Permissions:** `finance:revenue:read`
- **Allowed Tools:** `postgres_repo`
- **Verification Rule:** `sql_reaggregation`
- **Allowed Feeder Capabilities:** `analyze_sales`
- **Inputs:** `interval` (`enum: daily, weekly, monthly`, required), `periods` (`integer 2-52`, required).
- **Outputs:** `trend_direction` (`enum: growing, declining, flat`), `growth_rate_pct` (`number`), `series_points` (`array of {period, revenue}`).
- **Referenceable Fields:** `$tX.trend_direction`, `$tX.growth_rate_pct`, `$tX.series_points`

#### Capability 03: `summarize_expenses`
- **Purpose:** Aggregates operating expenses and breaks down costs by operational category.
- **Owning Agent:** `finance_agent`
- **Action Class:** `read` (Automatic)
- **Required Permissions:** `finance:expenses:read`
- **Allowed Tools:** `postgres_repo`
- **Verification Rule:** `sql_reaggregation`
- **Inputs:** `start_date` (`string`, required), `end_date` (`string`, required).
- **Outputs:** `total_expenses` (`number`), `expense_breakdown` (`object`), `major_cost_category` (`string`).
- **Referenceable Fields:** `$tX.total_expenses`, `$tX.expense_breakdown`, `$tX.major_cost_category`

#### Capability 04: `list_pending_payments`
- **Purpose:** Identifies outstanding accounts receivable, overdue customer invoices, and aging statistics.
- **Owning Agent:** `finance_agent`
- **Action Class:** `read` (Automatic)
- **Required Permissions:** `finance:invoices:read`
- **Allowed Tools:** `postgres_repo`
- **Verification Rule:** `sql_reaggregation`
- **Inputs:** `days_overdue_threshold` (`integer`, default: 0), `limit` (`integer 1-500`, default: 100).
- **Outputs:** `total_outstanding_amount` (`number`), `pending_payment_count` (`integer`), `pending_invoices` (`array of {invoice_id, customer_id, amount_due, due_date, days_overdue}`).
- **Referenceable Fields:** `$tX.total_outstanding_amount`, `$tX.pending_payment_count`, `$tX.pending_invoices`

#### Capability 05: `estimate_campaign_cost`
- **Purpose:** Deterministically computes projected messaging fees and promotional discount liabilities against Business Memory budget caps.
- **Owning Agent:** `finance_agent`
- **Action Class:** `read` (Automatic)
- **Required Permissions:** `finance:budgets:read`
- **Allowed Tools:** `cost_calculator` (PostgreSQL provides historical rates/rules; calculator executes calculation)
- **Verification Rule:** `deterministic_calculation`
- **Allowed Feeders:** `detect_inactive_customers`, `segment_customers`, `prepare_message_batch`
- **Inputs:** `target_audience_size` (`integer >= 1`, required), `channel` (`enum: email, whatsapp, sms, meta_ad`, required), `estimated_discount_cost_per_user` (`number`, default: 0).
- **Outputs:** `messaging_fee_estimate` (`number`), `discount_liability_estimate` (`number`), `total_estimated_cost` (`number`), `is_within_budget` (`boolean`).
- **Referenceable Fields:** `$tX.total_estimated_cost`, `$tX.is_within_budget`

#### Capability 06: `analyze_profit`
- **Purpose:** Computes net profit and margins by reconciling revenue against cost of goods sold and operating overhead.
- **Owning Agent:** `finance_agent`
- **Action Class:** `read` (Automatic)
- **Required Permissions:** `finance:reports:read`
- **Allowed Tools:** `postgres_repo`
- **Verification Rule:** `sql_reaggregation`
- **Allowed Feeders:** `analyze_sales`, `summarize_expenses`
- **Inputs:** `start_date` (`string`, required), `end_date` (`string`, required).
- **Outputs:** `gross_revenue` (`number`), `total_costs` (`number`), `net_profit` (`number`), `profit_margin_pct` (`number`).
- **Referenceable Fields:** `$tX.gross_revenue`, `$tX.total_costs`, `$tX.net_profit`, `$tX.profit_margin_pct`

---

### 3.2 Customer Agent Capabilities

#### Capability 07: `detect_inactive_customers`
- **Purpose:** Identifies customer accounts with no recorded transactions within a specified threshold.
- **Owning Agent:** `customer_agent`
- **Action Class:** `read` (Automatic)
- **Required Permissions:** `customers:read`
- **Allowed Tools:** `postgres_repo`
- **Verification Rule:** `sql_reaggregation`
- **Data Privacy:** Raw customer PII is shielded; only pseudonymized IDs are emitted.
- **Inputs:** `inactive_days` (`integer >= 1`, default: 60, required), `min_prior_orders` (`integer >= 0`, default: 1), `limit` (`integer 1-5000`, default: 500).
- **Outputs:** `inactive_count` (`integer`), `customer_ids` (`array of strings`), `average_days_inactive` (`number`).
- **Referenceable Fields:** `$tX.inactive_count`, `$tX.customer_ids`, `$tX.average_days_inactive`

#### Capability 08: `segment_customers`
- **Purpose:** Groups customers into behavioral cohorts based on RFM metrics or threshold criteria.
- **Owning Agent:** `customer_agent`
- **Action Class:** `read` (Automatic)
- **Required Permissions:** `customers:read`
- **Allowed Tools:** `postgres_repo`
- **Verification Rule:** `sql_reaggregation`
- **Allowed Feeders:** `detect_inactive_customers`, `get_purchase_history`
- **Inputs:** `segment_criteria` (`enum: rfm_vip, frequent_buyers, high_spenders, at_risk, churned, bargain_hunters`, required), `custom_thresholds` (`object`, optional).
- **Outputs:** `segment_name` (`string`), `matched_customer_count` (`integer`), `customer_ids` (`array of strings`), `segment_characteristics` (`object`).
- **Referenceable Fields:** `$tX.segment_name`, `$tX.matched_customer_count`, `$tX.customer_ids`, `$tX.segment_characteristics`

#### Capability 09: `get_purchase_history`
- **Purpose:** Retrieves aggregated order histories and product affinity patterns for specific customer IDs.
- **Owning Agent:** `customer_agent`
- **Action Class:** `read` (Automatic)
- **Required Permissions:** `customers:orders:read`
- **Allowed Tools:** `postgres_repo`
- **Verification Rule:** `sql_reaggregation`
- **Allowed Feeders:** `detect_inactive_customers`, `segment_customers`
- **Inputs:** `customer_ids` (`array of strings`, required), `max_lookback_days` (`integer`, default: 365).
- **Outputs:** `total_orders_analyzed` (`integer`), `frequently_purchased_product_ids` (`array of strings`), `category_preferences` (`object`).
- **Referenceable Fields:** `$tX.total_orders_analyzed`, `$tX.frequently_purchased_product_ids`, `$tX.category_preferences`

#### Capability 10: `update_customer_segment`
- **Purpose:** Mutates customer records by applying or updating segment tags in the primary database.
- **Owning Agent:** `customer_agent`
- **Action Class:** `modify` (**APPROVAL REQUIRED**)
- **Required Permissions:** `customers:segments:write`
- **Allowed Tools:** `postgres_repo`
- **Side-Effect Behavior:** Updates database rows in primary tenant store.
- **Verification Rule:** `database_reread` (Verifies target customer rows reflect the updated segment tag)
- **Allowed Feeders:** `detect_inactive_customers`, `segment_customers`
- **Inputs:** `customer_ids` (`array of strings`, required), `target_segment_tag` (`string`, required), `action` (`enum: add, remove, replace`, default: add).
- **Outputs:** `updated_customer_count` (`integer`), `segment_tag_applied` (`string`), `status` (`enum: SUCCESS, PARTIAL, FAILED`).
- **Referenceable Fields:** `$tX.updated_customer_count`, `$tX.segment_tag_applied`, `$tX.status`

---

### 3.3 Inventory Agent Capabilities

#### Capability 11: `get_stock_level`
- **Purpose:** Queries current on-hand quantities, reorder points, and unit costs for inventory items.
- **Owning Agent:** `inventory_agent`
- **Action Class:** `read` (Automatic)
- **Required Permissions:** `inventory:read`
- **Allowed Tools:** `postgres_repo`
- **Verification Rule:** `sql_reaggregation`
- **Inputs:** `product_ids` (`array of strings`, optional), `category_id` (`string`, optional).
- **Outputs:** `total_products_checked` (`integer`), `items` (`array of {product_id, product_name, current_stock, reorder_threshold, unit_cost}`).
- **Referenceable Fields:** `$tX.total_products_checked`, `$tX.items`

#### Capability 12: `detect_low_stock`
- **Purpose:** Filters products where on-hand quantity is at or below the reorder point plus buffer.
- **Owning Agent:** `inventory_agent`
- **Action Class:** `read` (Automatic)
- **Required Permissions:** `inventory:read`
- **Allowed Tools:** `postgres_repo`
- **Verification Rule:** `sql_reaggregation`
- **Allowed Feeders:** `get_stock_level`
- **Inputs:** `buffer_percentage` (`number`, default: 10.0), `category_id` (`string`, optional).
- **Outputs:** `low_stock_count` (`integer`), `critical_items` (`array of {product_id, product_name, current_stock, reorder_threshold, deficit, primary_supplier_id}`).
- **Referenceable Fields:** `$tX.low_stock_count`, `$tX.critical_items`

#### Capability 13: `predict_stockout`
- **Purpose:** Projects days until stockout for products based on historical sales velocity and moving averages.
- **Owning Agent:** `inventory_agent`
- **Action Class:** `read` (Automatic)
- **Required Permissions:** `inventory:read`
- **Allowed Tools:** `postgres_repo`, `moving_average` (PostgreSQL pulls historical movements; moving_average computes burn projection)
- **Verification Rule:** `sql_reaggregation`
- **Allowed Feeders:** `get_stock_level`, `detect_low_stock`, `rank_product_movement`
- **Inputs:** `forecast_horizon_days` (`integer 7-90`, default: 30, required), `burn_rate_window_days` (`integer 7-180`, default: 30).
- **Outputs:** `at_risk_product_count` (`integer`), `predictions` (`array of {product_id, product_name, estimated_days_to_stockout, predicted_stockout_date, daily_sales_velocity, recommended_reorder_quantity}`).
- **Referenceable Fields:** `$tX.at_risk_product_count`, `$tX.predictions`

#### Capability 14: `rank_product_movement`
- **Purpose:** Evaluates product inventory velocity to categorize items into fast movers and dead/slow stock.
- **Owning Agent:** `inventory_agent`
- **Action Class:** `read` (Automatic)
- **Required Permissions:** `inventory:read`, `finance:sales:read`
- **Allowed Tools:** `postgres_repo`
- **Verification Rule:** `sql_reaggregation`
- **Allowed Feeders:** `analyze_sales`
- **Inputs:** `ranking_metric` (`enum: units_sold, revenue_generated, turnover_ratio`, required), `lookback_days` (`integer >= 7`, default: 30), `limit` (`integer 1-100`, default: 20).
- **Outputs:** `fast_movers` (`array of {product_id, product_name, metric_value, rank}`), `slow_movers` (`array of {product_id, product_name, days_since_last_sale, units_in_stock}`).
- **Referenceable Fields:** `$tX.fast_movers`, `$tX.slow_movers`

#### Capability 15: `prepare_reorder_list`
- **Purpose:** Stages a proposed purchase order grouping deficit products by primary supplier.
- **Owning Agent:** `inventory_agent`
- **Action Class:** `draft` (Automatic)
- **Required Permissions:** `inventory:read`, `suppliers:read`
- **Allowed Tools:** `postgres_repo`
- **Side-Effect Behavior:** Stages draft in workflow memory (no financial or external side effects).
- **Verification Rule:** `schema_validation`
- **Allowed Feeders:** `detect_low_stock`, `predict_stockout`, `get_stock_level`
- **Inputs:** `items` (`array of {product_id, recommended_reorder_quantity}`, required), `target_days_of_stock` (`integer >= 7`, default: 30).
- **Outputs:** `reorder_draft_id` (`string`), `total_estimated_cost` (`number`), `supplier_orders` (`array of {supplier_id, supplier_name, line_items, subtotal}`).
- **Referenceable Fields:** `$tX.reorder_draft_id`, `$tX.total_estimated_cost`, `$tX.supplier_orders`

#### Capability 16: `place_supplier_order`
- **Purpose:** Transmits authorized purchase orders to external suppliers via API or simulator, and registers obligations in provider ledger.
- **Owning Agent:** `inventory_agent`
- **Action Class:** `money` (**APPROVAL REQUIRED**)
- **Required Permissions:** `inventory:orders:write`, `finance:payments:authorize`
- **Allowed Tools:** `supplier_api`, `supplier_simulator` (External supplier transmission tools; PostgreSQL records final state)
- **Side-Effect Architecture Flow:**
  $$\text{prepare\_reorder\_list} \longrightarrow \text{Approval Gate} \longrightarrow \text{place\_supplier\_order} \longrightarrow \text{supplier\_api/simulator} \longrightarrow \text{Provider Ledger} \longrightarrow \text{Independent Verification}$$
- **Side-Effect Behavior:** External supplier transmission; financial commitment.
- **Verification Rule:** `supplier_ledger` (Confirms supplier API acceptance and transaction receipt)
- **Idempotency Key:** `workflow_id:task_id:reorder_draft_id`
- **Allowed Feeders:** `prepare_reorder_list`
- **Inputs:** `reorder_draft_id` (`string`, required), `supplier_orders` (`array of objects`, required), `max_authorized_amount` (`number >= 0`, required).
- **Outputs:** `purchase_order_ids` (`array of strings`), `total_committed_amount` (`number`), `order_status` (`enum: SUBMITTED, PENDING_CONFIRMATION, REJECTED`).
- **Referenceable Fields:** `$tX.purchase_order_ids`, `$tX.total_committed_amount`, `$tX.order_status`

---

### 3.4 Marketing Agent Capabilities

#### Capability 17: `create_offer`
- **Purpose:** Synthesizes a promotional discount offer or coupon structure based on audience and campaign goals.
- **Owning Agent:** `marketing_agent`
- **Action Class:** `draft` (Automatic)
- **Required Permissions:** `marketing:promotions:write`
- **Allowed Tools:** `llm_generate` (Drafting creative offer terms and codes)
- **Side-Effect Behavior:** Stages offer in workflow memory.
- **Verification Rule:** `business_rule_validation` (Deterministic verification validating generated discount rate against tenant `business_memory` limits; rejects any offer exceeding policy, e.g. 20% proposed vs 15% max allowed).
- **Allowed Feeders:** `detect_inactive_customers`, `segment_customers`, `detect_low_stock`
- **Inputs:** `offer_type` (`enum: percentage_discount, fixed_amount, bogo, free_shipping`, required), `discount_value` (`number >= 0`, required), `minimum_order_value` (`number >= 0`, default: 0), `validity_days` (`integer >= 1`, default: 14), `campaign_theme` (`string`, optional).
- **Outputs:** `offer_id` (`string`), `promo_code` (`string`), `terms_summary` (`string`), `discount_value` (`number`), `expires_at` (`string`).
- **Referenceable Fields:** `$tX.offer_id`, `$tX.promo_code`, `$tX.terms_summary`, `$tX.discount_value`, `$tX.expires_at`

#### Capability 18: `generate_ad_copy`
- **Purpose:** Generates channel-tailored advertising copy, promotional headlines, and calls-to-action.
- **Owning Agent:** `marketing_agent`
- **Action Class:** `draft` (Automatic)
- **Required Permissions:** `marketing:content:draft`
- **Allowed Tools:** `llm_generate`
- **Side-Effect Behavior:** Staged in workflow memory.
- **Verification Rule:** `schema_validation`
- **Allowed Feeders:** `create_offer`, `detect_inactive_customers`, `rank_product_movement`
- **Inputs:** `channel` (`enum: email, whatsapp, instagram, facebook, sms`, required), `promo_details` (`string`, required), `tone` (`enum: friendly, professional, urgent, playful`, default: friendly), `product_focus` (`string`, optional).
- **Outputs:** `headline` (`string`), `body_text` (`string`), `call_to_action` (`string`), `estimated_character_count` (`integer`).
- **Referenceable Fields:** `$tX.headline`, `$tX.body_text`, `$tX.call_to_action`, `$tX.estimated_character_count`

#### Capability 19: `measure_campaign_response`
- **Purpose:** Evaluates recipient conversions, coupon redemptions, and revenue attributed to a dispatched campaign.
- **Owning Agent:** `marketing_agent`
- **Action Class:** `read` (Automatic)
- **Required Permissions:** `marketing:campaigns:read`
- **Allowed Tools:** `postgres_repo`
- **Verification Rule:** `sql_reaggregation`
- **Allowed Feeders:** `send_message_batch`, `publish_social_post`, `create_offer`
- **Inputs:** `campaign_id` (`string`, required), `measurement_window_days` (`integer >= 1`, default: 7).
- **Outputs:** `total_delivered` (`integer`), `redemption_count` (`integer`), `conversion_rate_pct` (`number`), `attributed_revenue` (`number`), `return_on_campaign_spend` (`number`).
- **Referenceable Fields:** `$tX.total_delivered`, `$tX.redemption_count`, `$tX.conversion_rate_pct`, `$tX.attributed_revenue`, `$tX.return_on_campaign_spend`

---

### 3.5 Communication Agent Capabilities

#### Capability 20: `prepare_message_batch`
- **Purpose:** Assembles rendered personalized messages mapping recipient IDs to templates, and generates approval hashes.
- **Owning Agent:** `communication_agent`
- **Action Class:** `draft` (Automatic)
- **Required Permissions:** `communication:messages:draft`
- **Allowed Tools:** `template_renderer`
- **Side-Effect Behavior:** Staged in workflow memory. Emits `recipient_list_hash` and `content_hash` for approval binding.
- **Verification Rule:** `schema_validation`
- **Allowed Feeders:** `detect_inactive_customers`, `segment_customers`, `generate_ad_copy`, `create_offer`, `list_pending_payments`
- **Inputs:** `channel` (`enum: email, whatsapp, sms`, required), `customer_ids` (`array of strings`, required), `template_body` (`string`, required), `template_subject` (`string`, optional), `template_variables` (`object`, optional).
- **Outputs:** `batch_id` (`string`), `channel` (`string`), `recipient_count` (`integer`), `recipient_list_hash` (`string`), `content_hash` (`string`), `preview_sample` (`string`).
- **Referenceable Fields:** `$tX.batch_id`, `$tX.channel`, `$tX.recipient_count`, `$tX.recipient_list_hash`, `$tX.content_hash`, `$tX.preview_sample`

#### Capability 21: `send_message_batch`
- **Purpose:** Dispatches approved batch messages through SMTP/Mailpit or WhatsApp simulator adapters.
- **Owning Agent:** `communication_agent`
- **Action Class:** `send` (**APPROVAL REQUIRED**)
- **Required Permissions:** `communication:messages:send`
- **Allowed Tools:** `smtp_mailpit`, `whatsapp_simulator`
- **Side-Effect Behavior:** Dispatches external messages; records provider ledger entries.
- **Verification Rule:** `simulator_ledger`
- **Idempotency Key:** `workflow_id:task_id:recipient_id` (Attempt number excluded).
- **Retry Policy:** Retries up to 3 times on transient rate limits (429) or timeouts, retrying ONLY failed recipients.
- **Allowed Feeders:** `prepare_message_batch`
- **Inputs:** `batch_id` (`string`, required), `channel` (`enum: email, whatsapp, sms`, required), `max_dispatch_rate_per_sec` (`integer`, default: 10).
- **Outputs:** `dispatch_id` (`string`), `total_queued` (`integer`), `accepted_count` (`integer`), `failed_count` (`integer`), `status` (`enum: DISPATCHED, PARTIAL, FAILED`).
- **Referenceable Fields:** `$tX.dispatch_id`, `$tX.total_queued`, `$tX.accepted_count`, `$tX.failed_count`, `$tX.status`

#### Capability 22: `check_delivery_status`
- **Purpose:** Polls provider or simulator ledger outboxes to determine delivery confirmations and bounce rates.
- **Owning Agent:** `communication_agent`
- **Action Class:** `read` (Automatic)
- **Required Permissions:** `communication:status:read`
- **Allowed Tools:** `smtp_mailpit`, `whatsapp_simulator`
- **Verification Rule:** `simulator_ledger`
- **Allowed Feeders:** `send_message_batch`
- **Inputs:** `dispatch_id` (`string`, required).
- **Outputs:** `dispatch_id` (`string`), `delivered_count` (`integer`), `bounced_count` (`integer`), `pending_count` (`integer`), `delivery_rate_pct` (`number`), `verification_status` (`enum: VERIFIED_SUCCESS, VERIFIED_PARTIAL, VERIFIED_FAILURE, PENDING_UNVERIFIED`).
- **Referenceable Fields:** `$tX.dispatch_id`, `$tX.delivered_count`, `$tX.bounced_count`, `$tX.pending_count`, `$tX.delivery_rate_pct`, `$tX.verification_status`

#### Capability 23: `publish_social_post`
- **Purpose:** Publishes promotional content to social platforms via the Meta simulator.
- **Owning Agent:** `communication_agent`
- **Action Class:** `send` (**APPROVAL REQUIRED**)
- **Required Permissions:** `communication:social:publish`
- **Allowed Tools:** `meta_simulator`
- **Side-Effect Behavior:** Publishes public post; writes provider ledger record.
- **Verification Rule:** `simulator_ledger`
- **Idempotency Key:** `workflow_id:task_id:platform`
- **Allowed Feeders:** `generate_ad_copy`, `create_offer`
- **Inputs:** `platform` (`enum: instagram, facebook`, required), `post_text` (`string <= 2200 chars`, required), `media_url` (`string URI`, optional).
- **Outputs:** `post_id` (`string`), `platform` (`string`), `published_url` (`string`), `publication_status` (`enum: PUBLISHED, FAILED`).
- **Referenceable Fields:** `$tX.post_id`, `$tX.platform`, `$tX.published_url`, `$tX.publication_status`

---

### 3.6 Control Plane (Orchestrator-Owned Capabilities)

#### Capability 24: `request_owner_clarification`
- **Purpose:** Prompts the business owner through the system UI when a goal exhibits unresolvable ambiguity or requires human instruction.
- **Owning Layer / Agent:** `orchestrator` (Control Plane)
- **Action Class:** `read` (Automatic, **NO APPROVAL REQUIRED**)
- **Required Permissions:** `orchestrator:clarification:request`
- **Allowed Tools:** `ui_prompt` (Presents interactive modal to operator in UI session)
- **Side-Effect Behavior:** Workflow control-plane interaction; non-side-effecting business operation.
- **Verification Rule:** `ui_response_received` (Verifies operator has submitted input or dismissed prompt)
- **Allowed Feeders:** `analyze_sales`, `detect_inactive_customers`, `detect_low_stock`, `list_pending_payments`
- **Inputs:** `question` (`string`, required), `context_summary` (`string`, required), `options` (`array of strings`, optional).
- **Outputs:** `clarification_id` (`string`), `owner_response` (`string`), `status` (`enum: ANSWERED, DISMISSED, PENDING`).
- **Referenceable Fields:** `$tX.clarification_id`, `$tX.owner_response`, `$tX.status`

#### Capability 25: `compile_report`
- **Purpose:** Synthesizes multi-domain analytical outputs into an executive briefing document formatted for the business operator.
- **Owning Layer / Agent:** `orchestrator` (Control Plane)
- **Action Class:** `draft` (Automatic, no approval required)
- **Required Permissions:** `reports:compile`
- **Allowed Tools:** `report_builder` (Deterministic document compiler and template engine)
- **Side-Effect Behavior:** Staged in workflow memory.
- **Verification Rule:** `schema_validation`
- **Allowed Feeders:** `analyze_sales`, `compute_revenue_trend`, `summarize_expenses`, `list_pending_payments`, `analyze_profit`, `detect_inactive_customers`, `detect_low_stock`, `predict_stockout`, `rank_product_movement`, `measure_campaign_response`, `check_delivery_status`
- **Inputs:** `report_title` (`string`, required), `report_type` (`enum: sales_summary, financial_health, inventory_health, customer_retention, campaign_performance, executive_briefing`, required), `sections_data` (`object`, required), `format` (`enum: markdown, json, html`, default: markdown).
- **Outputs:** `report_id` (`string`), `report_title` (`string`), `generated_content` (`string`), `key_findings` (`array of strings`), `generated_at` (`string`).
- **Referenceable Fields:** `$tX.report_id`, `$tX.report_title`, `$tX.generated_content`, `$tX.key_findings`, `$tX.generated_at`
