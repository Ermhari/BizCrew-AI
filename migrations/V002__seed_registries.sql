-- ==============================================================================
-- BizCrew AI: Migration V002__seed_registries.sql
-- Description: Authoritative Static Registries Seed Data
-- Entities: 
--   - 6 Agents (1 Control Plane Orchestrator + 5 Domain Worker Agents)
--   - 13 Tool Connectors & Adapters
--   - 25 Canonical Capabilities with Full JSON Schemas and Action Classes
--   - Authoritative Agent-Capability Mappings
--   - Authoritative Capability-Tool Mappings
-- Note: Zero fake business or transactional customer data is seeded.
-- ==============================================================================

-- ------------------------------------------------------------------------------
-- 1. SEED AGENT REGISTRY
-- ------------------------------------------------------------------------------

INSERT INTO agent_registry (agent_id, name, description, layer, is_active, registry_version) VALUES
('orchestrator', 'Control Plane Orchestrator', 'Deterministic orchestration engine managing workflow synthesis, operator clarification, DAG validation, and execution gates.', 'control_plane', TRUE, '1.0.0'),
('customer_agent', 'Customer Domain Agent', 'Stateless agent executing customer data queries, segmentation, RFM analysis, and profile tagging.', 'worker_agent', TRUE, '1.0.0'),
('finance_agent', 'Finance Domain Agent', 'Stateless agent executing financial aggregations, sales analytics, expense tracking, and receivables monitoring.', 'worker_agent', TRUE, '1.0.0'),
('inventory_agent', 'Inventory Domain Agent', 'Stateless agent executing stock queries, deficit detection, stockout prediction, and supplier ordering.', 'worker_agent', TRUE, '1.0.0'),
('marketing_agent', 'Marketing Domain Agent', 'Stateless agent executing promotional campaign design, ad copy drafting, and campaign response measurement.', 'worker_agent', TRUE, '1.0.0'),
('communication_agent', 'Communication Domain Agent', 'Stateless agent executing message batch preparation, multi-channel dispatch, delivery tracking, and social publishing.', 'worker_agent', TRUE, '1.0.0');

-- ------------------------------------------------------------------------------
-- 2. SEED TOOL REGISTRY
-- ------------------------------------------------------------------------------

INSERT INTO tool_registry (tool_id, name, connector_type, is_simulated, supports_failure_injection, is_active) VALUES
('postgres_repo', 'PostgreSQL Parameterized Repository', 'database', FALSE, FALSE, TRUE),
('cost_calculator', 'Deterministic Campaign Cost Calculator', 'calculation', FALSE, FALSE, TRUE),
('moving_average', 'Time-Series Inventory Velocity Engine', 'calculation', FALSE, FALSE, TRUE),
('llm_generate', 'Bounded Creative Generation Adapter', 'synthesis', FALSE, FALSE, TRUE),
('template_renderer', 'Deterministic Message Template Renderer', 'synthesis', FALSE, FALSE, TRUE),
('report_builder', 'Executive Briefing Document Compiler', 'synthesis', FALSE, FALSE, TRUE),
('ui_prompt', 'Interactive UI Operator Clarification Modal', 'ui', FALSE, FALSE, TRUE),
('supplier_api', 'Production Supplier B2B REST Adapter', 'supply_chain', FALSE, FALSE, TRUE),
('supplier_simulator', 'Simulated Supplier Order Dispatcher', 'supply_chain', TRUE, TRUE, TRUE),
('smtp_mailpit', 'Sandbox SMTP Email Adapter (Mailpit)', 'email', FALSE, FALSE, TRUE),
('whatsapp_simulator', 'Simulated WhatsApp Business API Adapter', 'messaging', TRUE, TRUE, TRUE),
('meta_simulator', 'Simulated Meta Social Publishing Adapter', 'social', TRUE, TRUE, TRUE),
('csv_parser', 'CSV / Excel Upload Ingestion Parser', 'file', FALSE, FALSE, TRUE);

-- ------------------------------------------------------------------------------
-- 3. SEED CAPABILITY REGISTRY (25 Capabilities)
-- ------------------------------------------------------------------------------

INSERT INTO capability_registry (capability_id, action_class, description, requires_approval, data_scopes, verification_rule, input_schema, output_schema, registry_version) VALUES

-- 01: analyze_sales
('analyze_sales', 'read', 'Aggregates sales metrics, revenue, and order volume over a historical date range.', FALSE, ARRAY['finance:sales:read'], 'sql_reaggregation',
'{"type": "object", "properties": {"start_date": {"type": "string", "format": "date"}, "end_date": {"type": "string", "format": "date"}, "category_id": {"type": "string"}}, "required": ["start_date", "end_date"], "additionalProperties": false}'::jsonb,
'{"type": "object", "properties": {"total_gross_sales": {"type": "number"}, "total_net_sales": {"type": "number"}, "total_orders": {"type": "integer"}, "average_order_value": {"type": "number"}, "top_product_ids": {"type": "array", "items": {"type": "string"}}}, "required": ["total_gross_sales", "total_net_sales", "total_orders", "average_order_value", "top_product_ids"], "additionalProperties": false}'::jsonb,
'1.0.0'),

-- 02: compute_revenue_trend
('compute_revenue_trend', 'read', 'Calculates revenue trajectory and period-over-period growth rates.', FALSE, ARRAY['finance:revenue:read'], 'sql_reaggregation',
'{"type": "object", "properties": {"interval": {"type": "string", "enum": ["daily", "weekly", "monthly"]}, "periods": {"type": "integer", "minimum": 2, "maximum": 52}}, "required": ["interval", "periods"], "additionalProperties": false}'::jsonb,
'{"type": "object", "properties": {"trend_direction": {"type": "string", "enum": ["growing", "declining", "flat"]}, "growth_rate_pct": {"type": "number"}, "series_points": {"type": "array", "items": {"type": "object"}}}, "required": ["trend_direction", "growth_rate_pct", "series_points"], "additionalProperties": false}'::jsonb,
'1.0.0'),

-- 03: summarize_expenses
('summarize_expenses', 'read', 'Summarizes operating expenses and cost distributions across operational categories.', FALSE, ARRAY['finance:expenses:read'], 'sql_reaggregation',
'{"type": "object", "properties": {"start_date": {"type": "string", "format": "date"}, "end_date": {"type": "string", "format": "date"}}, "required": ["start_date", "end_date"], "additionalProperties": false}'::jsonb,
'{"type": "object", "properties": {"total_expenses": {"type": "number"}, "expense_breakdown": {"type": "object"}, "major_cost_category": {"type": "string"}}, "required": ["total_expenses", "expense_breakdown", "major_cost_category"], "additionalProperties": false}'::jsonb,
'1.0.0'),

-- 04: list_pending_payments
('list_pending_payments', 'read', 'Lists outstanding accounts receivable invoices and overdue debt aging.', FALSE, ARRAY['finance:invoices:read'], 'sql_reaggregation',
'{"type": "object", "properties": {"days_overdue_threshold": {"type": "integer", "minimum": 0, "default": 0}, "limit": {"type": "integer", "minimum": 1, "maximum": 500, "default": 100}}, "required": [], "additionalProperties": false}'::jsonb,
'{"type": "object", "properties": {"total_outstanding_amount": {"type": "number"}, "pending_payment_count": {"type": "integer"}, "pending_invoices": {"type": "array", "items": {"type": "object"}}}, "required": ["total_outstanding_amount", "pending_payment_count", "pending_invoices"], "additionalProperties": false}'::jsonb,
'1.0.0'),

-- 05: estimate_campaign_cost
('estimate_campaign_cost', 'read', 'Estimates projected messaging costs and discount liability against budget constraints.', FALSE, ARRAY['finance:budgets:read'], 'deterministic_calculation',
'{"type": "object", "properties": {"target_audience_size": {"type": "integer", "minimum": 1}, "channel": {"type": "string", "enum": ["email", "whatsapp", "sms", "meta_ad"]}, "estimated_discount_cost_per_user": {"type": "number", "minimum": 0, "default": 0}}, "required": ["target_audience_size", "channel"], "additionalProperties": false}'::jsonb,
'{"type": "object", "properties": {"messaging_fee_estimate": {"type": "number"}, "discount_liability_estimate": {"type": "number"}, "total_estimated_cost": {"type": "number"}, "is_within_budget": {"type": "boolean"}}, "required": ["messaging_fee_estimate", "discount_liability_estimate", "total_estimated_cost", "is_within_budget"], "additionalProperties": false}'::jsonb,
'1.0.0'),

-- 06: analyze_profit
('analyze_profit', 'read', 'Calculates gross revenue, costs, net profit, and profit margin percentages.', FALSE, ARRAY['finance:reports:read'], 'sql_reaggregation',
'{"type": "object", "properties": {"start_date": {"type": "string", "format": "date"}, "end_date": {"type": "string", "format": "date"}}, "required": ["start_date", "end_date"], "additionalProperties": false}'::jsonb,
'{"type": "object", "properties": {"gross_revenue": {"type": "number"}, "total_costs": {"type": "number"}, "net_profit": {"type": "number"}, "profit_margin_pct": {"type": "number"}}, "required": ["gross_revenue", "total_costs", "net_profit", "profit_margin_pct"], "additionalProperties": false}'::jsonb,
'1.0.0'),

-- 07: detect_inactive_customers
('detect_inactive_customers', 'read', 'Identifies customers with no orders placed within a specified inactivity window.', FALSE, ARRAY['customers:read'], 'sql_reaggregation',
'{"type": "object", "properties": {"inactive_days": {"type": "integer", "minimum": 1, "default": 60}, "min_prior_orders": {"type": "integer", "minimum": 0, "default": 1}, "limit": {"type": "integer", "minimum": 1, "maximum": 5000, "default": 500}}, "required": ["inactive_days"], "additionalProperties": false}'::jsonb,
'{"type": "object", "properties": {"inactive_count": {"type": "integer"}, "customer_ids": {"type": "array", "items": {"type": "string"}}, "average_days_inactive": {"type": "number"}}, "required": ["inactive_count", "customer_ids", "average_days_inactive"], "additionalProperties": false}'::jsonb,
'1.0.0'),

-- 08: segment_customers
('segment_customers', 'read', 'Segments customers into behavioral cohorts based on RFM and purchase frequency.', FALSE, ARRAY['customers:read'], 'sql_reaggregation',
'{"type": "object", "properties": {"segment_criteria": {"type": "string", "enum": ["rfm_vip", "frequent_buyers", "high_spenders", "at_risk", "churned", "bargain_hunters"]}, "custom_thresholds": {"type": "object"}}, "required": ["segment_criteria"], "additionalProperties": false}'::jsonb,
'{"type": "object", "properties": {"segment_name": {"type": "string"}, "matched_customer_count": {"type": "integer"}, "customer_ids": {"type": "array", "items": {"type": "string"}}, "segment_characteristics": {"type": "object"}}, "required": ["segment_name", "matched_customer_count", "customer_ids", "segment_characteristics"], "additionalProperties": false}'::jsonb,
'1.0.0'),

-- 09: get_purchase_history
('get_purchase_history', 'read', 'Retrieves historical product purchases and category affinity for target customers.', FALSE, ARRAY['customers:orders:read'], 'sql_reaggregation',
'{"type": "object", "properties": {"customer_ids": {"type": "array", "items": {"type": "string"}}, "max_lookback_days": {"type": "integer", "default": 365}}, "required": ["customer_ids"], "additionalProperties": false}'::jsonb,
'{"type": "object", "properties": {"total_orders_analyzed": {"type": "integer"}, "frequently_purchased_product_ids": {"type": "array", "items": {"type": "string"}}, "category_preferences": {"type": "object"}}, "required": ["total_orders_analyzed", "frequently_purchased_product_ids", "category_preferences"], "additionalProperties": false}'::jsonb,
'1.0.0'),

-- 10: update_customer_segment
('update_customer_segment', 'modify', 'Applies or modifies segment tags on customer records in primary database.', TRUE, ARRAY['customers:segments:write'], 'database_reread',
'{"type": "object", "properties": {"customer_ids": {"type": "array", "items": {"type": "string"}}, "target_segment_tag": {"type": "string"}, "action": {"type": "string", "enum": ["add", "remove", "replace"], "default": "add"}}, "required": ["customer_ids", "target_segment_tag"], "additionalProperties": false}'::jsonb,
'{"type": "object", "properties": {"updated_customer_count": {"type": "integer"}, "segment_tag_applied": {"type": "string"}, "status": {"type": "string", "enum": ["SUCCESS", "PARTIAL", "FAILED"]}}, "required": ["updated_customer_count", "segment_tag_applied", "status"], "additionalProperties": false}'::jsonb,
'1.0.0'),

-- 11: get_stock_level
('get_stock_level', 'read', 'Queries on-hand stock quantities, reorder thresholds, and unit costs.', FALSE, ARRAY['inventory:read'], 'sql_reaggregation',
'{"type": "object", "properties": {"product_ids": {"type": "array", "items": {"type": "string"}}, "category_id": {"type": "string"}}, "required": [], "additionalProperties": false}'::jsonb,
'{"type": "object", "properties": {"total_products_checked": {"type": "integer"}, "items": {"type": "array", "items": {"type": "object"}}}, "required": ["total_products_checked", "items"], "additionalProperties": false}'::jsonb,
'1.0.0'),

-- 12: detect_low_stock
('detect_low_stock', 'read', 'Filters products at or below safety reorder thresholds plus buffer.', FALSE, ARRAY['inventory:read'], 'sql_reaggregation',
'{"type": "object", "properties": {"buffer_percentage": {"type": "number", "minimum": 0, "default": 10.0}, "category_id": {"type": "string"}}, "required": [], "additionalProperties": false}'::jsonb,
'{"type": "object", "properties": {"low_stock_count": {"type": "integer"}, "critical_items": {"type": "array", "items": {"type": "object"}}}, "required": ["low_stock_count", "critical_items"], "additionalProperties": false}'::jsonb,
'1.0.0'),

-- 13: predict_stockout
('predict_stockout', 'read', 'Projects estimated stockout dates using burn rates and moving averages.', FALSE, ARRAY['inventory:read'], 'sql_reaggregation',
'{"type": "object", "properties": {"forecast_horizon_days": {"type": "integer", "minimum": 7, "maximum": 90, "default": 30}, "burn_rate_window_days": {"type": "integer", "minimum": 7, "maximum": 180, "default": 30}}, "required": ["forecast_horizon_days"], "additionalProperties": false}'::jsonb,
'{"type": "object", "properties": {"at_risk_product_count": {"type": "integer"}, "predictions": {"type": "array", "items": {"type": "object"}}}, "required": ["at_risk_product_count", "predictions"], "additionalProperties": false}'::jsonb,
'1.0.0'),

-- 14: rank_product_movement
('rank_product_movement', 'read', 'Ranks inventory velocity into fast-moving and slow-moving product groups.', FALSE, ARRAY['inventory:read', 'finance:sales:read'], 'sql_reaggregation',
'{"type": "object", "properties": {"ranking_metric": {"type": "string", "enum": ["units_sold", "revenue_generated", "turnover_ratio"]}, "lookback_days": {"type": "integer", "minimum": 7, "default": 30}, "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 20}}, "required": ["ranking_metric"], "additionalProperties": false}'::jsonb,
'{"type": "object", "properties": {"fast_movers": {"type": "array", "items": {"type": "object"}}, "slow_movers": {"type": "array", "items": {"type": "object"}}}, "required": ["fast_movers", "slow_movers"], "additionalProperties": false}'::jsonb,
'1.0.0'),

-- 15: prepare_reorder_list
('prepare_reorder_list', 'draft', 'Drafts supplier purchase orders grouping deficit items without financial commitment.', FALSE, ARRAY['inventory:read', 'suppliers:read'], 'schema_validation',
'{"type": "object", "properties": {"items": {"type": "array", "items": {"type": "object"}}, "target_days_of_stock": {"type": "integer", "minimum": 7, "default": 30}}, "required": ["items"], "additionalProperties": false}'::jsonb,
'{"type": "object", "properties": {"reorder_draft_id": {"type": "string"}, "total_estimated_cost": {"type": "number"}, "supplier_orders": {"type": "array", "items": {"type": "object"}}}, "required": ["reorder_draft_id", "total_estimated_cost", "supplier_orders"], "additionalProperties": false}'::jsonb,
'1.0.0'),

-- 16: place_supplier_order
('place_supplier_order', 'money', 'Transmits authorized purchase orders to external suppliers and commits payables.', TRUE, ARRAY['inventory:orders:write', 'finance:payments:authorize'], 'supplier_ledger',
'{"type": "object", "properties": {"reorder_draft_id": {"type": "string"}, "supplier_orders": {"type": "array", "items": {"type": "object"}}, "max_authorized_amount": {"type": "number", "minimum": 0}}, "required": ["reorder_draft_id", "supplier_orders", "max_authorized_amount"], "additionalProperties": false}'::jsonb,
'{"type": "object", "properties": {"purchase_order_ids": {"type": "array", "items": {"type": "string"}}, "total_committed_amount": {"type": "number"}, "order_status": {"type": "string", "enum": ["SUBMITTED", "PENDING_CONFIRMATION", "REJECTED"]}}, "required": ["purchase_order_ids", "total_committed_amount", "order_status"], "additionalProperties": false}'::jsonb,
'1.0.0'),

-- 17: create_offer
('create_offer', 'draft', 'Generates promotional discount offer structure conforming to business limits.', FALSE, ARRAY['marketing:promotions:write'], 'business_rule_validation',
'{"type": "object", "properties": {"offer_type": {"type": "string", "enum": ["percentage_discount", "fixed_amount", "bogo", "free_shipping"]}, "discount_value": {"type": "number", "minimum": 0}, "minimum_order_value": {"type": "number", "minimum": 0, "default": 0}, "validity_days": {"type": "integer", "minimum": 1, "default": 14}, "campaign_theme": {"type": "string"}}, "required": ["offer_type", "discount_value"], "additionalProperties": false}'::jsonb,
'{"type": "object", "properties": {"offer_id": {"type": "string"}, "promo_code": {"type": "string"}, "terms_summary": {"type": "string"}, "discount_value": {"type": "number"}, "expires_at": {"type": "string"}}, "required": ["offer_id", "promo_code", "terms_summary", "discount_value", "expires_at"], "additionalProperties": false}'::jsonb,
'1.0.0'),

-- 18: generate_ad_copy
('generate_ad_copy', 'draft', 'Drafts advertising copy, promotional headlines, and calls-to-action.', FALSE, ARRAY['marketing:content:draft'], 'schema_validation',
'{"type": "object", "properties": {"channel": {"type": "string", "enum": ["email", "whatsapp", "instagram", "facebook", "sms"]}, "tone": {"type": "string", "enum": ["friendly", "professional", "urgent", "playful"], "default": "friendly"}, "promo_details": {"type": "string"}, "product_focus": {"type": "string"}}, "required": ["channel", "promo_details"], "additionalProperties": false}'::jsonb,
'{"type": "object", "properties": {"headline": {"type": "string"}, "body_text": {"type": "string"}, "call_to_action": {"type": "string"}, "estimated_character_count": {"type": "integer"}}, "required": ["headline", "body_text", "call_to_action", "estimated_character_count"], "additionalProperties": false}'::jsonb,
'1.0.0'),

-- 19: measure_campaign_response
('measure_campaign_response', 'read', 'Measures conversion rates, redemptions, and revenue attributed to marketing campaigns.', FALSE, ARRAY['marketing:campaigns:read'], 'sql_reaggregation',
'{"type": "object", "properties": {"campaign_id": {"type": "string"}, "measurement_window_days": {"type": "integer", "minimum": 1, "default": 7}}, "required": ["campaign_id"], "additionalProperties": false}'::jsonb,
'{"type": "object", "properties": {"total_delivered": {"type": "integer"}, "redemption_count": {"type": "integer"}, "conversion_rate_pct": {"type": "number"}, "attributed_revenue": {"type": "number"}, "return_on_campaign_spend": {"type": "number"}}, "required": ["total_delivered", "redemption_count", "conversion_rate_pct", "attributed_revenue", "return_on_campaign_spend"], "additionalProperties": false}'::jsonb,
'1.0.0'),

-- 20: prepare_message_batch
('prepare_message_batch', 'draft', 'Renders personalized message templates and generates approval hash digests.', FALSE, ARRAY['communication:messages:draft'], 'schema_validation',
'{"type": "object", "properties": {"channel": {"type": "string", "enum": ["email", "whatsapp", "sms"]}, "customer_ids": {"type": "array", "items": {"type": "string"}}, "template_subject": {"type": "string"}, "template_body": {"type": "string"}, "template_variables": {"type": "object"}}, "required": ["channel", "customer_ids", "template_body"], "additionalProperties": false}'::jsonb,
'{"type": "object", "properties": {"batch_id": {"type": "string"}, "channel": {"type": "string"}, "recipient_count": {"type": "integer"}, "recipient_list_hash": {"type": "string"}, "content_hash": {"type": "string"}, "preview_sample": {"type": "string"}}, "required": ["batch_id", "channel", "recipient_count", "recipient_list_hash", "content_hash", "preview_sample"], "additionalProperties": false}'::jsonb,
'1.0.0'),

-- 21: send_message_batch
('send_message_batch', 'send', 'Dispatches approved message batches through email or WhatsApp connectors.', TRUE, ARRAY['communication:messages:send'], 'simulator_ledger',
'{"type": "object", "properties": {"batch_id": {"type": "string"}, "channel": {"type": "string", "enum": ["email", "whatsapp", "sms"]}, "max_dispatch_rate_per_sec": {"type": "integer", "default": 10}}, "required": ["batch_id", "channel"], "additionalProperties": false}'::jsonb,
'{"type": "object", "properties": {"dispatch_id": {"type": "string"}, "total_queued": {"type": "integer"}, "accepted_count": {"type": "integer"}, "failed_count": {"type": "integer"}, "status": {"type": "string", "enum": ["DISPATCHED", "PARTIAL", "FAILED"]}}, "required": ["dispatch_id", "total_queued", "accepted_count", "failed_count", "status"], "additionalProperties": false}'::jsonb,
'1.0.0'),

-- 22: check_delivery_status
('check_delivery_status', 'read', 'Checks delivery confirmation outbox and bounce logs from provider ledger.', FALSE, ARRAY['communication:status:read'], 'simulator_ledger',
'{"type": "object", "properties": {"dispatch_id": {"type": "string"}}, "required": ["dispatch_id"], "additionalProperties": false}'::jsonb,
'{"type": "object", "properties": {"dispatch_id": {"type": "string"}, "delivered_count": {"type": "integer"}, "bounced_count": {"type": "integer"}, "pending_count": {"type": "integer"}, "delivery_rate_pct": {"type": "number"}, "verification_status": {"type": "string", "enum": ["VERIFIED_SUCCESS", "VERIFIED_PARTIAL", "VERIFIED_FAILURE", "PENDING_UNVERIFIED"]}}, "required": ["dispatch_id", "delivered_count", "bounced_count", "pending_count", "delivery_rate_pct", "verification_status"], "additionalProperties": false}'::jsonb,
'1.0.0'),

-- 23: publish_social_post
('publish_social_post', 'send', 'Publishes promotional post to social media channels via Meta adapter.', TRUE, ARRAY['communication:social:publish'], 'simulator_ledger',
'{"type": "object", "properties": {"platform": {"type": "string", "enum": ["instagram", "facebook"]}, "post_text": {"type": "string", "maxLength": 2200}, "media_url": {"type": "string", "format": "uri"}}, "required": ["platform", "post_text"], "additionalProperties": false}'::jsonb,
'{"type": "object", "properties": {"post_id": {"type": "string"}, "platform": {"type": "string"}, "published_url": {"type": "string"}, "publication_status": {"type": "string", "enum": ["PUBLISHED", "FAILED"]}}, "required": ["post_id", "platform", "published_url", "publication_status"], "additionalProperties": false}'::jsonb,
'1.0.0'),

-- 24: request_owner_clarification (Control Plane)
('request_owner_clarification', 'read', 'Presents interactive clarification prompt to business owner in UI session.', FALSE, ARRAY['orchestrator:clarification:request'], 'ui_response_received',
'{"type": "object", "properties": {"question": {"type": "string"}, "context_summary": {"type": "string"}, "options": {"type": "array", "items": {"type": "string"}}}, "required": ["question", "context_summary"], "additionalProperties": false}'::jsonb,
'{"type": "object", "properties": {"clarification_id": {"type": "string"}, "owner_response": {"type": "string"}, "status": {"type": "string", "enum": ["ANSWERED", "DISMISSED", "PENDING"]}}, "required": ["clarification_id", "owner_response", "status"], "additionalProperties": false}'::jsonb,
'1.0.0'),

-- 25: compile_report (Control Plane)
('compile_report', 'draft', 'Compiles multi-domain findings into structured executive briefing document.', FALSE, ARRAY['reports:compile'], 'schema_validation',
'{"type": "object", "properties": {"report_title": {"type": "string"}, "report_type": {"type": "string", "enum": ["sales_summary", "financial_health", "inventory_health", "customer_retention", "campaign_performance", "executive_briefing"]}, "sections_data": {"type": "object"}, "format": {"type": "string", "enum": ["markdown", "json", "html"], "default": "markdown"}}, "required": ["report_title", "report_type", "sections_data"], "additionalProperties": false}'::jsonb,
'{"type": "object", "properties": {"report_id": {"type": "string"}, "report_title": {"type": "string"}, "generated_content": {"type": "string"}, "key_findings": {"type": "array", "items": {"type": "string"}}, "generated_at": {"type": "string"}}, "required": ["report_id", "report_title", "generated_content", "key_findings", "generated_at"], "additionalProperties": false}'::jsonb,
'1.0.0');

-- ------------------------------------------------------------------------------
-- 4. SEED AGENT-CAPABILITY MAPPINGS
-- ------------------------------------------------------------------------------

INSERT INTO agent_capabilities (agent_id, capability_id, registry_version) VALUES
-- Control Plane Orchestrator
('orchestrator', 'request_owner_clarification', '1.0.0'),
('orchestrator', 'compile_report', '1.0.0'),

-- Customer Agent
('customer_agent', 'detect_inactive_customers', '1.0.0'),
('customer_agent', 'segment_customers', '1.0.0'),
('customer_agent', 'get_purchase_history', '1.0.0'),
('customer_agent', 'update_customer_segment', '1.0.0'),

-- Finance Agent
('finance_agent', 'analyze_sales', '1.0.0'),
('finance_agent', 'compute_revenue_trend', '1.0.0'),
('finance_agent', 'summarize_expenses', '1.0.0'),
('finance_agent', 'list_pending_payments', '1.0.0'),
('finance_agent', 'estimate_campaign_cost', '1.0.0'),
('finance_agent', 'analyze_profit', '1.0.0'),

-- Inventory Agent
('inventory_agent', 'get_stock_level', '1.0.0'),
('inventory_agent', 'detect_low_stock', '1.0.0'),
('inventory_agent', 'predict_stockout', '1.0.0'),
('inventory_agent', 'rank_product_movement', '1.0.0'),
('inventory_agent', 'prepare_reorder_list', '1.0.0'),
('inventory_agent', 'place_supplier_order', '1.0.0'),

-- Marketing Agent
('marketing_agent', 'create_offer', '1.0.0'),
('marketing_agent', 'generate_ad_copy', '1.0.0'),
('marketing_agent', 'measure_campaign_response', '1.0.0'),

-- Communication Agent
('communication_agent', 'prepare_message_batch', '1.0.0'),
('communication_agent', 'send_message_batch', '1.0.0'),
('communication_agent', 'check_delivery_status', '1.0.0'),
('communication_agent', 'publish_social_post', '1.0.0');

-- ------------------------------------------------------------------------------
-- 5. SEED CAPABILITY-TOOL MAPPINGS
-- ------------------------------------------------------------------------------

INSERT INTO capability_tools (capability_id, tool_id, is_default, registry_version) VALUES
('analyze_sales', 'postgres_repo', TRUE, '1.0.0'),
('compute_revenue_trend', 'postgres_repo', TRUE, '1.0.0'),
('summarize_expenses', 'postgres_repo', TRUE, '1.0.0'),
('list_pending_payments', 'postgres_repo', TRUE, '1.0.0'),
('estimate_campaign_cost', 'cost_calculator', TRUE, '1.0.0'),
('analyze_profit', 'postgres_repo', TRUE, '1.0.0'),
('detect_inactive_customers', 'postgres_repo', TRUE, '1.0.0'),
('segment_customers', 'postgres_repo', TRUE, '1.0.0'),
('get_purchase_history', 'postgres_repo', TRUE, '1.0.0'),
('update_customer_segment', 'postgres_repo', TRUE, '1.0.0'),
('get_stock_level', 'postgres_repo', TRUE, '1.0.0'),
('detect_low_stock', 'postgres_repo', TRUE, '1.0.0'),
('predict_stockout', 'postgres_repo', TRUE, '1.0.0'),
('predict_stockout', 'moving_average', FALSE, '1.0.0'),
('rank_product_movement', 'postgres_repo', TRUE, '1.0.0'),
('prepare_reorder_list', 'postgres_repo', TRUE, '1.0.0'),
('place_supplier_order', 'supplier_api', TRUE, '1.0.0'),
('place_supplier_order', 'supplier_simulator', FALSE, '1.0.0'),
('create_offer', 'llm_generate', TRUE, '1.0.0'),
('generate_ad_copy', 'llm_generate', TRUE, '1.0.0'),
('measure_campaign_response', 'postgres_repo', TRUE, '1.0.0'),
('prepare_message_batch', 'template_renderer', TRUE, '1.0.0'),
('send_message_batch', 'smtp_mailpit', TRUE, '1.0.0'),
('send_message_batch', 'whatsapp_simulator', FALSE, '1.0.0'),
('check_delivery_status', 'smtp_mailpit', TRUE, '1.0.0'),
('check_delivery_status', 'whatsapp_simulator', FALSE, '1.0.0'),
('publish_social_post', 'meta_simulator', TRUE, '1.0.0'),
('request_owner_clarification', 'ui_prompt', TRUE, '1.0.0'),
('compile_report', 'report_builder', TRUE, '1.0.0');
