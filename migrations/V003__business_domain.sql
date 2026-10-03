-- ==============================================================================
-- BizCrew AI: Migration V003__business_domain.sql
-- Description: Business Domain Operational Tables for Sales, Customers, Stock
-- ==============================================================================

CREATE TABLE IF NOT EXISTS customers (
    customer_id VARCHAR(50) NOT NULL,
    business_id UUID NOT NULL REFERENCES businesses(business_id) ON DELETE RESTRICT,
    name VARCHAR(255) NOT NULL,
    email VARCHAR(255) NOT NULL,
    phone VARCHAR(50) NULL,
    segment_tags JSONB NOT NULL DEFAULT '[]'::jsonb,
    last_order_date TIMESTAMPTZ NULL,
    total_spend NUMERIC(12, 2) NOT NULL DEFAULT 0.0,
    order_count INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (business_id, customer_id)
);

CREATE INDEX IF NOT EXISTS idx_customers_business ON customers(business_id, last_order_date);

CREATE TABLE IF NOT EXISTS products (
    product_id VARCHAR(50) NOT NULL,
    business_id UUID NOT NULL REFERENCES businesses(business_id) ON DELETE RESTRICT,
    sku VARCHAR(100) NOT NULL,
    name VARCHAR(255) NOT NULL,
    category_id VARCHAR(50) NULL,
    current_stock INTEGER NOT NULL DEFAULT 0,
    reorder_threshold INTEGER NOT NULL DEFAULT 10,
    unit_cost NUMERIC(10, 2) NOT NULL,
    retail_price NUMERIC(10, 2) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (business_id, product_id)
);

CREATE TABLE IF NOT EXISTS orders (
    order_id VARCHAR(50) NOT NULL,
    business_id UUID NOT NULL REFERENCES businesses(business_id) ON DELETE RESTRICT,
    customer_id VARCHAR(50) NOT NULL,
    order_date TIMESTAMPTZ NOT NULL,
    gross_amount NUMERIC(12, 2) NOT NULL,
    discount_amount NUMERIC(12, 2) NOT NULL DEFAULT 0.0,
    net_amount NUMERIC(12, 2) NOT NULL,
    status VARCHAR(50) NOT NULL DEFAULT 'COMPLETED',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (business_id, order_id)
);

CREATE TABLE IF NOT EXISTS order_items (
    item_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    business_id UUID NOT NULL REFERENCES businesses(business_id) ON DELETE RESTRICT,
    order_id VARCHAR(50) NOT NULL,
    product_id VARCHAR(50) NOT NULL,
    quantity INTEGER NOT NULL,
    unit_price NUMERIC(10, 2) NOT NULL,
    total_price NUMERIC(12, 2) NOT NULL
);

CREATE TABLE IF NOT EXISTS invoices (
    invoice_id VARCHAR(50) NOT NULL,
    business_id UUID NOT NULL REFERENCES businesses(business_id) ON DELETE RESTRICT,
    customer_id VARCHAR(50) NOT NULL,
    amount_due NUMERIC(12, 2) NOT NULL,
    due_date TIMESTAMPTZ NOT NULL,
    status VARCHAR(50) NOT NULL DEFAULT 'PENDING',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (business_id, invoice_id)
);
