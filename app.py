from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from services import *
from delivery_api import *
from payment_api import *
from product_api import *
from graph import *
from llms import handle_query_with_tools

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"

app = FastAPI(title="O2C Context Graph")

if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


class ChatRequest(BaseModel):
    query: str


class QueryRequest(BaseModel):
    query: str


TRACE_FUNCTIONS = {
    "customer": get_customer_graph,
    "order": get_order_graph,
    "delivery": get_delivery_graph,
    "billing": get_billing_graph,
    "payment": get_payment_graph,
    "product": get_product_graph,
}


@app.get("/", response_class=HTMLResponse)
def home():
    index_file = STATIC_DIR / "index.html"
    if index_file.exists():
        return FileResponse(index_file)
    return HTMLResponse("<h1>Frontend not found</h1>", status_code=500)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/chat")
def chat_api(request: ChatRequest):
    return handle_query_with_tools(request.query)


@app.post("/resolve-customer")
def resolve_customer_api(request: QueryRequest):
    return resolve_customer(request.query)


@app.get("/trace/{entity_type}/{entity_id}")
def trace_entity_api(entity_type: str, entity_id: str):
    entity_type = entity_type.lower().strip()
    if entity_type not in TRACE_FUNCTIONS:
        raise HTTPException(status_code=404, detail=f"Unsupported trace entity type: {entity_type}")
    return TRACE_FUNCTIONS[entity_type](entity_id)


@app.get("/analytics/orders/delivered-not-billed")
def delivered_not_billed_api():
    return find_orders_delivered_not_billed()


@app.get("/analytics/orders/billed-not-paid")
def billed_not_paid_api():
    return find_orders_billed_not_paid()


@app.get("/analytics/products/top-by-billing-count")
def top_products_by_billing_count_api(limit: int = Query(default=10, ge=1, le=100)):
    return get_top_products_by_billing_count(limit)


@app.get("/customer/{customer_id}")
def customer_details_api(customer_id: str):
    return get_customer_details(customer_id)


@app.get("/customer/{customer_id}/address")
def customer_address_api(customer_id: str):
    return get_customer_address(customer_id)


@app.get("/customer/{customer_id}/orders")
def customer_orders_api(customer_id: str):
    return get_customer_orders(customer_id)


@app.get("/customer/{customer_id}/orders/latest")
def customer_latest_orders_api(customer_id: str, limit: int = Query(default=5, ge=1, le=50)):
    return get_customer_latest_orders(customer_id, limit)


@app.get("/customer/{customer_id}/orders/top")
def customer_top_orders_api(customer_id: str, limit: int = Query(default=5, ge=1, le=50)):
    return get_customer_top_orders(customer_id, limit)


@app.get("/customer/{customer_id}/orders/date-range")
def customer_orders_date_range_api(customer_id: str, start_date: str, end_date: str):
    return get_customer_orders_by_date_range(customer_id, start_date, end_date)


@app.get("/customer/{customer_id}/orders/{order_id}")
def customer_order_by_id_api(customer_id: str, order_id: str):
    return get_customer_order_by_id(customer_id, order_id)


@app.get("/customer/{customer_id}/order-ids")
def customer_order_ids_api(customer_id: str, count: int = Query(default=5, ge=1, le=100)):
    return get_customer_order_ids(customer_id, count)


@app.get("/customer/{customer_id}/orders/delivering-today")
def customer_orders_delivering_today_api(customer_id: str):
    return get_customer_orders_delivering_today(customer_id)


@app.get("/customer/{customer_id}/orders/upcoming-delivery")
def customer_orders_upcoming_delivery_api(customer_id: str, days: int = Query(default=3, ge=1, le=30)):
    return get_customer_orders_delivering_in_next_days(customer_id, days)


@app.get("/customer/{customer_id}/orders/delivery-completed")
def customer_orders_delivery_completed_api(customer_id: str):
    return get_customer_orders_delivery_completed(customer_id)


@app.get("/customer/{customer_id}/orders/delivery-pending")
def customer_orders_delivery_pending_api(customer_id: str):
    return get_customer_orders_delivery_pending(customer_id)


@app.get("/customer/{customer_id}/orders/without-delivery")
def customer_orders_without_delivery_api(customer_id: str):
    return get_customer_orders_without_delivery(customer_id)


@app.get("/customer/{customer_id}/orders/with-delivery-details")
def customer_orders_with_delivery_details_api(customer_id: str):
    return get_customer_orders_with_delivery_details(customer_id)


@app.get("/customer/{customer_id}/billing")
def customer_billing_api(customer_id: str):
    return get_customer_billing(customer_id)


@app.get("/customer/{customer_id}/billing/latest")
def customer_latest_billing_api(customer_id: str, limit: int = Query(default=5, ge=1, le=50)):
    return get_customer_latest_billing(customer_id, limit)


@app.get("/customer/{customer_id}/billing/cancelled")
def customer_billing_cancelled_api(customer_id: str):
    return get_customer_billing_cancelled(customer_id)


@app.get("/customer/{customer_id}/billing/not-cancelled")
def customer_billing_not_cancelled_api(customer_id: str):
    return get_customer_billing_not_cancelled(customer_id)


@app.get("/customer/{customer_id}/billing/unpaid")
def customer_unpaid_billing_api(customer_id: str):
    return get_customer_unpaid_billing_documents(customer_id)


@app.get("/customer/{customer_id}/billing/paid")
def customer_paid_billing_api(customer_id: str):
    return get_customer_paid_billing_documents(customer_id)


@app.get("/customer/{customer_id}/payments")
def customer_payments_api(customer_id: str):
    return get_customer_payments(customer_id)


@app.get("/customer/{customer_id}/payments/latest")
def customer_latest_payments_api(customer_id: str, limit: int = Query(default=5, ge=1, le=50)):
    return get_customer_latest_payments(customer_id, limit)


@app.get("/customer/{customer_id}/deliveries")
def customer_deliveries_api(customer_id: str):
    return get_customer_deliveries(customer_id)


@app.get("/customer/{customer_id}/deliveries/latest")
def customer_latest_deliveries_api(customer_id: str, limit: int = Query(default=5, ge=1, le=50)):
    return get_customer_latest_deliveries(customer_id, limit)


@app.get("/customer/{customer_id}/delivery-ids")
def customer_delivery_ids_api(customer_id: str, count: int = Query(default=5, ge=1, le=100)):
    return get_customer_delivery_ids(customer_id, count)


@app.get("/customer/{customer_id}/counts/orders")
def customer_order_count_api(customer_id: str):
    return get_customer_order_count(customer_id)


@app.get("/customer/{customer_id}/counts/billing")
def customer_billing_count_api(customer_id: str):
    return get_customer_billing_count(customer_id)


@app.get("/customer/{customer_id}/counts/payments")
def customer_payment_count_api(customer_id: str):
    return get_customer_payment_count(customer_id)


@app.get("/customer/{customer_id}/counts/deliveries")
def customer_delivery_count_api(customer_id: str):
    return get_customer_delivery_count(customer_id)


@app.get("/customer/{customer_id}/counts/products")
def customer_product_count_api(customer_id: str):
    return get_customer_product_count(customer_id)


@app.get("/customer/{customer_id}/totals/orders")
def customer_total_order_value_api(customer_id: str):
    return get_customer_total_order_value(customer_id)


@app.get("/customer/{customer_id}/totals/billing")
def customer_total_billed_value_api(customer_id: str):
    return get_customer_total_billed_value(customer_id)


@app.get("/customer/{customer_id}/totals/payments")
def customer_total_paid_value_api(customer_id: str):
    return get_customer_total_paid_value(customer_id)


@app.get("/customer/{customer_id}/totals/orders/average")
def customer_average_order_value_api(customer_id: str):
    return get_customer_average_order_value(customer_id)


@app.get("/customer/{customer_id}/dates/first-order")
def customer_first_order_date_api(customer_id: str):
    return get_customer_first_order_date(customer_id)


@app.get("/customer/{customer_id}/dates/last-order")
def customer_last_order_date_api(customer_id: str):
    return get_customer_last_order_date(customer_id)


@app.get("/customer/{customer_id}/dates/last-billing")
def customer_last_billing_date_api(customer_id: str):
    return get_customer_last_billing_date(customer_id)


@app.get("/customer/{customer_id}/dates/last-payment")
def customer_last_payment_date_api(customer_id: str):
    return get_customer_last_payment_date(customer_id)


@app.get("/customer/{customer_id}/activity/latest")
def customer_latest_activity_api(customer_id: str):
    return get_customer_latest_activity(customer_id)


@app.get("/customer/{customer_id}/products")
def customer_products_api(customer_id: str):
    return get_customer_products(customer_id)


@app.get("/customer/{customer_id}/products/top-by-quantity")
def customer_top_products_by_quantity_api(customer_id: str, limit: int = Query(default=5, ge=1, le=50)):
    return get_customer_top_products_by_quantity(customer_id, limit)


@app.get("/customer/{customer_id}/products/least-by-quantity")
def customer_least_products_by_quantity_api(customer_id: str, limit: int = Query(default=5, ge=1, le=50)):
    return get_customer_least_products_by_quantity(customer_id, limit)


@app.get("/customer/{customer_id}/products/top-by-order-count")
def customer_top_products_by_order_count_api(customer_id: str, limit: int = Query(default=5, ge=1, le=50)):
    return get_customer_top_products_by_order_count(customer_id, limit)


@app.get("/customer/{customer_id}/products/least-by-order-count")
def customer_least_products_by_order_count_api(customer_id: str, limit: int = Query(default=5, ge=1, le=50)):
    return get_customer_least_products_by_order_count(customer_id, limit)


@app.get("/customer/{customer_id}/products/{product_id}/orders")
def customer_orders_for_product_api(customer_id: str, product_id: str):
    return get_customer_orders_for_product(customer_id, product_id)


@app.get("/customer/{customer_id}/orders/billed")
def customer_orders_billed_api(customer_id: str):
    return get_customer_orders_billed(customer_id)


@app.get("/customer/{customer_id}/orders/not-billed")
def customer_orders_not_billed_api(customer_id: str):
    return get_customer_orders_not_billed(customer_id)


@app.get("/customer/{customer_id}/flow/order-to-delivery")
def customer_order_to_delivery_flow_api(customer_id: str):
    return get_customer_order_to_delivery_flow(customer_id)


@app.get("/customer/{customer_id}/flow/delivery-to-billing")
def customer_delivery_to_billing_flow_api(customer_id: str):
    return get_customer_delivery_to_billing_flow(customer_id)


@app.get("/customer/{customer_id}/flow/full")
def customer_full_o2c_flow_api(customer_id: str):
    return get_customer_full_o2c_flow(customer_id)


@app.get("/customer/{customer_id}/summary")
def customer_full_summary_api(customer_id: str):
    return get_customer_full_summary(customer_id)


@app.get("/order/{order_id}")
def order_details_api(order_id: str):
    return get_order_details(order_id)


@app.get("/order/{order_id}/customer")
def order_customer_api(order_id: str):
    return get_order_customer(order_id)


@app.get("/order/{order_id}/items")
def order_items_api(order_id: str):
    return get_order_items(order_id)


@app.get("/order/{order_id}/products")
def order_products_api(order_id: str):
    return get_order_products(order_id)


@app.get("/order/{order_id}/counts/products")
def order_product_count_api(order_id: str):
    return get_order_product_count(order_id)


@app.get("/order/{order_id}/totals/quantity")
def order_total_quantity_api(order_id: str):
    return get_order_total_quantity(order_id)


@app.get("/order/{order_id}/deliveries")
def order_delivery_details_api(order_id: str):
    return get_order_delivery_details(order_id)


@app.get("/order/{order_id}/delivery-ids")
def order_delivery_ids_api(order_id: str):
    return get_order_delivery_ids(order_id)


@app.get("/order/{order_id}/delivery-summary")
def order_delivery_summary_api(order_id: str):
    return get_order_delivery_summary(order_id)


@app.get("/order/{order_id}/billing")
def order_billing_details_api(order_id: str):
    return get_order_billing_details(order_id)


@app.get("/order/{order_id}/billing-ids")
def order_billing_ids_api(order_id: str):
    return get_order_billing_ids(order_id)


@app.get("/order/{order_id}/billing-summary")
def order_billing_summary_api(order_id: str):
    return get_order_billing_summary(order_id)


@app.get("/order/{order_id}/payments")
def order_payment_details_api(order_id: str):
    return get_order_payment_details(order_id)


@app.get("/order/{order_id}/payment-ids")
def order_payment_ids_api(order_id: str):
    return get_order_payment_ids(order_id)


@app.get("/order/{order_id}/payment-summary")
def order_payment_summary_api(order_id: str):
    return get_order_payment_summary(order_id)


@app.get("/order/{order_id}/status")
def order_status_summary_api(order_id: str):
    return get_order_status_summary(order_id)


@app.get("/order/{order_id}/is-delivered")
def order_is_delivered_api(order_id: str):
    return is_order_delivered(order_id)


@app.get("/order/{order_id}/is-not-delivered")
def order_not_delivered_api(order_id: str):
    return is_order_not_delivered(order_id)


@app.get("/order/{order_id}/is-billed")
def order_is_billed_api(order_id: str):
    return is_order_billed(order_id)


@app.get("/order/{order_id}/is-paid")
def order_is_paid_api(order_id: str):
    return is_order_paid(order_id)


@app.get("/order/{order_id}/is-delivered-not-billed")
def order_delivered_not_billed_api(order_id: str):
    return is_order_delivered_not_billed(order_id)


@app.get("/order/{order_id}/is-billed-not-paid")
def order_billed_not_paid_api(order_id: str):
    return is_order_billed_not_paid(order_id)


@app.get("/order/{order_id}/schedule-lines")
def order_schedule_lines_api(order_id: str):
    return get_order_schedule_lines(order_id)


@app.get("/order/{order_id}/schedule-lines/confirmed-dates")
def order_confirmed_delivery_dates_api(order_id: str):
    return get_order_confirmed_delivery_dates(order_id)


@app.get("/order/{order_id}/schedule-lines/total-confirmed-quantity")
def order_total_confirmed_quantity_api(order_id: str):
    return get_order_total_confirmed_quantity(order_id)


@app.get("/order/{order_id}/schedule-lines/count")
def order_schedule_line_count_api(order_id: str):
    return get_order_schedule_line_count(order_id)


@app.get("/order/{order_id}/schedule-lines/latest-confirmed-date")
def order_latest_confirmed_delivery_date_api(order_id: str):
    return get_order_latest_confirmed_delivery_date(order_id)


@app.get("/order/{order_id}/schedule-lines/earliest-confirmed-date")
def order_earliest_confirmed_delivery_date_api(order_id: str):
    return get_order_earliest_confirmed_delivery_date(order_id)


@app.get("/order/{order_id}/schedule-lines/summary")
def order_schedule_summary_api(order_id: str):
    return get_order_schedule_summary(order_id)


@app.get("/order/{order_id}/flow/full")
def order_full_o2c_flow_api(order_id: str):
    return get_order_full_o2c_flow(order_id)


@app.get("/billing/{billing_document_id}")
def billing_details_api(billing_document_id: str):
    return get_billing_details(billing_document_id)


@app.get("/billing/{billing_document_id}/customer")
def billing_customer_api(billing_document_id: str):
    return get_billing_customer(billing_document_id)


@app.get("/billing/{billing_document_id}/items")
def billing_items_api(billing_document_id: str):
    return get_billing_items(billing_document_id)


@app.get("/billing/{billing_document_id}/products")
def billing_products_api(billing_document_id: str):
    return get_billing_products(billing_document_id)


@app.get("/billing/{billing_document_id}/counts/products")
def billing_product_count_api(billing_document_id: str):
    return get_billing_product_count(billing_document_id)


@app.get("/billing/{billing_document_id}/totals/quantity")
def billing_total_quantity_api(billing_document_id: str):
    return get_billing_total_quantity(billing_document_id)


@app.get("/billing/{billing_document_id}/deliveries")
def billing_delivery_details_api(billing_document_id: str):
    return get_billing_delivery_details(billing_document_id)


@app.get("/billing/{billing_document_id}/delivery-ids")
def billing_delivery_ids_api(billing_document_id: str):
    return get_billing_delivery_ids(billing_document_id)


@app.get("/billing/{billing_document_id}/orders")
def billing_order_details_api(billing_document_id: str):
    return get_billing_order_details(billing_document_id)


@app.get("/billing/{billing_document_id}/order-ids")
def billing_order_ids_api(billing_document_id: str):
    return get_billing_order_ids(billing_document_id)


@app.get("/billing/{billing_document_id}/payments")
def billing_payment_details_api(billing_document_id: str):
    return get_billing_payment_details(billing_document_id)


@app.get("/billing/{billing_document_id}/payment-ids")
def billing_payment_ids_api(billing_document_id: str):
    return get_billing_payment_ids(billing_document_id)


@app.get("/billing/{billing_document_id}/status")
def billing_status_summary_api(billing_document_id: str):
    return get_billing_status_summary(billing_document_id)


@app.get("/billing/{billing_document_id}/is-cancelled")
def billing_is_cancelled_api(billing_document_id: str):
    return is_billing_cancelled(billing_document_id)


@app.get("/billing/{billing_document_id}/is-paid")
def billing_is_paid_api(billing_document_id: str):
    return is_billing_paid(billing_document_id)


@app.get("/billing/{billing_document_id}/summary")
def billing_summary_api(billing_document_id: str):
    return get_billing_summary(billing_document_id)


@app.get("/billing/{billing_document_id}/flow/full")
def billing_full_flow_api(billing_document_id: str):
    return get_billing_full_flow(billing_document_id)


@app.get("/delivery/{delivery_id}")
def delivery_details_api(delivery_id: str):
    return get_delivery_details(delivery_id)


@app.get("/delivery/{delivery_id}/items")
def delivery_items_api(delivery_id: str):
    return get_delivery_items(delivery_id)


@app.get("/delivery/{delivery_id}/orders")
def delivery_orders_api(delivery_id: str):
    return get_delivery_order_details(delivery_id)


@app.get("/delivery/{delivery_id}/order-ids")
def delivery_order_ids_api(delivery_id: str):
    return get_delivery_order_ids(delivery_id)


@app.get("/delivery/{delivery_id}/billing")
def delivery_billing_api(delivery_id: str):
    return get_delivery_billing_details(delivery_id)


@app.get("/delivery/{delivery_id}/billing-ids")
def delivery_billing_ids_api(delivery_id: str):
    return get_delivery_billing_ids(delivery_id)


@app.get("/delivery/{delivery_id}/customer")
def delivery_customer_api(delivery_id: str):
    return get_delivery_customer(delivery_id)


@app.get("/delivery/{delivery_id}/products")
def delivery_products_api(delivery_id: str):
    return get_delivery_products(delivery_id)


@app.get("/delivery/{delivery_id}/status")
def delivery_status_api(delivery_id: str):
    return get_delivery_status_summary(delivery_id)


@app.get("/delivery/{delivery_id}/quantity-summary")
def delivery_quantity_summary_api(delivery_id: str):
    return get_delivery_quantity_summary(delivery_id)


@app.get("/delivery/{delivery_id}/payments")
def delivery_payments_api(delivery_id: str):
    return get_delivery_payment_details(delivery_id)


@app.get("/delivery/{delivery_id}/flow/full")
def delivery_full_flow_api(delivery_id: str):
    return get_delivery_full_flow(delivery_id)


@app.get("/payment/{accounting_document_id}")
def payment_details_api(accounting_document_id: str):
    return get_payment_details(accounting_document_id)


@app.get("/payment/{accounting_document_id}/customer")
def payment_customer_api(accounting_document_id: str):
    return get_payment_customer(accounting_document_id)


@app.get("/payment/{accounting_document_id}/billing")
def payment_billing_api(accounting_document_id: str):
    return get_payment_billing_details(accounting_document_id)


@app.get("/payment/{accounting_document_id}/billing-ids")
def payment_billing_ids_api(accounting_document_id: str):
    return get_payment_billing_ids(accounting_document_id)


@app.get("/payment/{accounting_document_id}/orders")
def payment_orders_api(accounting_document_id: str):
    return get_payment_order_details(accounting_document_id)


@app.get("/payment/{accounting_document_id}/order-ids")
def payment_order_ids_api(accounting_document_id: str):
    return get_payment_order_ids(accounting_document_id)


@app.get("/payment/{accounting_document_id}/deliveries")
def payment_deliveries_api(accounting_document_id: str):
    return get_payment_delivery_details(accounting_document_id)


@app.get("/payment/{accounting_document_id}/summary")
def payment_summary_api(accounting_document_id: str):
    return get_payment_summary(accounting_document_id)


@app.get("/payment/{accounting_document_id}/flow/full")
def payment_full_flow_api(accounting_document_id: str):
    return get_payment_full_flow(accounting_document_id)


@app.get("/product/{product_id}")
def product_details_api(product_id: str):
    return get_product_details(product_id)


@app.get("/product/{product_id}/orders")
def product_orders_api(product_id: str):
    return get_product_orders(product_id)


@app.get("/product/{product_id}/order-ids")
def product_order_ids_api(product_id: str):
    return get_product_order_ids(product_id)


@app.get("/product/{product_id}/customers")
def product_customers_api(product_id: str):
    return get_product_customers(product_id)


@app.get("/product/{product_id}/customer-ids")
def product_customer_ids_api(product_id: str):
    return get_product_customer_ids(product_id)


@app.get("/product/{product_id}/billing")
def product_billing_api(product_id: str):
    return get_product_billing_details(product_id)


@app.get("/product/{product_id}/billing-ids")
def product_billing_ids_api(product_id: str):
    return get_product_billing_ids(product_id)


@app.get("/product/{product_id}/totals/order-quantity")
def product_total_order_quantity_api(product_id: str):
    return get_product_total_order_quantity(product_id)


@app.get("/product/{product_id}/totals/billed-quantity")
def product_total_billed_quantity_api(product_id: str):
    return get_product_total_billed_quantity(product_id)


@app.get("/product/{product_id}/counts/orders")
def product_order_count_api(product_id: str):
    return get_product_order_count(product_id)


@app.get("/product/{product_id}/counts/billing")
def product_billing_count_api(product_id: str):
    return get_product_billing_count(product_id)


@app.get("/product/{product_id}/summary")
def product_summary_api(product_id: str):
    return get_product_summary(product_id)


@app.get("/trace/customer/{customer_id}")
def trace_customer_graph_api(customer_id: str):
    return get_customer_graph(customer_id)


@app.get("/trace/order/{order_id}")
def trace_order_graph_api(order_id: str):
    return get_order_graph(order_id)


@app.get("/trace/delivery/{delivery_id}")
def trace_delivery_graph_api(delivery_id: str):
    return get_delivery_graph(delivery_id)


@app.get("/trace/billing/{billing_document_id}")
def trace_billing_graph_api(billing_document_id: str):
    return get_billing_graph(billing_document_id)


@app.get("/trace/payment/{accounting_document_id}")
def trace_payment_graph_api(accounting_document_id: str):
    return get_payment_graph(accounting_document_id)


@app.get("/trace/product/{product_id}")
def trace_product_graph_api(product_id: str):
    return get_product_graph(product_id)
