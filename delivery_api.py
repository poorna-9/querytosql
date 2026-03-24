from services import run_query, table_exists

def get_delivery_details(delivery_id: str):
    sql = "SELECT * FROM delivery_node WHERE delivery_id = ?"
    return run_query(sql, (delivery_id,))


def get_delivery_items(delivery_id: str):
    if not table_exists("outbound_delivery_items"):
        return {"available": False, "message": "outbound_delivery_items table is not loaded."}

    sql = """
        SELECT *
        FROM outbound_delivery_items
        WHERE deliveryDocument = ?
        ORDER BY deliveryDocumentItem
    """
    return {"available": True, "data": run_query(sql, (delivery_id,))}


def get_delivery_order_details(delivery_id: str):
    if not table_exists("outbound_delivery_items"):
        return {"available": False, "message": "outbound_delivery_items table is not loaded."}

    sql = """
        SELECT DISTINCT o.*
        FROM outbound_delivery_items odi
        JOIN order_node o
          ON odi.referenceSdDocument = o.sales_order_id
        WHERE odi.deliveryDocument = ?
        ORDER BY o.creation_date DESC, o.sales_order_id DESC
    """
    return {"available": True, "data": run_query(sql, (delivery_id,))}


def get_delivery_order_ids(delivery_id: str):
    if not table_exists("outbound_delivery_items"):
        return {"available": False, "message": "outbound_delivery_items table is not loaded."}

    sql = """
        SELECT DISTINCT o.sales_order_id
        FROM outbound_delivery_items odi
        JOIN order_node o
          ON odi.referenceSdDocument = o.sales_order_id
        WHERE odi.deliveryDocument = ?
        ORDER BY o.sales_order_id
    """
    return {"available": True, "data": run_query(sql, (delivery_id,))}


def get_delivery_billing_details(delivery_id: str):
    if not table_exists("billing_document_items"):
        return {"available": False, "message": "billing_document_items table is not loaded."}

    sql = """
        SELECT DISTINCT b.*
        FROM billing_document_items bdi
        JOIN billing_document_node b
          ON bdi.billingDocument = b.billing_document_id
        WHERE bdi.referenceSdDocument = ?
        ORDER BY b.billing_document_date DESC, b.billing_document_id DESC
    """
    return {"available": True, "data": run_query(sql, (delivery_id,))}


def get_delivery_billing_ids(delivery_id: str):
    if not table_exists("billing_document_items"):
        return {"available": False, "message": "billing_document_items table is not loaded."}

    sql = """
        SELECT DISTINCT b.billing_document_id
        FROM billing_document_items bdi
        JOIN billing_document_node b
          ON bdi.billingDocument = b.billing_document_id
        WHERE bdi.referenceSdDocument = ?
        ORDER BY b.billing_document_id
    """
    return {"available": True, "data": run_query(sql, (delivery_id,))}


def get_delivery_customer(delivery_id: str):
    if not table_exists("outbound_delivery_items"):
        return {"available": False, "message": "outbound_delivery_items table is not loaded."}

    sql = """
        SELECT DISTINCT c.*
        FROM outbound_delivery_items odi
        JOIN order_node o
          ON odi.referenceSdDocument = o.sales_order_id
        JOIN customer_node c
          ON o.sold_to_party = c.customer_id
        WHERE odi.deliveryDocument = ?
    """
    return {"available": True, "data": run_query(sql, (delivery_id,))}


def get_delivery_products(delivery_id: str):
    if not table_exists("outbound_delivery_items") or not table_exists("sales_order_items"):
        return {"available": False, "message": "Required raw tables are not loaded."}

    sql = """
        SELECT DISTINCT
            soi.material AS product_id,
            COALESCE(p.product_description, '') AS product_description,
            soi.requestedQuantity,
            soi.requestedQuantityUnit,
            odi.deliveryDocumentItem
        FROM outbound_delivery_items odi
        JOIN sales_order_items soi
          ON odi.referenceSdDocument = soi.salesOrder
         AND ltrim(odi.referenceSdDocumentItem, '0') = ltrim(soi.salesOrderItem, '0')
        LEFT JOIN product_node p
          ON soi.material = p.product_id
        WHERE odi.deliveryDocument = ?
        ORDER BY odi.deliveryDocumentItem
    """
    return {"available": True, "data": run_query(sql, (delivery_id,))}


def get_delivery_status_summary(delivery_id: str):
    sql = """
        SELECT
            delivery_id,
            creation_date,
            actual_goods_movement_date,
            shipping_point,
            header_incompletion_status,
            overall_goods_movement_status,
            overall_picking_status,
            overall_proof_of_delivery_status
        FROM delivery_node
        WHERE delivery_id = ?
    """
    return run_query(sql, (delivery_id,))


def get_delivery_quantity_summary(delivery_id: str):
    if not table_exists("outbound_delivery_items"):
        return {"available": False, "message": "outbound_delivery_items table is not loaded."}

    sql = """
        SELECT
            COUNT(*) AS item_count,
            COALESCE(SUM(CAST(actualDeliveryQuantity AS REAL)), 0) AS total_actual_delivery_quantity
        FROM outbound_delivery_items
        WHERE deliveryDocument = ?
    """
    return {"available": True, "data": run_query(sql, (delivery_id,))}


def get_delivery_payment_details(delivery_id: str):
    if not table_exists("billing_document_items"):
        return {"available": False, "message": "billing_document_items table is not loaded."}

    sql = """
        SELECT DISTINCT p.*
        FROM billing_document_items bdi
        JOIN billing_document_node b
          ON bdi.billingDocument = b.billing_document_id
        JOIN payment_node p
          ON b.accounting_document = p.accounting_document
        WHERE bdi.referenceSdDocument = ?
        ORDER BY p.posting_date DESC, p.accounting_document DESC
    """
    return {"available": True, "data": run_query(sql, (delivery_id,))}


def get_delivery_full_flow(delivery_id: str):
    if not table_exists("outbound_delivery_items") or not table_exists("billing_document_items"):
        return {"available": False, "message": "Required raw tables are not loaded."}

    sql = """
        SELECT DISTINCT
            d.delivery_id,
            d.creation_date AS delivery_creation_date,
            o.sales_order_id,
            o.creation_date AS order_creation_date,
            b.billing_document_id,
            b.billing_document_date,
            b.accounting_document,
            p.clearing_accounting_document,
            p.clearing_date,
            p.amount_in_transaction_currency,
            p.transaction_currency
        FROM delivery_node d
        LEFT JOIN outbound_delivery_items odi
          ON d.delivery_id = odi.deliveryDocument
        LEFT JOIN order_node o
          ON odi.referenceSdDocument = o.sales_order_id
        LEFT JOIN billing_document_items bdi
          ON d.delivery_id = bdi.referenceSdDocument
        LEFT JOIN billing_document_node b
          ON bdi.billingDocument = b.billing_document_id
        LEFT JOIN payment_node p
          ON b.accounting_document = p.accounting_document
        WHERE d.delivery_id = ?
    """
    return {"available": True, "data": run_query(sql, (delivery_id,))}
