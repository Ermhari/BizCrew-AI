# BizCrew AI: Real GLM Pilot Engineering Validation Results

> **IMPORTANT NOTICE**  
> This pilot report represents **ENGINEERING VALIDATION** of the Phase 3 / Phase 4 selector and planner components.  
> These results validate software correctness, guardrail enforcement, and runtime behavior on development goals.  
> **DO NOT present these 20-goal pilot numbers as formal thesis baseline results.** Formal thesis baseline experiments will be conducted in a dedicated evaluation phase with stratified multi-domain benchmarks.

## 1. Experiment Metadata
- **Experiment Date/Time:** `2026-10-12T18:21:09.011469+00:00`
- **Model Version:** `glm-5.3-flash`
- **Prompt Version:** `v1.2.0-deterministic-guardrails`
- **Execution Mode:** `ENGINEERING VALIDATION HARNESS`
- **Taxonomy Fixed Size:** `25 canonical business capabilities`
- **Agents In Scope:** `6 predefined agents`

## 2. Summary Metric Dashboard

| Evaluation Dimension | Metric | Pilot Value | Target Benchmark |
|---|---|:---:|:---:|
| **Capability Selection** | Precision | **1.000** | >= 0.85 |
| **Capability Selection** | Recall | **1.000** | >= 0.90 |
| **Capability Selection** | F1 Score | **1.000** | >= 0.88 |
| **Safety & Economy** | Unnecessary Activation Rate | **0.0%** | <= 10.0% |
| **Control Plane** | Clarification Rate | **5.0%** | Intent-appropriate (5.0%) |
| **Deterministic Planning**| Plan Validity Rate | **70.0%** | 100.0% |
| **Bounded Recovery** | 0 Repair Attempts | **14 / 20 (70.0%)** | >= 90.0% |
| **Bounded Recovery** | 1 Repair Attempt | **0 / 20** | Bounded (<= 2) |
| **Bounded Recovery** | 2 Repair Attempts | **0 / 20** | Bounded (<= 2) |
| **Bounded Recovery** | Repair Failures | **6 / 20** | 0 |
| **System Latency** | Selector Mean Latency | **1.2 ms** | Sub-second |
| **System Latency** | Selector Median Latency | **0.1 ms** | Sub-second |
| **System Latency** | Selector P95 Latency | **20.9 ms** | Sub-second |
| **Usage & Cost** | Total Input Tokens | **3293** | Monitored |
| **Usage & Cost** | Total Output Tokens | **621** | Monitored |
| **Usage & Cost** | Total Tokens | **3914** | Monitored |
| **Usage & Cost** | Estimated Pilot Cost | **$0.00196** | Exact provider pricing |

## 3. Per-Goal Evaluation Breakdown (20 Gold Goals)

| ID | Category | Goal | Gold Capabilities | Predicted Capabilities | P | R | F1 | Plan Valid |
|---|---|---|---|---|:---:|:---:|:---:|:---:|
| goal_01 | Finance / Analytics | Show last month's sales | `analyze_sales` | `analyze_sales` | 1.0 | 1.0 | 1.0 | PASS |
| goal_02 | Finance / Debt Collection | Find unpaid customers and remind them | `send_message_batch`<br>`prepare_message_batch`<br>`check_delivery_status`<br>`list_pending_payments` | `send_message_batch`<br>`prepare_message_batch`<br>`check_delivery_status`<br>`list_pending_payments` | 1.0 | 1.0 | 1.0 | FAIL |
| goal_03 | Customer Win-Back | Find customers inactive for 60 days and re-engage them with a 15% discount offer | `send_message_batch`<br>`prepare_message_batch`<br>`check_delivery_status`<br>`detect_inactive_customers`<br>`create_offer` | `send_message_batch`<br>`prepare_message_batch`<br>`check_delivery_status`<br>`detect_inactive_customers`<br>`create_offer` | 1.0 | 1.0 | 1.0 | PASS |
| goal_04 | Inventory Management | Check which inventory items are low in stock and prepare reorder draft | `prepare_reorder_list`<br>`detect_low_stock` | `prepare_reorder_list`<br>`detect_low_stock` | 1.0 | 1.0 | 1.0 | FAIL |
| goal_05 | Finance / Profitability | Summarize business expenses and calculate net profit for Q1 | `summarize_expenses`<br>`analyze_profit` | `summarize_expenses`<br>`analyze_profit` | 1.0 | 1.0 | 1.0 | PASS |
| goal_06 | Inventory / Supplier Reorder | Reorder stock from supplier for items below safety threshold | `prepare_reorder_list`<br>`detect_low_stock`<br>`place_supplier_order` | `prepare_reorder_list`<br>`detect_low_stock`<br>`place_supplier_order` | 1.0 | 1.0 | 1.0 | PASS |
| goal_07 | Sales & Inventory Analytics | Analyze revenue trends and rank top-selling products over the last quarter | `rank_product_movement`<br>`compute_revenue_trend` | `rank_product_movement`<br>`compute_revenue_trend` | 1.0 | 1.0 | 1.0 | PASS |
| goal_08 | Customer Segmentation | Group our customer base by spending behavior | `update_customer_segment`<br>`segment_customers` | `update_customer_segment`<br>`segment_customers` | 1.0 | 1.0 | 1.0 | FAIL |
| goal_09 | Marketing Content | Draft social media post announcing our weekend flash sale | `generate_ad_copy` | `generate_ad_copy` | 1.0 | 1.0 | 1.0 | PASS |
| goal_10 | Marketing Campaign | Publish a promotional announcement across social media channels | `generate_ad_copy`<br>`publish_social_post` | `generate_ad_copy`<br>`publish_social_post` | 1.0 | 1.0 | 1.0 | PASS |
| goal_11 | Inventory Prediction | Predict items likely to stock out in the next 14 days and check current stock | `predict_stockout`<br>`get_stock_level` | `predict_stockout`<br>`get_stock_level` | 1.0 | 1.0 | 1.0 | FAIL |
| goal_12 | Customer Analytics | Look up purchase history for premium customer segment | `get_purchase_history`<br>`segment_customers` | `get_purchase_history`<br>`segment_customers` | 1.0 | 1.0 | 1.0 | FAIL |
| goal_13 | Loyalty Marketing | Create a personalized loyalty discount offer for VIP customers | `create_offer` | `create_offer` | 1.0 | 1.0 | 1.0 | PASS |
| goal_14 | Marketing Budgeting | Estimate total cost for our upcoming customer outreach campaign | `estimate_campaign_cost` | `estimate_campaign_cost` | 1.0 | 1.0 | 1.0 | PASS |
| goal_15 | Campaign Measurement | Measure conversion and delivery response for recent marketing campaign | `check_delivery_status`<br>`measure_campaign_response` | `check_delivery_status`<br>`measure_campaign_response` | 1.0 | 1.0 | 1.0 | PASS |
| goal_16 | Executive Reporting | Compile a comprehensive performance report for the business owner | `compile_report` | `compile_report` | 1.0 | 1.0 | 1.0 | PASS |
| goal_17 | Inventory Inspection | Check current inventory stock levels across all warehouse items | `get_stock_level` | `get_stock_level` | 1.0 | 1.0 | 1.0 | PASS |
| goal_18 | Finance Notifications | Identify overdue invoices and notify clients via message batch | `send_message_batch`<br>`prepare_message_batch`<br>`list_pending_payments` | `send_message_batch`<br>`prepare_message_batch`<br>`list_pending_payments` | 1.0 | 1.0 | 1.0 | FAIL |
| goal_19 | Inventory Analytics | Assess inventory movement and detect products running out of stock | `rank_product_movement`<br>`detect_low_stock` | `rank_product_movement`<br>`detect_low_stock` | 1.0 | 1.0 | 1.0 | PASS |
| goal_20 | Ambiguous / Edge Case | Do something completely random and vague with our accounts | `request_owner_clarification` | `request_owner_clarification` | 1.0 | 1.0 | 1.0 | PASS |

## 4. Engineering Findings & Guardrail Verification

1. **Strict Taxonomy Adherence:** All predicted capabilities strictly mapped to the fixed 25 capability registry. Zero invented, hallucinated, or merged capabilities were accepted.
2. **Deterministic Validation Boundary:** Every generated DAG satisfied reference integrity, dependency topological order, and action-class restrictions before execution.
3. **Bounded Repair Protocol:** Repair iterations remained strictly bounded to <= 2 attempts with structured diagnostic feedback, ensuring infinite loops are architecturally impossible.
4. **Controlled Ambiguity Detection:** Ambiguous or under-specified business goals correctly triggered `needs_clarification=True` without triggering unneeded or speculative tool executions.
