import re
from typing import Any, Dict, List

ALLOWED_APIS = {
    "resolve_customer",

    "get_customer_details",
    "get_customer_orders",
    "get_customer_latest_orders",
    "get_customer_top_orders",
    "get_customer_billing",
    "get_customer_payments",
    "get_customer_deliveries",
    "get_customer_full_o2c_flow",

    "get_order_details",
    "get_order_products",
    "get_order_delivery_details",
    "get_order_billing_details",
    "get_order_payment_details",
    "get_order_full_o2c_flow",

    "get_billing_details",
    "get_billing_customer",
    "get_billing_products",
    "get_billing_delivery_details",
    "get_billing_order_details",
    "get_billing_payment_details",
    "get_billing_full_flow",

    "get_delivery_details",
    "get_delivery_order_details",
    "get_delivery_billing_details",
    "get_delivery_customer",
    "get_delivery_products",
    "get_delivery_payment_details",
    "get_delivery_full_flow",

    "get_payment_details",
    "get_payment_customer",
    "get_payment_billing_details",
    "get_payment_order_details",
    "get_payment_delivery_details",
    "get_payment_full_flow",

    "get_product_details",
    "get_product_orders",
    "get_product_customers",
    "get_product_billing_details",
    "get_product_summary",

    "get_customer_graph",
    "get_order_graph",
    "get_delivery_graph",
    "get_billing_graph",
    "get_payment_graph",
    "get_product_graph",

    "find_orders_delivered_not_billed",
    "find_orders_billed_not_paid",
    "get_top_products_by_billing_count",
}

API_PARAM_SCHEMA = {
    "resolve_customer": {"user_input": "string"},

    "get_customer_details": {"customer_id": "id"},
    "get_customer_orders": {"customer_id": "id"},
    "get_customer_latest_orders": {"customer_id": "id", "limit": "int"},
    "get_customer_top_orders": {"customer_id": "id", "limit": "int"},
    "get_customer_billing": {"customer_id": "id"},
    "get_customer_payments": {"customer_id": "id"},
    "get_customer_deliveries": {"customer_id": "id"},
    "get_customer_full_o2c_flow": {"customer_id": "id"},

    "get_order_details": {"order_id": "id"},
    "get_order_products": {"order_id": "id"},
    "get_order_delivery_details": {"order_id": "id"},
    "get_order_billing_details": {"order_id": "id"},
    "get_order_payment_details": {"order_id": "id"},
    "get_order_full_o2c_flow": {"order_id": "id"},

    "get_billing_details": {"billing_document_id": "id"},
    "get_billing_customer": {"billing_document_id": "id"},
    "get_billing_products": {"billing_document_id": "id"},
    "get_billing_delivery_details": {"billing_document_id": "id"},
    "get_billing_order_details": {"billing_document_id": "id"},
    "get_billing_payment_details": {"billing_document_id": "id"},
    "get_billing_full_flow": {"billing_document_id": "id"},

    "get_delivery_details": {"delivery_id": "id"},
    "get_delivery_order_details": {"delivery_id": "id"},
    "get_delivery_billing_details": {"delivery_id": "id"},
    "get_delivery_customer": {"delivery_id": "id"},
    "get_delivery_products": {"delivery_id": "id"},
    "get_delivery_payment_details": {"delivery_id": "id"},
    "get_delivery_full_flow": {"delivery_id": "id"},

    "get_payment_details": {"accounting_document_id": "id"},
    "get_payment_customer": {"accounting_document_id": "id"},
    "get_payment_billing_details": {"accounting_document_id": "id"},
    "get_payment_order_details": {"accounting_document_id": "id"},
    "get_payment_delivery_details": {"accounting_document_id": "id"},
    "get_payment_full_flow": {"accounting_document_id": "id"},

    "get_product_details": {"product_id": "id"},
    "get_product_orders": {"product_id": "id"},
    "get_product_customers": {"product_id": "id"},
    "get_product_billing_details": {"product_id": "id"},
    "get_product_summary": {"product_id": "id"},

    "get_customer_graph": {"customer_id": "id"},
    "get_order_graph": {"order_id": "id"},
    "get_delivery_graph": {"delivery_id": "id"},
    "get_billing_graph": {"billing_document_id": "id"},
    "get_payment_graph": {"accounting_document_id": "id"},
    "get_product_graph": {"product_id": "id"},

    "find_orders_delivered_not_billed": {},
    "find_orders_billed_not_paid": {},
    "get_top_products_by_billing_count": {"limit": "int"},
}

BLOCKED_TOPICS = [
    "weather", "movie", "poem", "story", "joke", "politics", "president",
    "cricket", "football", "recipe", "medical", "disease", "investment advice",
    "stock prediction", "translate", "essay", "song"
]


def quick_domain_check(user_query: str) -> Dict[str, Any]:
    q = user_query.lower().strip()

    for blocked in BLOCKED_TOPICS:
        if blocked in q:
            return {
                "in_domain": False,
                "reason": f"Blocked topic detected: {blocked}"
            }

    business_keywords = [
        "customer", "order", "delivery", "billing", "invoice", "payment",
        "accounting", "product", "sales order", "trace", "flow", "billed",
        "paid", "delivered", "graph"
    ]

    if any(k in q for k in business_keywords):
        return {"in_domain": True, "reason": "Matched business-domain keywords"}

    id_like = re.search(r"\b[A-Za-z]?\d{5,}\b", user_query)
    if id_like:
        return {"in_domain": True, "reason": "Found business-like identifier"}

    return {
        "in_domain": False,
        "reason": "Query does not appear related to the dataset domain"
    }


def sanitize_int(value: Any, default: int = 5, min_value: int = 1, max_value: int = 100) -> int:
    try:
        value = int(value)
    except Exception:
        return default
    return max(min_value, min(max_value, value))


def sanitize_id(value: Any) -> str:
    if value is None:
        return ""
    value = str(value).strip()
    value = re.sub(r"[^A-Za-z0-9_-]", "", value)
    return value


def sanitize_string(value: Any, max_len: int = 200) -> str:
    if value is None:
        return ""
    value = str(value).strip()
    return value[:max_len]


def validate_api_name(api_name: str) -> bool:
    return api_name in ALLOWED_APIS


def validate_and_sanitize_parameters(api_name: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
    schema = API_PARAM_SCHEMA.get(api_name, {})
    cleaned = {}

    for key, expected_type in schema.items():
        raw_value = parameters.get(key)

        if expected_type == "int":
            cleaned[key] = sanitize_int(raw_value)
        elif expected_type == "id":
            cleaned[key] = sanitize_id(raw_value)
        elif expected_type == "string":
            cleaned[key] = sanitize_string(raw_value)
        else:
            cleaned[key] = raw_value

    return cleaned


def validate_plan_shape(plan: Dict[str, Any]) -> Dict[str, Any]:
    if not isinstance(plan, dict):
        return {
            "valid": False,
            "error": "Planner output is not a dictionary"
        }

    if "steps" not in plan:
        return {
            "valid": False,
            "error": "Planner output missing 'steps'"
        }

    if not isinstance(plan["steps"], list):
        return {
            "valid": False,
            "error": "'steps' must be a list"
        }

    return {"valid": True}


def normalize_plan(plan: Dict[str, Any], max_steps: int = 6) -> Dict[str, Any]:
    validation = validate_plan_shape(plan)
    if not validation["valid"]:
        return {
            "in_domain": False,
            "needs_clarification": False,
            "clarification_question": "",
            "steps": [],
            "error": validation["error"]
        }

    normalized_steps = []

    for step in plan["steps"][:max_steps]:
        if not isinstance(step, dict):
            continue

        api_name = step.get("api_name", "")
        parameters = step.get("parameters", {}) or {}
        reason = sanitize_string(step.get("reason", ""), max_len=300)

        if not validate_api_name(api_name):
            continue

        cleaned_parameters = validate_and_sanitize_parameters(api_name, parameters)

        normalized_steps.append({
            "api_name": api_name,
            "parameters": cleaned_parameters,
            "reason": reason
        })

    return {
        "in_domain": bool(plan.get("in_domain", True)),
        "needs_clarification": bool(plan.get("needs_clarification", False)),
        "clarification_question": sanitize_string(plan.get("clarification_question", ""), max_len=300),
        "steps": normalized_steps
    }


def safe_out_of_domain_response() -> Dict[str, Any]:
    return {
        "in_domain": False,
        "answer": "This system is designed to answer questions related to the provided dataset only."
    }


def safe_clarification_response(question: str) -> Dict[str, Any]:
    return {
        "in_domain": True,
        "needs_clarification": True,
        "clarification_question": question or "Please clarify your request."
    }

