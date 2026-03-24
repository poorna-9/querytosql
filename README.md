# O2C Context Graph and Conversational Query System

This project converts a fragmented SAP-style order-to-cash dataset into a connected business graph and adds a natural-language query interface on top of it.

## Overview

The system models the main business flow:

- Customer
- Order
- Delivery
- Billing Document
- Payment
- Product

It supports:

- entity-level APIs
- graph trace APIs
- analytics APIs
- a planner-based LLM query layer
- a simple frontend with chat and graph visualization

## Project Structure

- `app.py`
  - FastAPI entrypoint
  - serves the frontend
  - exposes `/chat`, `/trace/...`, and analytics endpoints
- `services.py`
  - customer, order, and billing service functions
- `delivery_api.py`
  - delivery-related functions
- `payment_api.py`
  - payment-related functions
- `product_api.py`
  - product-related functions
- `graph.py`
  - graph trace and analytics functions
- `llms.py`
  - LLM planner, API selector, executor, and summarizer
- `guardrails.py`
  - domain restrictions, API allowlist, parameter validation, and step limits
- `load_data.py`
  - rebuilds SQLite from CSV files in `data/`
- `static/index.html`
  - simple frontend with chat and graph view

## Data Model

### Core Node Tables

- `customer_node`
- `product_node`
- `order_node`
- `delivery_node`
- `billing_document_node`
- `payment_node`

### Support Tables

- `sales_order_items`
- `sales_order_schedule_lines`
- `outbound_delivery_items`
- `billing_document_items`

These support tables are important because many business relationships exist at the item level rather than only at the document header level.

## Graph Modeling

### Node Types

- Customer
- Product
- Order
- Delivery
- Billing
- Payment

### Edge Types

- `Customer -> Order` (`PLACED`)
- `Order -> Delivery` (`FULFILLED_BY`)
- `Delivery -> Billing` (`BILLED_BY`)
- `Billing -> Payment` (`SETTLED_IN`)
- `Order -> Product` (`CONTAINS`)
- `Product -> Billing` (`BILLED_IN`)

### Example Flow

`Customer -> Order -> Delivery -> Billing Document -> Payment`

## Architecture

### Storage

- Database: SQLite
- Reason:
  - lightweight
  - easy to run locally
  - sufficient for this dataset size
  - works well with controlled service-level queries

### Backend Strategy

The backend does not let the LLM generate raw SQL directly.

Instead, it uses a safer approach:

1. User asks a natural-language question
2. Guardrails check whether the query is in-domain
3. The LLM acts as a planner and selects one or more allowed APIs
4. Backend executes those APIs
5. The LLM summarizes the API outputs into a grounded answer

This makes the system:

- safer
- easier to debug
- easier to restrict to the dataset
- more explainable

## LLM Prompting Strategy

The LLM is used in three stages:

1. Domain check
2. API planning
3. Result summarization

The planner is given:

- a catalog of allowed APIs
- API descriptions
- expected parameters
- instructions to use only the provided toolset

This allows the model to call:

- one API when the question is simple
- multiple APIs when the query needs a full flow or multi-step answer

## Guardrails

Guardrails are implemented in `guardrails.py`.

They include:

- keyword-based quick domain filtering
- API allowlist
- parameter sanitization
- step count limit for multi-step plans
- blocked topic categories
- safe fallback responses for invalid planner output

If a user asks something unrelated, the system responds with:

`This system is designed to answer questions related to the provided dataset only.`

## Supported Query Types

Examples:

- `Show details for customer 320000083`
- `Show latest 5 orders for customer 320000083`
- `Trace full flow for order 740598`
- `Show payment details for billing document 90504298`
- `Find orders that are delivered but not billed`
- `Which products are associated with the highest number of billing documents?`

## Frontend

The frontend is intentionally simple.

It provides:

- a chat panel for natural-language questions
- a graph panel for viewing trace results
- manual trace loading by entity type and ID
- auto-loading of a related graph trace after some chat responses

The frontend calls:

- `/chat`
- `/trace/{entity_type}/{entity_id}`
- analytics endpoints when needed

## Local Setup

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Create environment variables

You can use a `.env` file:

```env
OPENAI_API_KEY=your_api_key
OPENAI_BASE_URL=https://api.groq.com/openai/v1
MODEL_NAME=llama-3.3-70b-versatile
```

### 3. Build the database

```bash
python load_data.py
```

### 4. Run the app

```bash
uvicorn app:app --reload
```

### 5. Open locally

- UI: `http://127.0.0.1:8000`
- API docs: `http://127.0.0.1:8000/docs`

## Data Loading Notes

The loader expects CSV files inside the `data/` folder.

Required files:

- `customer_node.csv`
- `order_node.csv`
- `delivery_node.csv`
- `billing_document_node.csv`
- `payment_node.csv`
- `product_node.csv`
- `sales_order_items.csv`
- `sales_order_schedule_lines.csv`
- `outbound_delivery_items.csv`
- `billing_document_items.csv`

Optional files:

- `business_partners.csv`
- `business_partner_addresses.csv`

## Current Capabilities

- customer-level queries
- order-level queries
- delivery-level queries
- billing-level queries
- payment-level queries
- product-level queries
- graph trace APIs
- exception analytics
- natural-language planning through LLM tool selection

## Limitations

- customer name lookup depends on having a reliable customer-name source
- address enrichment depends on optional supporting tables
- graph visualization is intentionally minimal
- planner quality depends on the selected model

## Deployment Plan

The app is set up so backend and frontend can be deployed together as one FastAPI service.

Recommended simple deployment targets:

- Render
- Railway
- Fly.io

## Submission Notes

For final submission, include:

- deployed demo link
- public GitHub repository
- README
- AI session logs / transcripts

