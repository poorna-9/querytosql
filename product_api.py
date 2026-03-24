from services import run_query, table_exists

def get_product_details(product_id: str):
    sql = "SELECT * FROM product_node WHERE product_id = ?"
    return run_query(sql, (product_id,))


def get_product_orders(product_id: str):
    if not table_exists("sales_order_items"):
        return {"available": False, "message": "sales_order_items table is not loaded."}

    sql = """
        SELECT DISTINCT o.*
        FROM sales_order_items soi
        JOIN order_node o
          ON soi.salesOrder = o.sales_order_id
        WHERE soi.material = ?
        ORDER BY o.creation_date DESC, o.sales_order_id DESC
    """
    return {"available": True, "data": run_query(sql, (product_id,))}


def get_product_order_ids(product_id: str):
    if not table_exists("sales_order_items"):
        return {"available": False, "message": "sales_order_items table is not loaded."}

    sql = """
        SELECT DISTINCT o.sales_order_id
        FROM sales_order_items soi
        JOIN order_node o
          ON soi.salesOrder = o.sales_order_id
        WHERE soi.material = ?
        ORDER BY o.sales_order_id
    """
    return {"available": True, "data": run_query(sql, (product_id,))}


def get_product_customers(product_id: str):
    if not table_exists("sales_order_items"):
        return {"available": False, "message": "sales_order_items table is not loaded."}

    sql = """
        SELECT DISTINCT c.*
        FROM sales_order_items soi
        JOIN order_node o
          ON soi.salesOrder = o.sales_order_id
        JOIN customer_node c
          ON o.sold_to_party = c.customer_id
        WHERE soi.material = ?
        ORDER BY c.customer_id
    """
    return {"available": True, "data": run_query(sql, (product_id,))}


def get_product_customer_ids(product_id: str):
    if not table_exists("sales_order_items"):
        return {"available": False, "message": "sales_order_items table is not loaded."}

    sql = """
        SELECT DISTINCT c.customer_id
        FROM sales_order_items soi
        JOIN order_node o
          ON soi.salesOrder = o.sales_order_id
        JOIN customer_node c
          ON o.sold_to_party = c.customer_id
        WHERE soi.material = ?
        ORDER BY c.customer_id
    """
    return {"available": True, "data": run_query(sql, (product_id,))}


def get_product_billing_details(product_id: str):
    if not table_exists("billing_document_items"):
        return {"available": False, "message": "billing_document_items table is not loaded."}

    sql = """
        SELECT DISTINCT b.*
        FROM billing_document_items bdi
        JOIN billing_document_node b
          ON bdi.billingDocument = b.billing_document_id
        WHERE bdi.material = ?
        ORDER BY b.billing_document_date DESC, b.billing_document_id DESC
    """
    return {"available": True, "data": run_query(sql, (product_id,))}


def get_product_billing_ids(product_id: str):
    if not table_exists("billing_document_items"):
        return {"available": False, "message": "billing_document_items table is not loaded."}

    sql = """
        SELECT DISTINCT b.billing_document_id
        FROM billing_document_items bdi
        JOIN billing_document_node b
          ON bdi.billingDocument = b.billing_document_id
        WHERE bdi.material = ?
        ORDER BY b.billing_document_id
    """
    return {"available": True, "data": run_query(sql, (product_id,))}


def get_product_total_order_quantity(product_id: str):
    if not table_exists("sales_order_items"):
        return {"available": False, "message": "sales_order_items table is not loaded."}

    sql = """
        SELECT COALESCE(SUM(CAST(requestedQuantity AS REAL)), 0) AS total_order_quantity
        FROM sales_order_items
        WHERE material = ?
    """
    return {"available": True, "data": run_query(sql, (product_id,))}

def get_product_total_billed_quantity(product_id: str):
    if not table_exists("billing_document_items"):
        return {"available": False, "message": "billing_document_items table is not loaded."}

    sql = """
        SELECT COALESCE(SUM(CAST(billingQuantity AS REAL)), 0) AS total_billed_quantity
        FROM billing_document_items
        WHERE material = ?
    """
    return {"available": True, "data": run_query(sql, (product_id,))}

def get_product_order_count(product_id: str):
    if not table_exists("sales_order_items"):
        return {"available": False, "message": "sales_order_items table is not loaded."}

    sql = """
        SELECT COUNT(DISTINCT salesOrder) AS order_count
        FROM sales_order_items
        WHERE material = ?
    """
    return {"available": True, "data": run_query(sql, (product_id,))}

def get_product_billing_count(product_id: str):
    if not table_exists("billing_document_items"):
        return {"available": False, "message": "billing_document_items table is not loaded."}

    sql = """
        SELECT COUNT(DISTINCT billingDocument) AS billing_count
        FROM billing_document_items
        WHERE material = ?
    """
    return {"available": True, "data": run_query(sql, (product_id,))}

def get_product_summary(product_id: str):
    product = get_product_details(product_id)
    if not product:
        return {"found": False, "message": f"No product found for ID {product_id}"}

    return {
        "found": True,
        "product": product,
        "order_count": get_product_order_count(product_id),
        "billing_count": get_product_billing_count(product_id),
        "total_order_quantity": get_product_total_order_quantity(product_id),
        "total_billed_quantity": get_product_total_billed_quantity(product_id),
    }
