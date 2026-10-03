# 07 - Tool Registry

## 1. Tool Execution Rules & Separation of Concerns
- **Execution vs. Persistence:** PostgreSQL is the persistence layer; it is not the execution adapter for non-database capabilities.
- **LLM Restriction:** The LLM **NEVER** selects or invokes tools directly.
- **Deterministic Resolution:** The Orchestrator resolves tools based on:
  1. The canonical capability contract.
  2. Tenant-scoped permissions.
  3. Action class constraints and verified approval tokens (`approved_ref`).

---

## 2. Master Tool Catalog

| Tool Identifier | Category | Allowed Capabilities | Side Effects | Description |
|---|---|---|---|---|
| `postgres_repo` | Data Persistence | `analyze_sales`, `compute_revenue_trend`, `summarize_expenses`, `list_pending_payments`, `analyze_profit`, `detect_inactive_customers`, `segment_customers`, `get_purchase_history`, `update_customer_segment`, `get_stock_level`, `detect_low_stock`, `predict_stockout`, `rank_product_movement`, `prepare_reorder_list`, `measure_campaign_response` | Reads data; updates customer segments (`modify`) | Parameterized SQL queries and tenant-scoped repository operations. |
| `cost_calculator` | Deterministic Computation | `estimate_campaign_cost` | None | Mathematical computation engine for message fees and discount exposure against budget limits. |
| `moving_average` | Deterministic Computation | `predict_stockout` | None | Time-series projection engine calculating inventory velocity and burn rates. |
| `llm_generate` | Generative Drafting | `create_offer`, `generate_ad_copy` | In-memory draft | Bounded LLM synthesis for creative copy and promotional structures. |
| `template_renderer` | Content Synthesis | `prepare_message_batch` | In-memory draft | Deterministic template interpolation engine injecting customer variables and generating approval hashes. |
| `report_builder` | Workflow Synthesis | `compile_report` | In-memory draft | Multi-domain report synthesizer formatting metrics into executive briefs. |
| `ui_prompt` | Operator Interaction | `request_owner_clarification` | UI prompt | Interactive UI modal prompt presenting workflow clarification options to business owner. |
| `supplier_api` / `supplier_simulator` | Supply Chain Connector | `place_supplier_order` | External Order | Dispatches authorized purchase orders to supplier APIs or simulated supplier endpoints. |
| `smtp_mailpit` / `whatsapp_simulator` | Communication Connector | `send_message_batch`, `check_delivery_status` | External Dispatch | Email via Mailpit sandbox and WhatsApp messaging via simulator. |
| `meta_simulator` | Social Connector | `publish_social_post` | External Post | Social publishing adapter simulating Instagram and Facebook posting. |
| `csv_parser` | File Ingestion | Data Ingestion | None | Ingestion and structural parser for user-uploaded CSV and Excel spreadsheets. |

---

## 3. Approved Real vs. Simulated Integrations

### Real Integrations
- **PostgreSQL Adapter (`postgres_repo`):** Tenant-scoped parameterized repository queries. (Arbitrary LLM SQL is strictly prohibited).
- **Sandbox SMTP (`smtp_mailpit`):** Local SMTP email transmission via Mailpit.
- **CSV / Excel Ingestion:** Parser for business data uploads (customers, products, invoices).

### Simulated Integrations
- **WhatsApp Simulator (`whatsapp_simulator`):** Simulates WhatsApp Business messaging API with identical connector signatures.
- **Meta Simulator (`meta_simulator`):** Simulates Instagram and Facebook social publishing.
- **Supplier Simulator (`supplier_simulator`):** Simulates B2B purchase order submission and acknowledgment.
- *Requirement:* All simulators must expose identical connector interfaces to real adapters and support controlled failure injection (timeouts, rate limits, network faults).

### Excluded Integrations
- **Google Sheets:** Explicitly out of scope for the current MVP.
