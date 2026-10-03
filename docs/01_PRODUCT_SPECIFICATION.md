# 01 - Product Specification

## 1. Product Name & Title
- **Project Name:** BizCrew AI
- **Full Title:** BizCrew AI: A Goal-Driven Autonomous Multi-Agent Workforce for Small Business Operations

## 2. Executive Summary & Vision
BizCrew AI provides an autonomous multi-agent workforce tailored for small business owners and non-technical operators. Users express high-level operational goals (e.g., re-engaging inactive customers, handling low-stock inventory promotions, managing overdue receivables) in plain language. The system autonomously coordinates specialized agents to formulate, validate, execute, recover, and verify end-to-end workflows.

## 3. Target Audience & Personas
- **Primary Persona:** Small Business Owner / Operator (Retail, E-Commerce, Service Providers).
- **Technical Competency:** Non-technical. Relies on simple conversational or goal-oriented interfaces.
- **Key Pain Points:** Time spent manually coordinating inventory checks, customer lists, finance calculations, and outreach messages across disparate tools; fear of automated systems making irreversible costly mistakes (e.g., unauthorized discounts, wrong customer messages, duplicate charges).

## 4. Core Value Proposition & Principles
- **Goal-Driven Autonomy:** From natural language goal to structured, verifiable execution.
- **Safety First (Deterministic Control):** Strict human approval gates for any action class modifying state, sending messages, or handling money (`send`, `money`, `modify`).
- **Independent Outcome Verification:** Workflows are never marked successful based on self-reported agent responses; verification requires ground-truth system state rereads.
- **Strict Tenant Isolation:** Data from different businesses are fully isolated; `business_id` is an untrusted parameter when coming from LLM output and must strictly originate from trusted application context.

## 5. Scope Boundaries
- **In Scope (MVP):**
  - Five core agents: Customer Agent, Finance Agent, Inventory Agent, Marketing Agent, Communication Agent.
  - 25 fixed capabilities across action classes: `read`, `draft`, `send`, `money`, `modify`.
  - Integrations: PostgreSQL, CSV/Excel file uploads, sandbox SMTP / Mailpit, WhatsApp simulator, Meta (IG/FB) simulator.
- **Out of Scope (Explicitly Excluded):**
  - Arbitrary LLM-generated SQL or code execution.
  - Google Sheets integration (not part of the approved MVP integration scope).
  - Unbounded re-planning or autonomous self-approval.

## 6. Functional Specifications
[WAITING FOR APPROVED SPECIFICATION]
*(Detailed functional journeys, screen wireframes, and business scenario walkthroughs will be formally documented here once approved.)*
