import sqlite3
import re

DB_PATH = "graph.db"
def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def run_query(sql, params=()):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(sql, params)
    rows = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return rows


def table_exists(table_name: str):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name=?",
        (table_name,)
    )
    row = cursor.fetchone()
    conn.close()
    return row is not None


def resolve_customer(user_input: str):
    conn = get_connection()
    cursor = conn.cursor()
    user_input = user_input.strip()

    match = re.search(r"\b\d{6,}\b", user_input)
    if match:
        customer_id = match.group(0)
        cursor.execute(
            "SELECT * FROM customer_node WHERE customer_id = ?",
            (customer_id,)
        )
        row = cursor.fetchone()
        conn.close()

        if row:
            return {
                "found": True,
                "search_type": "customer_id",
                "customer_id": row["customer_id"],
                "customer_data": dict(row)
            }

        return {
            "found": False,
            "search_type": "customer_id",
            "message": f"Customer ID {customer_id} not found"
        }

    try:
        cursor.execute(
            "SELECT * FROM customer_node WHERE LOWER(customer_name) LIKE LOWER(?)",
            (f"%{user_input}%",)
        )
        rows = cursor.fetchall()
        conn.close()

        if len(rows) == 1:
            row = rows[0]
            return {
                "found": True,
                "search_type": "customer_name",
                "customer_id": row["customer_id"],
                "customer_data": dict(row)
            }

        if len(rows) > 1:
            return {
                "found": False,
                "search_type": "customer_name",
                "message": "Multiple customers matched. Please provide a more specific name.",
                "matches": [dict(r) for r in rows]
            }

        return {
            "found": False,
            "search_type": "customer_name",
            "message": f"No customer found matching '{user_input}'"
        }

    except sqlite3.OperationalError:
        conn.close()
        return {
            "found": False,
            "message": "customer_name column is not available in customer_node table."
        }


def get_customer_details(customer_id: str):
    sql = "SELECT * FROM customer_node WHERE customer_id = ?"
    return run_query(sql, (customer_id,))


def get_customer_orders(customer_id: str):
    sql = """
        SELECT *
        FROM order_node
        WHERE sold_to_party = ?
        ORDER BY creation_date DESC, sales_order_id DESC
    """
    return run_query(sql, (customer_id,))


def get_customer_latest_orders(customer_id: str, limit: int = 5):
    sql = """
        SELECT *
        FROM order_node
        WHERE sold_to_party = ?
        ORDER BY creation_date DESC, sales_order_id DESC
        LIMIT ?
    """
    return run_query(sql, (customer_id, limit))


def get_customer_top_orders(customer_id: str, limit: int = 5):
    sql = """
        SELECT *
        FROM order_node
        WHERE sold_to_party = ?
        ORDER BY total_net_amount DESC, creation_date DESC
        LIMIT ?
    """
    return run_query(sql, (customer_id, limit))


def get_customer_orders_by_date_range(customer_id: str, start_date: str, end_date: str):
    sql = """
        SELECT *
        FROM order_node
        WHERE sold_to_party = ?
          AND DATE(creation_date) BETWEEN DATE(?) AND DATE(?)
        ORDER BY creation_date DESC, sales_order_id DESC
    """
    return run_query(sql, (customer_id, start_date, end_date))


def get_customer_order_by_id(customer_id: str, order_id: str):
    sql = """
        SELECT *
        FROM order_node
        WHERE sold_to_party = ?
          AND sales_order_id = ?
    """
    return run_query(sql, (customer_id, order_id))
from datetime import date,timedelta
def get_customer_orders_delivering_today(customer_id: str):
    today = date.today().isoformat()

    sql = """
        SELECT *
        FROM order_node
        WHERE sold_to_party = ?
          AND DATE(requested_delivery_date) = DATE(?)
        ORDER BY requested_delivery_date ASC, sales_order_id ASC
    """
    return run_query(sql, (customer_id, today))

def get_customer_orders_delivering_in_next_days(customer_id: str, days: int = 3):
    today = date.today()
    future_date = today + timedelta(days=days)

    sql = """
        SELECT *
        FROM order_node
        WHERE sold_to_party = ?
          AND DATE(requested_delivery_date) BETWEEN DATE(?) AND DATE(?)
        ORDER BY requested_delivery_date ASC, sales_order_id ASC
    """
    return run_query(sql, (customer_id, today.isoformat(), future_date.isoformat()))

def get_customer_orders_delivery_completed(customer_id: str):
    sql = """
        SELECT *
        FROM order_node
        WHERE sold_to_party = ?
          AND overall_delivery_status = 'C'
        ORDER BY creation_date DESC, sales_order_id DESC
    """
    return run_query(sql, (customer_id,))

def get_customer_orders_delivery_pending(customer_id: str):
    sql = """
        SELECT *
        FROM order_node
        WHERE sold_to_party = ?
          AND (overall_delivery_status IS NULL OR overall_delivery_status != 'C')
        ORDER BY requested_delivery_date ASC, sales_order_id ASC
    """
    return run_query(sql, (customer_id,))

def get_customer_orders_with_delivery_details(customer_id: str):
    if not table_exists("outbound_delivery_items"):
        return {"available": False, "message": "outbound_delivery_items table is not loaded."}

    sql = """
        SELECT DISTINCT
            o.sales_order_id,
            o.creation_date,
            o.requested_delivery_date,
            o.overall_delivery_status,
            d.delivery_id,
            d.creation_date AS delivery_creation_date,
            d.overall_goods_movement_status,
            d.overall_picking_status,
            d.overall_proof_of_delivery_status
        FROM order_node o
        LEFT JOIN outbound_delivery_items odi
          ON o.sales_order_id = odi.referenceSdDocument
        LEFT JOIN delivery_node d
          ON odi.deliveryDocument = d.delivery_id
        WHERE o.sold_to_party = ?
        ORDER BY o.requested_delivery_date ASC, o.sales_order_id ASC
    """
    return {"available": True, "data": run_query(sql, (customer_id,))}

def get_customer_orders_without_delivery(customer_id: str):
    if not table_exists("outbound_delivery_items"):
        return {"available": False, "message": "outbound_delivery_items table is not loaded."}

    sql = """
        SELECT DISTINCT o.*
        FROM order_node o
        LEFT JOIN outbound_delivery_items odi
          ON o.sales_order_id = odi.referenceSdDocument
        WHERE o.sold_to_party = ?
          AND odi.deliveryDocument IS NULL
        ORDER BY o.creation_date DESC, o.sales_order_id DESC
    """
    return {"available": True, "data": run_query(sql, (customer_id,))}


def get_customer_billing(customer_id: str):
    sql = """
        SELECT *
        FROM billing_document_node
        WHERE sold_to_party = ?
        ORDER BY billing_document_date DESC, billing_document_id DESC
    """
    return run_query(sql, (customer_id,))


def get_customer_latest_billing(customer_id: str, limit: int = 5):
    sql = """
        SELECT *
        FROM billing_document_node
        WHERE sold_to_party = ?
        ORDER BY billing_document_date DESC, billing_document_id DESC
        LIMIT ?
    """
    return run_query(sql, (customer_id, limit))


def get_customer_payments(customer_id: str):
    sql = """
        SELECT *
        FROM payment_node
        WHERE customer_id = ?
        ORDER BY posting_date DESC, accounting_document DESC
    """
    return run_query(sql, (customer_id,))


def get_customer_latest_payments(customer_id: str, limit: int = 5):
    sql = """
        SELECT *
        FROM payment_node
        WHERE customer_id = ?
        ORDER BY posting_date DESC, accounting_document DESC
        LIMIT ?
    """
    return run_query(sql, (customer_id, limit))


def get_customer_order_count(customer_id: str):
    sql = """
        SELECT COUNT(*) AS order_count
        FROM order_node
        WHERE sold_to_party = ?
    """
    return run_query(sql, (customer_id,))


def get_customer_billing_count(customer_id: str):
    sql = """
        SELECT COUNT(*) AS billing_count
        FROM billing_document_node
        WHERE sold_to_party = ?
    """
    return run_query(sql, (customer_id,))


def get_customer_payment_count(customer_id: str):
    sql = """
        SELECT COUNT(*) AS payment_count
        FROM payment_node
        WHERE customer_id = ?
    """
    return run_query(sql, (customer_id,))


def get_customer_total_order_value(customer_id: str):
    sql = """
        SELECT COALESCE(SUM(total_net_amount), 0) AS total_order_value
        FROM order_node
        WHERE sold_to_party = ?
    """
    return run_query(sql, (customer_id,))


def get_customer_total_billed_value(customer_id: str):
    sql = """
        SELECT COALESCE(SUM(total_net_amount), 0) AS total_billed_value
        FROM billing_document_node
        WHERE sold_to_party = ?
    """
    return run_query(sql, (customer_id,))


def get_customer_total_paid_value(customer_id: str):
    sql = """
        SELECT COALESCE(SUM(amount_in_transaction_currency), 0) AS total_paid_value
        FROM payment_node
        WHERE customer_id = ?
    """
    return run_query(sql, (customer_id,))


def get_customer_top_products_by_quantity(customer_id: str, limit: int = 5):
    if not table_exists("sales_order_items"):
        return {"available": False, "message": "sales_order_items table is not loaded."}

    sql = """
        SELECT
            soi.material AS product_id,
            COALESCE(p.product_description, '') AS product_description,
            SUM(CAST(soi.requestedQuantity AS REAL)) AS total_quantity,
            COUNT(DISTINCT soi.salesOrder) AS order_count
        FROM sales_order_items soi
        JOIN order_node o
          ON o.sales_order_id = soi.salesOrder
        LEFT JOIN product_node p
          ON p.product_id = soi.material
        WHERE o.sold_to_party = ?
        GROUP BY soi.material, p.product_description
        ORDER BY total_quantity DESC, order_count DESC
        LIMIT ?
    """
    return run_query(sql, (customer_id, limit))


def get_customer_least_products_by_quantity(customer_id: str, limit: int = 5):
    if not table_exists("sales_order_items"):
        return {"available": False, "message": "sales_order_items table is not loaded."}

    sql = """
        SELECT
            soi.material AS product_id,
            COALESCE(p.product_description, '') AS product_description,
            SUM(CAST(soi.requestedQuantity AS REAL)) AS total_quantity,
            COUNT(DISTINCT soi.salesOrder) AS order_count
        FROM sales_order_items soi
        JOIN order_node o
          ON o.sales_order_id = soi.salesOrder
        LEFT JOIN product_node p
          ON p.product_id = soi.material
        WHERE o.sold_to_party = ?
        GROUP BY soi.material, p.product_description
        ORDER BY total_quantity ASC, order_count ASC
        LIMIT ?
    """
    return run_query(sql, (customer_id, limit))


def get_customer_top_products_by_order_count(customer_id: str, limit: int = 5):
    if not table_exists("sales_order_items"):
        return {"available": False, "message": "sales_order_items table is not loaded."}

    sql = """
        SELECT
            soi.material AS product_id,
            COALESCE(p.product_description, '') AS product_description,
            COUNT(DISTINCT soi.salesOrder) AS order_count,
            SUM(CAST(soi.requestedQuantity AS REAL)) AS total_quantity
        FROM sales_order_items soi
        JOIN order_node o
          ON o.sales_order_id = soi.salesOrder
        LEFT JOIN product_node p
          ON p.product_id = soi.material
        WHERE o.sold_to_party = ?
        GROUP BY soi.material, p.product_description
        ORDER BY order_count DESC, total_quantity DESC
        LIMIT ?
    """
    return run_query(sql, (customer_id, limit))


def get_customer_least_products_by_order_count(customer_id: str, limit: int = 5):
    if not table_exists("sales_order_items"):
        return {"available": False, "message": "sales_order_items table is not loaded."}

    sql = """
        SELECT
            soi.material AS product_id,
            COALESCE(p.product_description, '') AS product_description,
            COUNT(DISTINCT soi.salesOrder) AS order_count,
            SUM(CAST(soi.requestedQuantity AS REAL)) AS total_quantity
        FROM sales_order_items soi
        JOIN order_node o
          ON o.sales_order_id = soi.salesOrder
        LEFT JOIN product_node p
          ON p.product_id = soi.material
        WHERE o.sold_to_party = ?
        GROUP BY soi.material, p.product_description
        ORDER BY order_count ASC, total_quantity ASC
        LIMIT ?
    """
    return run_query(sql, (customer_id, limit))


def get_customer_full_summary(customer_id: str):
    customer = get_customer_details(customer_id)
    if not customer:
        return {"found": False, "message": f"No customer found for ID {customer_id}"}

    return {
        "found": True,
        "customer": customer,
        "order_count": get_customer_order_count(customer_id),
        "billing_count": get_customer_billing_count(customer_id),
        "payment_count": get_customer_payment_count(customer_id),
        "total_order_value": get_customer_total_order_value(customer_id),
        "total_billed_value": get_customer_total_billed_value(customer_id),
        "total_paid_value": get_customer_total_paid_value(customer_id),
        "latest_orders": get_customer_latest_orders(customer_id, 5),
        "latest_billing": get_customer_latest_billing(customer_id, 5),
        "latest_payments": get_customer_latest_payments(customer_id, 5),
        "top_products_by_quantity": get_customer_top_products_by_quantity(customer_id, 5)
    }
def get_customer_order_ids(customer_id: str, count: int = 5):
    sql = """
        SELECT sales_order_id
        FROM order_node
        WHERE sold_to_party = ?
        ORDER BY creation_date DESC, sales_order_id DESC
        LIMIT ?
    """
    return run_query(sql, (customer_id, count))

def get_customer_deliveries(customer_id: str):
    if not table_exists("outbound_delivery_items"):
        return {"available": False, "message": "outbound_delivery_items table is not loaded."}

    sql = """
        SELECT DISTINCT d.*
        FROM order_node o
        JOIN outbound_delivery_items odi
          ON o.sales_order_id = odi.referenceSdDocument
        JOIN delivery_node d
          ON odi.deliveryDocument = d.delivery_id
        WHERE o.sold_to_party = ?
        ORDER BY d.creation_date DESC, d.delivery_id DESC
    """
    return {"available": True, "data": run_query(sql, (customer_id,))}


def get_customer_latest_deliveries(customer_id: str, limit: int = 5):
    if not table_exists("outbound_delivery_items"):
        return {"available": False, "message": "outbound_delivery_items table is not loaded."}

    sql = """
        SELECT DISTINCT d.*
        FROM order_node o
        JOIN outbound_delivery_items odi
          ON o.sales_order_id = odi.referenceSdDocument
        JOIN delivery_node d
          ON odi.deliveryDocument = d.delivery_id
        WHERE o.sold_to_party = ?
        ORDER BY d.creation_date DESC, d.delivery_id DESC
        LIMIT ?
    """
    return {"available": True, "data": run_query(sql, (customer_id, limit))}


def get_customer_delivery_ids(customer_id: str, count: int = 5):
    if not table_exists("outbound_delivery_items"):
        return {"available": False, "message": "outbound_delivery_items table is not loaded."}

    sql = """
        SELECT DISTINCT d.delivery_id
        FROM order_node o
        JOIN outbound_delivery_items odi
          ON o.sales_order_id = odi.referenceSdDocument
        JOIN delivery_node d
          ON odi.deliveryDocument = d.delivery_id
        WHERE o.sold_to_party = ?
        ORDER BY d.creation_date DESC, d.delivery_id DESC
        LIMIT ?
    """
    return {"available": True, "data": run_query(sql, (customer_id, count))}


def get_customer_delivery_count(customer_id: str):
    if not table_exists("outbound_delivery_items"):
        return {"available": False, "message": "outbound_delivery_items table is not loaded."}

    sql = """
        SELECT COUNT(DISTINCT d.delivery_id) AS delivery_count
        FROM order_node o
        JOIN outbound_delivery_items odi
          ON o.sales_order_id = odi.referenceSdDocument
        JOIN delivery_node d
          ON odi.deliveryDocument = d.delivery_id
        WHERE o.sold_to_party = ?
    """
    return {"available": True, "data": run_query(sql, (customer_id,))}


def get_customer_orders_billed(customer_id: str):
    if not table_exists("outbound_delivery_items") or not table_exists("billing_document_items"):
        return {"available": False, "message": "Required raw tables are not loaded."}

    sql = """
        SELECT DISTINCT o.*
        FROM order_node o
        JOIN outbound_delivery_items odi
          ON o.sales_order_id = odi.referenceSdDocument
        JOIN billing_document_items bdi
          ON odi.deliveryDocument = bdi.referenceSdDocument
        WHERE o.sold_to_party = ?
        ORDER BY o.creation_date DESC, o.sales_order_id DESC
    """
    return run_query(sql, (customer_id,))


def get_customer_orders_not_billed(customer_id: str):
    if not table_exists("outbound_delivery_items") or not table_exists("billing_document_items"):
        return {"available": False, "message": "Required raw tables are not loaded."}

    sql = """
        SELECT DISTINCT o.*
        FROM order_node o
        LEFT JOIN outbound_delivery_items odi
          ON o.sales_order_id = odi.referenceSdDocument
        LEFT JOIN billing_document_items bdi
          ON odi.deliveryDocument = bdi.referenceSdDocument
        WHERE o.sold_to_party = ?
          AND odi.deliveryDocument IS NOT NULL
          AND bdi.billingDocument IS NULL
        ORDER BY o.creation_date DESC, o.sales_order_id DESC
    """
    return run_query(sql, (customer_id,))


def get_customer_billing_cancelled(customer_id: str):
    sql = """
        SELECT *
        FROM billing_document_node
        WHERE sold_to_party = ?
          AND billing_document_is_cancelled = 1
        ORDER BY billing_document_date DESC, billing_document_id DESC
    """
    return run_query(sql, (customer_id,))


def get_customer_billing_not_cancelled(customer_id: str):
    sql = """
        SELECT *
        FROM billing_document_node
        WHERE sold_to_party = ?
          AND (billing_document_is_cancelled = 0 OR billing_document_is_cancelled IS NULL)
        ORDER BY billing_document_date DESC, billing_document_id DESC
    """
    return run_query(sql, (customer_id,))


def get_customer_unpaid_billing_documents(customer_id: str):
    sql = """
        SELECT b.*
        FROM billing_document_node b
        LEFT JOIN payment_node p
          ON b.accounting_document = p.accounting_document
        WHERE b.sold_to_party = ?
          AND p.accounting_document IS NULL
        ORDER BY b.billing_document_date DESC, b.billing_document_id DESC
    """
    return run_query(sql, (customer_id,))


def get_customer_paid_billing_documents(customer_id: str):
    sql = """
        SELECT DISTINCT b.*
        FROM billing_document_node b
        JOIN payment_node p
          ON b.accounting_document = p.accounting_document
        WHERE b.sold_to_party = ?
        ORDER BY b.billing_document_date DESC, b.billing_document_id DESC
    """
    return run_query(sql, (customer_id,))


def get_customer_products(customer_id: str):
    if not table_exists("sales_order_items"):
        return {"available": False, "message": "sales_order_items table is not loaded."}

    sql = """
        SELECT DISTINCT
            soi.material AS product_id,
            COALESCE(p.product_description, '') AS product_description
        FROM sales_order_items soi
        JOIN order_node o
          ON o.sales_order_id = soi.salesOrder
        LEFT JOIN product_node p
          ON p.product_id = soi.material
        WHERE o.sold_to_party = ?
        ORDER BY product_description, product_id
    """
    return {"available": True, "data": run_query(sql, (customer_id,))}


def get_customer_product_count(customer_id: str):
    if not table_exists("sales_order_items"):
        return {"available": False, "message": "sales_order_items table is not loaded."}

    sql = """
        SELECT COUNT(DISTINCT soi.material) AS product_count
        FROM sales_order_items soi
        JOIN order_node o
          ON o.sales_order_id = soi.salesOrder
        WHERE o.sold_to_party = ?
    """
    return {"available": True, "data": run_query(sql, (customer_id,))}


def get_customer_orders_for_product(customer_id: str, product_id: str):
    if not table_exists("sales_order_items"):
        return {"available": False, "message": "sales_order_items table is not loaded."}

    sql = """
        SELECT DISTINCT o.*
        FROM order_node o
        JOIN sales_order_items soi
          ON o.sales_order_id = soi.salesOrder
        WHERE o.sold_to_party = ?
          AND soi.material = ?
        ORDER BY o.creation_date DESC, o.sales_order_id DESC
    """
    return {"available": True, "data": run_query(sql, (customer_id, product_id))}


def get_customer_average_order_value(customer_id: str):
    sql = """
        SELECT COALESCE(AVG(total_net_amount), 0) AS average_order_value
        FROM order_node
        WHERE sold_to_party = ?
    """
    return run_query(sql, (customer_id,))


def get_customer_first_order_date(customer_id: str):
    sql = """
        SELECT MIN(DATE(creation_date)) AS first_order_date
        FROM order_node
        WHERE sold_to_party = ?
    """
    return run_query(sql, (customer_id,))


def get_customer_last_order_date(customer_id: str):
    sql = """
        SELECT MAX(DATE(creation_date)) AS last_order_date
        FROM order_node
        WHERE sold_to_party = ?
    """
    return run_query(sql, (customer_id,))


def get_customer_last_billing_date(customer_id: str):
    sql = """
        SELECT MAX(DATE(billing_document_date)) AS last_billing_date
        FROM billing_document_node
        WHERE sold_to_party = ?
    """
    return run_query(sql, (customer_id,))


def get_customer_last_payment_date(customer_id: str):
    sql = """
        SELECT MAX(DATE(posting_date)) AS last_payment_date
        FROM payment_node
        WHERE customer_id = ?
    """
    return run_query(sql, (customer_id,))


def get_customer_latest_activity(customer_id: str):
    return {
        "last_order_date": get_customer_last_order_date(customer_id),
        "last_billing_date": get_customer_last_billing_date(customer_id),
        "last_payment_date": get_customer_last_payment_date(customer_id),
    }


def get_customer_order_to_delivery_flow(customer_id: str):
    if not table_exists("outbound_delivery_items"):
        return {"available": False, "message": "outbound_delivery_items table is not loaded."}

    sql = """
        SELECT DISTINCT
            o.sales_order_id,
            o.creation_date AS order_creation_date,
            o.requested_delivery_date,
            o.overall_delivery_status,
            d.delivery_id,
            d.creation_date AS delivery_creation_date,
            d.overall_goods_movement_status,
            d.overall_picking_status
        FROM order_node o
        LEFT JOIN outbound_delivery_items odi
          ON o.sales_order_id = odi.referenceSdDocument
        LEFT JOIN delivery_node d
          ON odi.deliveryDocument = d.delivery_id
        WHERE o.sold_to_party = ?
        ORDER BY o.creation_date DESC, o.sales_order_id DESC
    """
    return {"available": True, "data": run_query(sql, (customer_id,))}


def get_customer_delivery_to_billing_flow(customer_id: str):
    if not table_exists("outbound_delivery_items") or not table_exists("billing_document_items"):
        return {"available": False, "message": "Required raw tables are not loaded."}

    sql = """
        SELECT DISTINCT
            d.delivery_id,
            d.creation_date AS delivery_creation_date,
            b.billing_document_id,
            b.billing_document_date,
            b.total_net_amount,
            b.billing_document_is_cancelled
        FROM order_node o
        JOIN outbound_delivery_items odi
          ON o.sales_order_id = odi.referenceSdDocument
        JOIN delivery_node d
          ON odi.deliveryDocument = d.delivery_id
        LEFT JOIN billing_document_items bdi
          ON d.delivery_id = bdi.referenceSdDocument
        LEFT JOIN billing_document_node b
          ON bdi.billingDocument = b.billing_document_id
        WHERE o.sold_to_party = ?
        ORDER BY d.creation_date DESC, d.delivery_id DESC
    """
    return {"available": True, "data": run_query(sql, (customer_id,))}


def get_customer_full_o2c_flow(customer_id: str):
    if not table_exists("outbound_delivery_items") or not table_exists("billing_document_items"):
        return {"available": False, "message": "Required raw tables are not loaded."}

    sql = """
        SELECT DISTINCT
            c.customer_id,
            o.sales_order_id,
            o.creation_date AS order_creation_date,
            d.delivery_id,
            d.creation_date AS delivery_creation_date,
            b.billing_document_id,
            b.billing_document_date,
            b.accounting_document,
            p.clearing_accounting_document,
            p.clearing_date,
            p.amount_in_transaction_currency,
            p.transaction_currency
        FROM customer_node c
        LEFT JOIN order_node o
          ON c.customer_id = o.sold_to_party
        LEFT JOIN outbound_delivery_items odi
          ON o.sales_order_id = odi.referenceSdDocument
        LEFT JOIN delivery_node d
          ON odi.deliveryDocument = d.delivery_id
        LEFT JOIN billing_document_items bdi
          ON d.delivery_id = bdi.referenceSdDocument
        LEFT JOIN billing_document_node b
          ON bdi.billingDocument = b.billing_document_id
        LEFT JOIN payment_node p
          ON b.accounting_document = p.accounting_document
        WHERE c.customer_id = ?
        ORDER BY o.creation_date DESC, o.sales_order_id DESC
    """
    return {"available": True, "data": run_query(sql, (customer_id,))}

def get_customer_address(customer_id: str):
    if not table_exists("business_partners") or not table_exists("business_partner_addresses"):
        return {"available": False, "message": "Address tables are not loaded."}

    sql = """
        SELECT
            bp.customer,
            bp.businessPartner,
            bp.addressId,
            bpa.city,
            bpa.region,
            bpa.country,
            bpa.postalCode,
            bpa.streetName,
            bpa.houseNumber
        FROM business_partners bp
        JOIN business_partner_addresses bpa
            ON bp.addressId = bpa.addressId
        WHERE bp.customer = ?
    """
    return {"available": True, "data": run_query(sql, (customer_id,))}

def get_order_details(order_id: str):
    sql = """
        SELECT *
        FROM order_node
        WHERE sales_order_id = ?
    """
    return run_query(sql, (order_id,))

def get_order_customer(order_id: str):
    sql = """
        SELECT c.*
        FROM order_node o
        JOIN customer_node c
          ON o.sold_to_party = c.customer_id
        WHERE o.sales_order_id = ?
    """
    return run_query(sql, (order_id,))

def get_order_items(order_id: str):
    if not table_exists("sales_order_items"):
        return {"available": False, "message": "sales_order_items table is not loaded."}

    sql = """
        SELECT *
        FROM sales_order_items
        WHERE salesOrder = ?
        ORDER BY salesOrderItem
    """
    return {"available": True, "data": run_query(sql, (order_id,))}

def get_order_products(order_id: str):
    if not table_exists("sales_order_items"):
        return {"available": False, "message": "sales_order_items table is not loaded."}

    sql = """
        SELECT
            soi.material AS product_id,
            COALESCE(p.product_description, '') AS product_description,
            soi.requestedQuantity,
            soi.requestedQuantityUnit,
            soi.netAmount,
            soi.materialGroup
        FROM sales_order_items soi
        LEFT JOIN product_node p
          ON soi.material = p.product_id
        WHERE soi.salesOrder = ?
        ORDER BY soi.salesOrderItem
    """
    return {"available": True, "data": run_query(sql, (order_id,))}

def get_order_product_count(order_id: str):
    if not table_exists("sales_order_items"):
        return {"available": False, "message": "sales_order_items table is not loaded."}

    sql = """
        SELECT COUNT(DISTINCT material) AS product_count
        FROM sales_order_items
        WHERE salesOrder = ?
    """
    return {"available": True, "data": run_query(sql, (order_id,))}

def get_order_total_quantity(order_id: str):
    if not table_exists("sales_order_items"):
        return {"available": False, "message": "sales_order_items table is not loaded."}

    sql = """
        SELECT COALESCE(SUM(CAST(requestedQuantity AS REAL)), 0) AS total_quantity
        FROM sales_order_items
        WHERE salesOrder = ?
    """
    return {"available": True, "data": run_query(sql, (order_id,))}

def get_order_delivery_details(order_id: str):
    if not table_exists("outbound_delivery_items"):
        return {"available": False, "message": "outbound_delivery_items table is not loaded."}

    sql = """
        SELECT DISTINCT d.*
        FROM outbound_delivery_items odi
        JOIN delivery_node d
          ON odi.deliveryDocument = d.delivery_id
        WHERE odi.referenceSdDocument = ?
        ORDER BY d.creation_date DESC, d.delivery_id DESC
    """
    return {"available": True, "data": run_query(sql, (order_id,))}

def get_order_delivery_ids(order_id: str):
    if not table_exists("outbound_delivery_items"):
        return {"available": False, "message": "outbound_delivery_items table is not loaded."}

    sql = """
        SELECT DISTINCT d.delivery_id
        FROM outbound_delivery_items odi
        JOIN delivery_node d
          ON odi.deliveryDocument = d.delivery_id
        WHERE odi.referenceSdDocument = ?
        ORDER BY d.delivery_id
    """
    return {"available": True, "data": run_query(sql, (order_id,))}

def get_order_billing_details(order_id: str):
    if not table_exists("outbound_delivery_items") or not table_exists("billing_document_items"):
        return {"available": False, "message": "Required raw tables are not loaded."}

    sql = """
        SELECT DISTINCT b.*
        FROM outbound_delivery_items odi
        JOIN billing_document_items bdi
          ON odi.deliveryDocument = bdi.referenceSdDocument
        JOIN billing_document_node b
          ON bdi.billingDocument = b.billing_document_id
        WHERE odi.referenceSdDocument = ?
        ORDER BY b.billing_document_date DESC, b.billing_document_id DESC
    """
    return {"available": True, "data": run_query(sql, (order_id,))}


def get_order_billing_ids(order_id: str):
    if not table_exists("outbound_delivery_items") or not table_exists("billing_document_items"):
        return {"available": False, "message": "Required raw tables are not loaded."}

    sql = """
        SELECT DISTINCT b.billing_document_id
        FROM outbound_delivery_items odi
        JOIN billing_document_items bdi
          ON odi.deliveryDocument = bdi.referenceSdDocument
        JOIN billing_document_node b
          ON bdi.billingDocument = b.billing_document_id
        WHERE odi.referenceSdDocument = ?
        ORDER BY b.billing_document_id
    """
    return {"available": True, "data": run_query(sql, (order_id,))}

def get_order_payment_details(order_id: str):
    if not table_exists("outbound_delivery_items") or not table_exists("billing_document_items"):
        return {"available": False, "message": "Required raw tables are not loaded."}

    sql = """
        SELECT DISTINCT p.*
        FROM outbound_delivery_items odi
        JOIN billing_document_items bdi
          ON odi.deliveryDocument = bdi.referenceSdDocument
        JOIN billing_document_node b
          ON bdi.billingDocument = b.billing_document_id
        JOIN payment_node p
          ON b.accounting_document = p.accounting_document
        WHERE odi.referenceSdDocument = ?
        ORDER BY p.posting_date DESC, p.accounting_document DESC
    """
    return {"available": True, "data": run_query(sql, (order_id,))}

def get_order_payment_ids(order_id: str):
    if not table_exists("outbound_delivery_items") or not table_exists("billing_document_items"):
        return {"available": False, "message": "Required raw tables are not loaded."}

    sql = """
        SELECT DISTINCT p.accounting_document
        FROM outbound_delivery_items odi
        JOIN billing_document_items bdi
          ON odi.deliveryDocument = bdi.referenceSdDocument
        JOIN billing_document_node b
          ON bdi.billingDocument = b.billing_document_id
        JOIN payment_node p
          ON b.accounting_document = p.accounting_document
        WHERE odi.referenceSdDocument = ?
        ORDER BY p.accounting_document
    """
    return {"available": True, "data": run_query(sql, (order_id,))}

def get_order_status_summary(order_id: str):
    sql = """
        SELECT
            sales_order_id,
            overall_delivery_status,
            overall_billing_status,
            overall_reference_status,
            total_net_amount,
            requested_delivery_date
        FROM order_node
        WHERE sales_order_id = ?
    """
    return run_query(sql, (order_id,))

def is_order_delivered(order_id: str):
    sql = """
        SELECT
            sales_order_id,
            CASE
                WHEN overall_delivery_status = 'C' THEN 'Yes'
                ELSE 'No'
            END AS delivery_completed
        FROM order_node
        WHERE sales_order_id = ?
    """
    return run_query(sql, (order_id,))

def is_order_not_delivered(order_id: str):
    if not table_exists("outbound_delivery_items"):
        return {"available": False, "message": "outbound_delivery_items table is not loaded."}

    sql = """
        SELECT
            CASE
                WHEN COUNT(DISTINCT odi.deliveryDocument) = 0 THEN 'Yes'
                ELSE 'No'
            END AS not_delivered
        FROM outbound_delivery_items odi
        WHERE odi.referenceSdDocument = ?
    """
    return {"available": True, "data": run_query(sql, (order_id,))}

def get_order_delivery_summary(order_id: str):
    if not table_exists("outbound_delivery_items"):
        return {"available": False, "message": "outbound_delivery_items table is not loaded."}

    sql = """
        SELECT
            COUNT(DISTINCT d.delivery_id) AS delivery_count,
            MAX(d.creation_date) AS latest_delivery_date
        FROM outbound_delivery_items odi
        LEFT JOIN delivery_node d
          ON odi.deliveryDocument = d.delivery_id
        WHERE odi.referenceSdDocument = ?
    """
    return {"available": True, "data": run_query(sql, (order_id,))}


def is_order_delivered_not_billed(order_id: str):
    if not table_exists("outbound_delivery_items") or not table_exists("billing_document_items"):
        return {"available": False, "message": "Required raw tables are not loaded."}

    sql = """
        SELECT
            CASE
                WHEN COUNT(DISTINCT odi.deliveryDocument) > 0
                     AND COUNT(DISTINCT bdi.billingDocument) = 0
                THEN 'Yes'
                ELSE 'No'
            END AS delivered_not_billed
        FROM outbound_delivery_items odi
        LEFT JOIN billing_document_items bdi
          ON odi.deliveryDocument = bdi.referenceSdDocument
        WHERE odi.referenceSdDocument = ?
    """
    return {"available": True, "data": run_query(sql, (order_id,))}

def get_order_payment_summary(order_id: str):
    if not table_exists("outbound_delivery_items") or not table_exists("billing_document_items"):
        return {"available": False, "message": "Required raw tables are not loaded."}

    sql = """
        SELECT
            COUNT(DISTINCT p.accounting_document) AS payment_count,
            COALESCE(SUM(p.amount_in_transaction_currency), 0) AS total_paid_amount
        FROM outbound_delivery_items odi
        LEFT JOIN billing_document_items bdi
          ON odi.deliveryDocument = bdi.referenceSdDocument
        LEFT JOIN billing_document_node b
          ON bdi.billingDocument = b.billing_document_id
        LEFT JOIN payment_node p
          ON b.accounting_document = p.accounting_document
        WHERE odi.referenceSdDocument = ?
    """
    return {"available": True, "data": run_query(sql, (order_id,))}

def get_order_billing_summary(order_id: str):
    if not table_exists("outbound_delivery_items") or not table_exists("billing_document_items"):
        return {"available": False, "message": "Required raw tables are not loaded."}

    sql = """
        SELECT
            COUNT(DISTINCT b.billing_document_id) AS billing_count,
            COALESCE(SUM(b.total_net_amount), 0) AS total_billed_amount
        FROM outbound_delivery_items odi
        LEFT JOIN billing_document_items bdi
          ON odi.deliveryDocument = bdi.referenceSdDocument
        LEFT JOIN billing_document_node b
          ON bdi.billingDocument = b.billing_document_id
        WHERE odi.referenceSdDocument = ?
    """
    return {"available": True, "data": run_query(sql, (order_id,))}


def is_order_billed_not_paid(order_id: str):
    if not table_exists("outbound_delivery_items") or not table_exists("billing_document_items"):
        return {"available": False, "message": "Required raw tables are not loaded."}

    sql = """
        SELECT
            CASE
                WHEN COUNT(DISTINCT b.billing_document_id) > 0
                     AND COUNT(DISTINCT p.accounting_document) = 0
                THEN 'Yes'
                ELSE 'No'
            END AS billed_not_paid
        FROM outbound_delivery_items odi
        LEFT JOIN billing_document_items bdi
          ON odi.deliveryDocument = bdi.referenceSdDocument
        LEFT JOIN billing_document_node b
          ON bdi.billingDocument = b.billing_document_id
        LEFT JOIN payment_node p
          ON b.accounting_document = p.accounting_document
        WHERE odi.referenceSdDocument = ?
    """
    return {"available": True, "data": run_query(sql, (order_id,))}


def is_order_billed(order_id: str):
    if not table_exists("outbound_delivery_items") or not table_exists("billing_document_items"):
        return {"available": False, "message": "Required raw tables are not loaded."}

    sql = """
        SELECT
            CASE
                WHEN COUNT(DISTINCT bdi.billingDocument) > 0 THEN 'Yes'
                ELSE 'No'
            END AS billed
        FROM outbound_delivery_items odi
        LEFT JOIN billing_document_items bdi
          ON odi.deliveryDocument = bdi.referenceSdDocument
        WHERE odi.referenceSdDocument = ?
    """
    return {"available": True, "data": run_query(sql, (order_id,))}
def is_order_paid(order_id: str):
    if not table_exists("outbound_delivery_items") or not table_exists("billing_document_items"):
        return {"available": False, "message": "Required raw tables are not loaded."}

    sql = """
        SELECT
            CASE
                WHEN COUNT(DISTINCT p.accounting_document) > 0 THEN 'Yes'
                ELSE 'No'
            END AS paid
        FROM outbound_delivery_items odi
        LEFT JOIN billing_document_items bdi
          ON odi.deliveryDocument = bdi.referenceSdDocument
        LEFT JOIN billing_document_node b
          ON bdi.billingDocument = b.billing_document_id
        LEFT JOIN payment_node p
          ON b.accounting_document = p.accounting_document
        WHERE odi.referenceSdDocument = ?
    """
    return {"available": True, "data": run_query(sql, (order_id,))}

def get_order_full_o2c_flow(order_id: str):
    if not table_exists("outbound_delivery_items") or not table_exists("billing_document_items"):
        return {"available": False, "message": "Required raw tables are not loaded."}

    sql = """
        SELECT DISTINCT
            o.sales_order_id,
            o.creation_date AS order_creation_date,
            o.requested_delivery_date,
            o.sold_to_party,
            d.delivery_id,
            d.creation_date AS delivery_creation_date,
            d.overall_goods_movement_status,
            b.billing_document_id,
            b.billing_document_date,
            b.accounting_document,
            p.clearing_accounting_document,
            p.clearing_date,
            p.amount_in_transaction_currency,
            p.transaction_currency
        FROM order_node o
        LEFT JOIN outbound_delivery_items odi
          ON o.sales_order_id = odi.referenceSdDocument
        LEFT JOIN delivery_node d
          ON odi.deliveryDocument = d.delivery_id
        LEFT JOIN billing_document_items bdi
          ON d.delivery_id = bdi.referenceSdDocument
        LEFT JOIN billing_document_node b
          ON bdi.billingDocument = b.billing_document_id
        LEFT JOIN payment_node p
          ON b.accounting_document = p.accounting_document
        WHERE o.sales_order_id = ?
    """
    return {"available": True, "data": run_query(sql, (order_id,))}

def get_order_schedule_lines(order_id: str):
    if not table_exists("sales_order_schedule_lines"):
        return {"available": False, "message": "sales_order_schedule_lines table is not loaded."}

    sql = """
        SELECT *
        FROM sales_order_schedule_lines
        WHERE salesOrder = ?
        ORDER BY salesOrderItem, scheduleLine
    """
    return {"available": True, "data": run_query(sql, (order_id,))}

def get_order_confirmed_delivery_dates(order_id: str):
    if not table_exists("sales_order_schedule_lines"):
        return {"available": False, "message": "sales_order_schedule_lines table is not loaded."}

    sql = """
        SELECT DISTINCT confirmedDeliveryDate
        FROM sales_order_schedule_lines
        WHERE salesOrder = ?
        ORDER BY confirmedDeliveryDate
    """
    return {"available": True, "data": run_query(sql, (order_id,))}

def get_order_total_confirmed_quantity(order_id: str):
    if not table_exists("sales_order_schedule_lines"):
        return {"available": False, "message": "sales_order_schedule_lines table is not loaded."}

    sql = """
        SELECT
            COALESCE(SUM(CAST(confdOrderQtyByMatlAvailCheck AS REAL)), 0) AS total_confirmed_quantity
        FROM sales_order_schedule_lines
        WHERE salesOrder = ?
    """
    return {"available": True, "data": run_query(sql, (order_id,))}

def get_order_schedule_line_count(order_id: str):
    if not table_exists("sales_order_schedule_lines"):
        return {"available": False, "message": "sales_order_schedule_lines table is not loaded."}

    sql = """
        SELECT COUNT(*) AS schedule_line_count
        FROM sales_order_schedule_lines
        WHERE salesOrder = ?
    """
    return {"available": True, "data": run_query(sql, (order_id,))}

def get_order_latest_confirmed_delivery_date(order_id: str):
    if not table_exists("sales_order_schedule_lines"):
        return {"available": False, "message": "sales_order_schedule_lines table is not loaded."}

    sql = """
        SELECT MAX(DATE(confirmedDeliveryDate)) AS latest_confirmed_delivery_date
        FROM sales_order_schedule_lines
        WHERE salesOrder = ?
    """
    return {"available": True, "data": run_query(sql, (order_id,))}

def get_order_earliest_confirmed_delivery_date(order_id: str):
    if not table_exists("sales_order_schedule_lines"):
        return {"available": False, "message": "sales_order_schedule_lines table is not loaded."}

    sql = """
        SELECT MIN(DATE(confirmedDeliveryDate)) AS earliest_confirmed_delivery_date
        FROM sales_order_schedule_lines
        WHERE salesOrder = ?
    """
    return {"available": True, "data": run_query(sql, (order_id,))}

def get_order_schedule_summary(order_id: str):
    if not table_exists("sales_order_schedule_lines"):
        return {"available": False, "message": "sales_order_schedule_lines table is not loaded."}

    sql = """
        SELECT
            COUNT(*) AS schedule_line_count,
            MIN(DATE(confirmedDeliveryDate)) AS earliest_confirmed_delivery_date,
            MAX(DATE(confirmedDeliveryDate)) AS latest_confirmed_delivery_date,
            COALESCE(SUM(CAST(confdOrderQtyByMatlAvailCheck AS REAL)), 0) AS total_confirmed_quantity
        FROM sales_order_schedule_lines
        WHERE salesOrder = ?
    """
    return {"available": True, "data": run_query(sql, (order_id,))}

def get_billing_details(billing_document_id: str):
    sql = """
        SELECT *
        FROM billing_document_node
        WHERE billing_document_id = ?
    """
    return run_query(sql, (billing_document_id,))

def get_billing_customer(billing_document_id: str):
    sql = """
        SELECT c.*
        FROM billing_document_node b
        JOIN customer_node c
          ON b.sold_to_party = c.customer_id
        WHERE b.billing_document_id = ?
    """
    return run_query(sql, (billing_document_id,))

def get_billing_items(billing_document_id: str):
    if not table_exists("billing_document_items"):
        return {"available": False, "message": "billing_document_items table is not loaded."}

    sql = """
        SELECT *
        FROM billing_document_items
        WHERE billingDocument = ?
        ORDER BY billingDocumentItem
    """
    return {"available": True, "data": run_query(sql, (billing_document_id,))}

def get_billing_products(billing_document_id: str):
    if not table_exists("billing_document_items"):
        return {"available": False, "message": "billing_document_items table is not loaded."}

    sql = """
        SELECT
            bdi.material AS product_id,
            COALESCE(p.product_description, '') AS product_description,
            bdi.billingQuantity,
            bdi.billingQuantityUnit,
            bdi.netAmount,
            bdi.referenceSdDocument,
            bdi.referenceSdDocumentItem
        FROM billing_document_items bdi
        LEFT JOIN product_node p
          ON bdi.material = p.product_id
        WHERE bdi.billingDocument = ?
        ORDER BY bdi.billingDocumentItem
    """
    return {"available": True, "data": run_query(sql, (billing_document_id,))}

def get_billing_product_count(billing_document_id: str):
    if not table_exists("billing_document_items"):
        return {"available": False, "message": "billing_document_items table is not loaded."}

    sql = """
        SELECT COUNT(DISTINCT material) AS product_count
        FROM billing_document_items
        WHERE billingDocument = ?
    """
    return {"available": True, "data": run_query(sql, (billing_document_id,))}

def get_billing_total_quantity(billing_document_id: str):
    if not table_exists("billing_document_items"):
        return {"available": False, "message": "billing_document_items table is not loaded."}

    sql = """
        SELECT COALESCE(SUM(CAST(billingQuantity AS REAL)), 0) AS total_billing_quantity
        FROM billing_document_items
        WHERE billingDocument = ?
    """
    return {"available": True, "data": run_query(sql, (billing_document_id,))}

def get_billing_delivery_details(billing_document_id: str):
    if not table_exists("billing_document_items"):
        return {"available": False, "message": "billing_document_items table is not loaded."}

    sql = """
        SELECT DISTINCT d.*
        FROM billing_document_items bdi
        JOIN delivery_node d
          ON bdi.referenceSdDocument = d.delivery_id
        WHERE bdi.billingDocument = ?
        ORDER BY d.creation_date DESC, d.delivery_id DESC
    """
    return {"available": True, "data": run_query(sql, (billing_document_id,))}

def get_billing_delivery_ids(billing_document_id: str):
    if not table_exists("billing_document_items"):
        return {"available": False, "message": "billing_document_items table is not loaded."}

    sql = """
        SELECT DISTINCT d.delivery_id
        FROM billing_document_items bdi
        JOIN delivery_node d
          ON bdi.referenceSdDocument = d.delivery_id
        WHERE bdi.billingDocument = ?
        ORDER BY d.delivery_id
    """
    return {"available": True, "data": run_query(sql, (billing_document_id,))}

def get_billing_order_details(billing_document_id: str):
    if not table_exists("billing_document_items") or not table_exists("outbound_delivery_items"):
        return {"available": False, "message": "Required raw tables are not loaded."}

    sql = """
        SELECT DISTINCT o.*
        FROM billing_document_items bdi
        JOIN outbound_delivery_items odi
          ON bdi.referenceSdDocument = odi.deliveryDocument
        JOIN order_node o
          ON odi.referenceSdDocument = o.sales_order_id
        WHERE bdi.billingDocument = ?
        ORDER BY o.creation_date DESC, o.sales_order_id DESC
    """
    return {"available": True, "data": run_query(sql, (billing_document_id,))}

def get_billing_order_ids(billing_document_id: str):
    if not table_exists("billing_document_items") or not table_exists("outbound_delivery_items"):
        return {"available": False, "message": "Required raw tables are not loaded."}

    sql = """
        SELECT DISTINCT o.sales_order_id
        FROM billing_document_items bdi
        JOIN outbound_delivery_items odi
          ON bdi.referenceSdDocument = odi.deliveryDocument
        JOIN order_node o
          ON odi.referenceSdDocument = o.sales_order_id
        WHERE bdi.billingDocument = ?
        ORDER BY o.sales_order_id
    """
    return {"available": True, "data": run_query(sql, (billing_document_id,))}

def get_billing_payment_details(billing_document_id: str):
    sql = """
        SELECT p.*
        FROM billing_document_node b
        JOIN payment_node p
          ON b.accounting_document = p.accounting_document
        WHERE b.billing_document_id = ?
        ORDER BY p.posting_date DESC, p.accounting_document DESC
    """
    return run_query(sql, (billing_document_id,))

def get_billing_payment_ids(billing_document_id: str):
    sql = """
        SELECT DISTINCT p.accounting_document
        FROM billing_document_node b
        JOIN payment_node p
          ON b.accounting_document = p.accounting_document
        WHERE b.billing_document_id = ?
        ORDER BY p.accounting_document
    """
    return run_query(sql, (billing_document_id,))

def get_billing_status_summary(billing_document_id: str):
    sql = """
        SELECT
            billing_document_id,
            billing_document_type,
            billing_document_date,
            billing_document_is_cancelled,
            total_net_amount,
            transaction_currency,
            accounting_document
        FROM billing_document_node
        WHERE billing_document_id = ?
    """
    return run_query(sql, (billing_document_id,))
def is_billing_cancelled(billing_document_id: str):
    sql = """
        SELECT
            billing_document_id,
            CASE
                WHEN billing_document_is_cancelled = 1 THEN 'Yes'
                ELSE 'No'
            END AS cancelled
        FROM billing_document_node
        WHERE billing_document_id = ?
    """
    return run_query(sql, (billing_document_id,))

def is_billing_paid(billing_document_id: str):
    sql = """
        SELECT
            CASE
                WHEN COUNT(DISTINCT p.accounting_document) > 0 THEN 'Yes'
                ELSE 'No'
            END AS paid
        FROM billing_document_node b
        LEFT JOIN payment_node p
          ON b.accounting_document = p.accounting_document
        WHERE b.billing_document_id = ?
    """
    return run_query(sql, (billing_document_id,))

def get_billing_summary(billing_document_id: str):
    sql = """
        SELECT
            b.billing_document_id,
            b.total_net_amount,
            b.transaction_currency,
            b.billing_document_is_cancelled,
            COUNT(DISTINCT p.accounting_document) AS payment_count
        FROM billing_document_node b
        LEFT JOIN payment_node p
          ON b.accounting_document = p.accounting_document
        WHERE b.billing_document_id = ?
        GROUP BY
            b.billing_document_id,
            b.total_net_amount,
            b.transaction_currency,
            b.billing_document_is_cancelled
    """
    return run_query(sql, (billing_document_id,))

def get_billing_full_flow(billing_document_id: str):
    if not table_exists("billing_document_items") or not table_exists("outbound_delivery_items"):
        return {"available": False, "message": "Required raw tables are not loaded."}

    sql = """
        SELECT DISTINCT
            b.billing_document_id,
            b.billing_document_date,
            b.sold_to_party,
            d.delivery_id,
            d.creation_date AS delivery_creation_date,
            o.sales_order_id,
            o.creation_date AS order_creation_date,
            b.accounting_document,
            p.clearing_accounting_document,
            p.clearing_date,
            p.amount_in_transaction_currency,
            p.transaction_currency
        FROM billing_document_node b
        LEFT JOIN billing_document_items bdi
          ON b.billing_document_id = bdi.billingDocument
        LEFT JOIN delivery_node d
          ON bdi.referenceSdDocument = d.delivery_id
        LEFT JOIN outbound_delivery_items odi
          ON d.delivery_id = odi.deliveryDocument
        LEFT JOIN order_node o
          ON odi.referenceSdDocument = o.sales_order_id
        LEFT JOIN payment_node p
          ON b.accounting_document = p.accounting_document
        WHERE b.billing_document_id = ?
    """
    return {"available": True, "data": run_query(sql, (billing_document_id,))}

