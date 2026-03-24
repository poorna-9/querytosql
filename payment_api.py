from services import run_query, table_exists

def get_payment_details(accounting_document_id: str):
    sql = """
        SELECT *
        FROM payment_node
        WHERE accounting_document = ?
        ORDER BY accounting_document_item
    """
    return run_query(sql, (accounting_document_id,))


def get_payment_customer(accounting_document_id: str):
    sql = """
        SELECT DISTINCT c.*
        FROM payment_node p
        JOIN customer_node c
          ON p.customer_id = c.customer_id
        WHERE p.accounting_document = ?
    """
    return run_query(sql, (accounting_document_id,))


def get_payment_billing_details(accounting_document_id: str):
    sql = """
        SELECT DISTINCT b.*
        FROM payment_node p
        JOIN billing_document_node b
          ON p.accounting_document = b.accounting_document
        WHERE p.accounting_document = ?
    """
    return run_query(sql, (accounting_document_id,))


def get_payment_billing_ids(accounting_document_id: str):
    sql = """
        SELECT DISTINCT b.billing_document_id
        FROM payment_node p
        JOIN billing_document_node b
          ON p.accounting_document = b.accounting_document
        WHERE p.accounting_document = ?
        ORDER BY b.billing_document_id
    """
    return run_query(sql, (accounting_document_id,))


def get_payment_order_details(accounting_document_id: str):
    if not table_exists("billing_document_items") or not table_exists("outbound_delivery_items"):
        return {"available": False, "message": "Required raw tables are not loaded."}

    sql = """
        SELECT DISTINCT o.*
        FROM payment_node p
        JOIN billing_document_node b
          ON p.accounting_document = b.accounting_document
        JOIN billing_document_items bdi
          ON b.billing_document_id = bdi.billingDocument
        JOIN outbound_delivery_items odi
          ON bdi.referenceSdDocument = odi.deliveryDocument
        JOIN order_node o
          ON odi.referenceSdDocument = o.sales_order_id
        WHERE p.accounting_document = ?
        ORDER BY o.creation_date DESC, o.sales_order_id DESC
    """
    return {"available": True, "data": run_query(sql, (accounting_document_id,))}


def get_payment_order_ids(accounting_document_id: str):
    if not table_exists("billing_document_items") or not table_exists("outbound_delivery_items"):
        return {"available": False, "message": "Required raw tables are not loaded."}

    sql = """
        SELECT DISTINCT o.sales_order_id
        FROM payment_node p
        JOIN billing_document_node b
          ON p.accounting_document = b.accounting_document
        JOIN billing_document_items bdi
          ON b.billing_document_id = bdi.billingDocument
        JOIN outbound_delivery_items odi
          ON bdi.referenceSdDocument = odi.deliveryDocument
        JOIN order_node o
          ON odi.referenceSdDocument = o.sales_order_id
        WHERE p.accounting_document = ?
        ORDER BY o.sales_order_id
    """
    return {"available": True, "data": run_query(sql, (accounting_document_id,))}


def get_payment_delivery_details(accounting_document_id: str):
    if not table_exists("billing_document_items"):
        return {"available": False, "message": "billing_document_items table is not loaded."}

    sql = """
        SELECT DISTINCT d.*
        FROM payment_node p
        JOIN billing_document_node b
          ON p.accounting_document = b.accounting_document
        JOIN billing_document_items bdi
          ON b.billing_document_id = bdi.billingDocument
        JOIN delivery_node d
          ON bdi.referenceSdDocument = d.delivery_id
        WHERE p.accounting_document = ?
        ORDER BY d.creation_date DESC, d.delivery_id DESC
    """
    return {"available": True, "data": run_query(sql, (accounting_document_id,))}


def get_payment_summary(accounting_document_id: str):
    sql = """
        SELECT
            accounting_document,
            COUNT(*) AS item_count,
            COALESCE(SUM(amount_in_transaction_currency), 0) AS total_amount,
            MAX(clearing_date) AS latest_clearing_date,
            MAX(posting_date) AS latest_posting_date
        FROM payment_node
        WHERE accounting_document = ?
        GROUP BY accounting_document
    """
    return run_query(sql, (accounting_document_id,))


def get_payment_full_flow(accounting_document_id: str):
    if not table_exists("billing_document_items") or not table_exists("outbound_delivery_items"):
        return {"available": False, "message": "Required raw tables are not loaded."}

    sql = """
        SELECT DISTINCT
            p.accounting_document,
            p.accounting_document_item,
            p.customer_id,
            p.clearing_accounting_document,
            p.clearing_date,
            p.amount_in_transaction_currency,
            p.transaction_currency,
            b.billing_document_id,
            b.billing_document_date,
            d.delivery_id,
            o.sales_order_id
        FROM payment_node p
        LEFT JOIN billing_document_node b
          ON p.accounting_document = b.accounting_document
        LEFT JOIN billing_document_items bdi
          ON b.billing_document_id = bdi.billingDocument
        LEFT JOIN delivery_node d
          ON bdi.referenceSdDocument = d.delivery_id
        LEFT JOIN outbound_delivery_items odi
          ON d.delivery_id = odi.deliveryDocument
        LEFT JOIN order_node o
          ON odi.referenceSdDocument = o.sales_order_id
        WHERE p.accounting_document = ?
    """
    return {"available": True, "data": run_query(sql, (accounting_document_id,))}
