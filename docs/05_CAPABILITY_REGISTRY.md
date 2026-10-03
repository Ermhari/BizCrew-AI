# 05 - Capability Registry

## 1. Capability Definition
A capability is defined as:
> *"An atomic, named, schema-typed unit of business work that an agent is registered to perform. It has declared inputs, outputs, data scopes, and an action class."*

## 2. Action Classes & Safety Policies
Every capability is strictly categorized into one of five action classes:
| Action Class | Approval Policy | Side Effects | Description |
|---|---|---|---|
| `read` | Automatic | None | Queries existing data or computes derived metrics. |
| `draft` | Automatic | Temporary | Generates staging artifacts (e.g. draft email, copy) without dispatch. |
| `send` | **Approval Required** | External | Sends communications (email, SMS, WhatsApp, social posts). |
| `money` | **Approval Required** | Financial | Involves payments, refunds, invoices, or ledger alterations. |
| `modify` | **Approval Required** | Internal State | Writes or updates primary business records (inventory, customer records). |
| `unknown` | **Deny by default** | Disallowed | Unrecognized classes are unconditionally blocked. |

## 3. Fixed Capability Taxonomy (25 Capabilities)
The capability taxonomy is strictly capped and fixed at 25 capabilities.
- DO NOT invent new capabilities.
- DO NOT rename existing capabilities.
- DO NOT merge capabilities.
- DO NOT split capabilities.

The canonical 25 capabilities and their authoritative action classes are:
1. `analyze_sales` (`read`)
2. `compute_revenue_trend` (`read`)
3. `summarize_expenses` (`read`)
4. `list_pending_payments` (`read`)
5. `estimate_campaign_cost` (`read`)
6. `analyze_profit` (`read`)
7. `detect_inactive_customers` (`read`)
8. `segment_customers` (`read`)
9. `get_purchase_history` (`read`)
10. `update_customer_segment` (`modify` - Approval Required)
11. `get_stock_level` (`read`)
12. `detect_low_stock` (`read`)
13. `predict_stockout` (`read`)
14. `rank_product_movement` (`read`)
15. `prepare_reorder_list` (`draft`)
16. `place_supplier_order` (`money` - Approval Required)
17. `create_offer` (`draft`)
18. `generate_ad_copy` (`draft`)
19. `measure_campaign_response` (`read`)
20. `prepare_message_batch` (`draft`)
21. `send_message_batch` (`send` - Approval Required)
22. `check_delivery_status` (`read`)
23. `publish_social_post` (`send` - Approval Required)
24. `request_owner_clarification` (`read` - Control Plane / Automatic)
25. `compile_report` (`draft` - Control Plane / Automatic)

Complete input/output contracts, parameter schemas, and reference fields are detailed in [docs/24_CAPABILITY_CONTRACTS.md](file:///c:/BizCrew%20AI/docs/24_CAPABILITY_CONTRACTS.md) and machine-readable JSON schemas in [schemas/capabilities/](file:///c:/BizCrew%20AI/schemas/capabilities/).
