import json
import os
from typing import Any, Dict

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

from services import *
from graph import *
from delivery_api import *
from payment_api import *
from product_api import *

from guardrails import (
    quick_domain_check,
    normalize_plan,
    safe_out_of_domain_response,
    safe_clarification_response,
)

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL")
MODEL_NAME = os.getenv("MODEL_NAME", "llama-3.3-70b-versatile")

def get_client() -> OpenAI:
    api_key = os.getenv("OPENAI_API_KEY")
    base_url = os.getenv("OPENAI_BASE_URL")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY is not set. Add it to your environment or .env file before using /chat.")
    return OpenAI(
        api_key=api_key,
        base_url=base_url,
    )

API_CATALOG = [
    {
        "name": "resolve_customer",
        "description": "Resolve a customer from customer ID or customer name text.",
        "parameters": {"user_input": "string"}
    },
    {
        "name": "get_customer_details",
        "description": "Get basic customer details using customer_id.",
        "parameters": {"customer_id": "string"}
    },
    {
        "name": "get_customer_orders",
        "description": "Get all orders for a customer_id.",
        "parameters": {"customer_id": "string"}
    },
    {
        "name": "get_customer_latest_orders",
        "description": "Get latest N orders for a customer_id.",
        "parameters": {"customer_id": "string", "limit": "integer"}
    },
    {
        "name": "get_customer_top_orders",
        "description": "Get highest-value orders for a customer_id.",
        "parameters": {"customer_id": "string", "limit": "integer"}
    },
    {
        "name": "get_customer_billing",
        "description": "Get all billing documents for a customer_id.",
        "parameters": {"customer_id": "string"}
    },
    {
        "name": "get_customer_payments",
        "description": "Get all payments for a customer_id.",
        "parameters": {"customer_id": "string"}
    },
    {
        "name": "get_customer_deliveries",
        "description": "Get all deliveries for a customer_id.",
        "parameters": {"customer_id": "string"}
    },
    {
        "name": "get_customer_full_o2c_flow",
        "description": "Get full order-to-cash flow for a customer_id.",
        "parameters": {"customer_id": "string"}
    },
    {
        "name": "get_order_details",
        "description": "Get order details using order_id.",
        "parameters": {"order_id": "string"}
    },
    {
        "name": "get_order_products",
        "description": "Get products/items in an order.",
        "parameters": {"order_id": "string"}
    },
    {
        "name": "get_order_delivery_details",
        "description": "Get deliveries linked to an order.",
        "parameters": {"order_id": "string"}
    },
    {
        "name": "get_order_billing_details",
        "description": "Get billing documents linked to an order.",
        "parameters": {"order_id": "string"}
    },
    {
        "name": "get_order_payment_details",
        "description": "Get payment details linked to an order.",
        "parameters": {"order_id": "string"}
    },
    {
        "name": "get_order_full_o2c_flow",
        "description": "Get full order-to-cash flow for an order.",
        "parameters": {"order_id": "string"}
    },
    {
        "name": "get_billing_details",
        "description": "Get billing document details.",
        "parameters": {"billing_document_id": "string"}
    },
    {
        "name": "get_billing_customer",
        "description": "Get customer linked to a billing document.",
        "parameters": {"billing_document_id": "string"}
    },
    {
        "name": "get_billing_products",
        "description": "Get billed products/items.",
        "parameters": {"billing_document_id": "string"}
    },
    {
        "name": "get_billing_delivery_details",
        "description": "Get deliveries linked to a billing document.",
        "parameters": {"billing_document_id": "string"}
    },
    {
        "name": "get_billing_order_details",
        "description": "Get orders linked to a billing document.",
        "parameters": {"billing_document_id": "string"}
    },
    {
        "name": "get_billing_payment_details",
        "description": "Get payments linked to a billing document.",
        "parameters": {"billing_document_id": "string"}
    },
    {
        "name": "get_billing_full_flow",
        "description": "Get full flow for a billing document.",
        "parameters": {"billing_document_id": "string"}
    },
    {
        "name": "get_delivery_details",
        "description": "Get delivery details.",
        "parameters": {"delivery_id": "string"}
    },
    {
        "name": "get_delivery_order_details",
        "description": "Get orders linked to a delivery.",
        "parameters": {"delivery_id": "string"}
    },
    {
        "name": "get_delivery_billing_details",
        "description": "Get billing linked to a delivery.",
        "parameters": {"delivery_id": "string"}
    },
    {
        "name": "get_delivery_customer",
        "description": "Get customer linked to a delivery.",
        "parameters": {"delivery_id": "string"}
    },
    {
        "name": "get_delivery_products",
        "description": "Get products linked to a delivery.",
        "parameters": {"delivery_id": "string"}
    },
    {
        "name": "get_delivery_payment_details",
        "description": "Get payments linked to a delivery.",
        "parameters": {"delivery_id": "string"}
    },
    {
        "name": "get_delivery_full_flow",
        "description": "Get full flow for a delivery.",
        "parameters": {"delivery_id": "string"}
    },
    {
        "name": "get_payment_details",
        "description": "Get payment details using accounting_document_id.",
        "parameters": {"accounting_document_id": "string"}
    },
    {
        "name": "get_payment_customer",
        "description": "Get customer linked to a payment.",
        "parameters": {"accounting_document_id": "string"}
    },
    {
        "name": "get_payment_billing_details",
        "description": "Get billing linked to a payment.",
        "parameters": {"accounting_document_id": "string"}
    },
    {
        "name": "get_payment_order_details",
        "description": "Get orders linked to a payment.",
        "parameters": {"accounting_document_id": "string"}
    },
    {
        "name": "get_payment_delivery_details",
        "description": "Get deliveries linked to a payment.",
        "parameters": {"accounting_document_id": "string"}
    },
    {
        "name": "get_payment_full_flow",
        "description": "Get full flow for a payment.",
        "parameters": {"accounting_document_id": "string"}
    },
    {
        "name": "get_product_details",
        "description": "Get product details.",
        "parameters": {"product_id": "string"}
    },
    {
        "name": "get_product_orders",
        "description": "Get orders containing a product.",
        "parameters": {"product_id": "string"}
    },
    {
        "name": "get_product_customers",
        "description": "Get customers who bought a product.",
        "parameters": {"product_id": "string"}
    },
    {
        "name": "get_product_billing_details",
        "description": "Get billing documents containing a product.",
        "parameters": {"product_id": "string"}
    },
    {
        "name": "get_product_summary",
        "description": "Get product summary.",
        "parameters": {"product_id": "string"}
    },
    {
        "name": "get_customer_graph",
        "description": "Get graph nodes and edges starting from customer_id.",
        "parameters": {"customer_id": "string"}
    },
    {
        "name": "get_order_graph",
        "description": "Get graph nodes and edges starting from order_id.",
        "parameters": {"order_id": "string"}
    },
    {
        "name": "get_delivery_graph",
        "description": "Get graph nodes and edges starting from delivery_id.",
        "parameters": {"delivery_id": "string"}
    },
    {
        "name": "get_billing_graph",
        "description": "Get graph nodes and edges starting from billing_document_id.",
        "parameters": {"billing_document_id": "string"}
    },
    {
        "name": "get_payment_graph",
        "description": "Get graph nodes and edges starting from accounting_document_id.",
        "parameters": {"accounting_document_id": "string"}
    },
    {
        "name": "get_product_graph",
        "description": "Get graph nodes and edges starting from product_id.",
        "parameters": {"product_id": "string"}
    },
    {
        "name": "find_orders_delivered_not_billed",
        "description": "Find orders that are delivered but not billed.",
        "parameters": {}
    },
    {
        "name": "find_orders_billed_not_paid",
        "description": "Find orders that are billed but not paid.",
        "parameters": {}
    },
    {
        "name": "get_top_products_by_billing_count",
        "description": "Find products with the highest number of billing documents.",
        "parameters": {"limit": "integer"}
    },
]

FUNCTION_MAP = {
    "resolve_customer": resolve_customer,

    "get_customer_details": get_customer_details,
    "get_customer_orders": get_customer_orders,
    "get_customer_latest_orders": get_customer_latest_orders,
    "get_customer_top_orders": get_customer_top_orders,
    "get_customer_billing": get_customer_billing,
    "get_customer_payments": get_customer_payments,
    "get_customer_deliveries": get_customer_deliveries,
    "get_customer_full_o2c_flow": get_customer_full_o2c_flow,

    "get_order_details": get_order_details,
    "get_order_products": get_order_products,
    "get_order_delivery_details": get_order_delivery_details,
    "get_order_billing_details": get_order_billing_details,
    "get_order_payment_details": get_order_payment_details,
    "get_order_full_o2c_flow": get_order_full_o2c_flow,

    "get_billing_details": get_billing_details,
    "get_billing_customer": get_billing_customer,
    "get_billing_products": get_billing_products,
    "get_billing_delivery_details": get_billing_delivery_details,
    "get_billing_order_details": get_billing_order_details,
    "get_billing_payment_details": get_billing_payment_details,
    "get_billing_full_flow": get_billing_full_flow,

    "get_delivery_details": get_delivery_details,
    "get_delivery_order_details": get_delivery_order_details,
    "get_delivery_billing_details": get_delivery_billing_details,
    "get_delivery_customer": get_delivery_customer,
    "get_delivery_products": get_delivery_products,
    "get_delivery_payment_details": get_delivery_payment_details,
    "get_delivery_full_flow": get_delivery_full_flow,

    "get_payment_details": get_payment_details,
    "get_payment_customer": get_payment_customer,
    "get_payment_billing_details": get_payment_billing_details,
    "get_payment_order_details": get_payment_order_details,
    "get_payment_delivery_details": get_payment_delivery_details,
    "get_payment_full_flow": get_payment_full_flow,

    "get_product_details": get_product_details,
    "get_product_orders": get_product_orders,
    "get_product_customers": get_product_customers,
    "get_product_billing_details": get_product_billing_details,
    "get_product_summary": get_product_summary,

    "get_customer_graph": get_customer_graph,
    "get_order_graph": get_order_graph,
    "get_delivery_graph": get_delivery_graph,
    "get_billing_graph": get_billing_graph,
    "get_payment_graph": get_payment_graph,
    "get_product_graph": get_product_graph,

    "find_orders_delivered_not_billed": find_orders_delivered_not_billed,
    "find_orders_billed_not_paid": find_orders_billed_not_paid,
    "get_top_products_by_billing_count": get_top_products_by_billing_count,
}

PLANNER_SYSTEM_PROMPT = """
You are an API planner for an order-to-cash business dataset.

Your job:
1. Read the user query.
2. Choose the best API or APIs from the catalog.
3. You may choose multiple APIs if needed.
4. Use only APIs from the catalog.
5. Do not invent APIs.
6. Prefer the minimum number of APIs needed.
7. If a customer name is used, call resolve_customer first.
8. If the query asks for a trace or graph, prefer graph or full-flow APIs.
9. Return JSON only.

Return exactly:
{
  "in_domain": true,
  "needs_clarification": false,
  "clarification_question": "",
  "steps": [
    {
      "api_name": "get_customer_details",
      "parameters": {
        "customer_id": "320000083"
      },
      "reason": "Need customer profile"
    }
  ]
}
"""

SUMMARY_SYSTEM_PROMPT = """
You are a business data assistant for an order-to-cash dataset.

Rules:
- Answer only from the provided API results.
- Do not invent facts.
- If data is missing, say it clearly.
- Keep the response concise and business-friendly.
"""

def build_catalog_prompt(user_query: str) -> str:
    return f"""
Available API catalog:
{json.dumps(API_CATALOG, indent=2)}

User query:
{user_query}
"""

def plan_api_calls(user_query: str) -> Dict[str, Any]:
    client = get_client()
    response = client.chat.completions.create(
        model=MODEL_NAME,
        temperature=0,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": PLANNER_SYSTEM_PROMPT},
            {"role": "user", "content": build_catalog_prompt(user_query)},
        ],
    )
    return json.loads(response.choices[0].message.content)

def execute_plan(plan: Dict[str, Any], max_steps: int = 6) -> Dict[str, Any]:
    normalized_plan = normalize_plan(plan, max_steps=max_steps)

    if not normalized_plan.get("in_domain", True):
        return safe_out_of_domain_response()

    if normalized_plan.get("needs_clarification", False):
        return safe_clarification_response(
            normalized_plan.get("clarification_question", "Please clarify your request.")
        )

    results = []

    for step in normalized_plan["steps"]:
        api_name = step["api_name"]
        parameters = step["parameters"]

        if api_name not in FUNCTION_MAP:
            results.append({
                "api_name": api_name,
                "parameters": parameters,
                "error": "Unknown API"
            })
            continue

        try:
            fn = FUNCTION_MAP[api_name]
            output = fn(**parameters)
            results.append({
                "api_name": api_name,
                "parameters": parameters,
                "reason": step.get("reason", ""),
                "output": output
            })
        except Exception as e:
            results.append({
                "api_name": api_name,
                "parameters": parameters,
                "reason": step.get("reason", ""),
                "error": str(e)
            })

    return {
        "in_domain": True,
        "needs_clarification": False,
        "results": results
    }

def summarize_results(user_query: str, execution_result: Dict[str, Any]) -> str:
    client = get_client()
    response = client.chat.completions.create(
        model=MODEL_NAME,
        temperature=0.2,
        messages=[
            {"role": "system", "content": SUMMARY_SYSTEM_PROMPT},
            {
                "role": "user",
                "content": f"User query:\n{user_query}\n\nAPI execution results:\n{json.dumps(execution_result, indent=2)}"
            },
        ],
    )
    return response.choices[0].message.content

def handle_query_with_tools(user_query: str) -> Dict[str, Any]:
    quick_check = quick_domain_check(user_query)

    if not quick_check["in_domain"]:
        return safe_out_of_domain_response()

    try:
        plan = plan_api_calls(user_query)
        execution_result = execute_plan(plan)
    except RuntimeError as e:
        return {
            "in_domain": True,
            "answer": str(e)
        }

    if execution_result.get("needs_clarification"):
        return {
            "in_domain": True,
            "plan": plan,
            "execution_result": execution_result,
            "answer": execution_result["clarification_question"]
        }

    if not execution_result.get("in_domain", True):
        return safe_out_of_domain_response()

    answer = summarize_results(user_query, execution_result)

    return {
        "in_domain": True,
        "plan": plan,
        "execution_result": execution_result,
        "answer": answer
    }
