from services import run_query, table_exists

def make_node(node_type: str, node_id: str, label: str, data=None):
    return {
        "id": f"{node_type}:{node_id}",
        "type": node_type,
        "label": label,
        "data": data or {}
    }


def make_edge(source_type: str, source_id: str, target_type: str, target_id: str, relation: str):
    return {
        "source": f"{source_type}:{source_id}",
        "target": f"{target_type}:{target_id}",
        "relation": relation
    }


def get_order_graph(order_id: str):
    if not table_exists("outbound_delivery_items") or not table_exists("billing_document_items"):
        return {"available": False, "message": "Required raw tables are not loaded."}

    sql = """
        SELECT DISTINCT
            o.sales_order_id,
            o.sold_to_party,
            c.customer_id,
            d.delivery_id,
            b.billing_document_id,
            b.accounting_document,
            p.accounting_document AS payment_accounting_document
        FROM order_node o
        LEFT JOIN customer_node c
          ON o.sold_to_party = c.customer_id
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
    rows = run_query(sql, (order_id,))

    if not rows:
        return {"found": False, "message": f"No graph found for order {order_id}"}

    nodes = []
    edges = []
    node_ids = set()
    edge_keys = set()

    for row in rows:
        if row["customer_id"]:
            nid = f"customer:{row['customer_id']}"
            if nid not in node_ids:
                nodes.append(make_node("customer", row["customer_id"], row["customer_id"]))
                node_ids.add(nid)

        if row["sales_order_id"]:
            nid = f"order:{row['sales_order_id']}"
            if nid not in node_ids:
                nodes.append(make_node("order", row["sales_order_id"], row["sales_order_id"]))
                node_ids.add(nid)

        if row["delivery_id"]:
            nid = f"delivery:{row['delivery_id']}"
            if nid not in node_ids:
                nodes.append(make_node("delivery", row["delivery_id"], row["delivery_id"]))
                node_ids.add(nid)

        if row["billing_document_id"]:
            nid = f"billing:{row['billing_document_id']}"
            if nid not in node_ids:
                nodes.append(make_node("billing", row["billing_document_id"], row["billing_document_id"]))
                node_ids.add(nid)

        if row["payment_accounting_document"]:
            nid = f"payment:{row['payment_accounting_document']}"
            if nid not in node_ids:
                nodes.append(make_node("payment", row["payment_accounting_document"], row["payment_accounting_document"]))
                node_ids.add(nid)

        if row["customer_id"] and row["sales_order_id"]:
            key = ("customer", row["customer_id"], "order", row["sales_order_id"], "PLACED")
            if key not in edge_keys:
                edges.append(make_edge("customer", row["customer_id"], "order", row["sales_order_id"], "PLACED"))
                edge_keys.add(key)

        if row["sales_order_id"] and row["delivery_id"]:
            key = ("order", row["sales_order_id"], "delivery", row["delivery_id"], "FULFILLED_BY")
            if key not in edge_keys:
                edges.append(make_edge("order", row["sales_order_id"], "delivery", row["delivery_id"], "FULFILLED_BY"))
                edge_keys.add(key)

        if row["delivery_id"] and row["billing_document_id"]:
            key = ("delivery", row["delivery_id"], "billing", row["billing_document_id"], "BILLED_BY")
            if key not in edge_keys:
                edges.append(make_edge("delivery", row["delivery_id"], "billing", row["billing_document_id"], "BILLED_BY"))
                edge_keys.add(key)

        if row["billing_document_id"] and row["payment_accounting_document"]:
            key = ("billing", row["billing_document_id"], "payment", row["payment_accounting_document"], "SETTLED_IN")
            if key not in edge_keys:
                edges.append(make_edge("billing", row["billing_document_id"], "payment", row["payment_accounting_document"], "SETTLED_IN"))
                edge_keys.add(key)

    return {
        "found": True,
        "start_node": {"type": "order", "id": order_id},
        "nodes": nodes,
        "edges": edges
    }


def get_customer_graph(customer_id: str):
    if not table_exists("outbound_delivery_items") or not table_exists("billing_document_items"):
        return {"available": False, "message": "Required raw tables are not loaded."}

    sql = """
        SELECT DISTINCT
            c.customer_id,
            o.sales_order_id,
            d.delivery_id,
            b.billing_document_id,
            p.accounting_document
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
    """
    rows = run_query(sql, (customer_id,))

    if not rows:
        return {"found": False, "message": f"No graph found for customer {customer_id}"}

    nodes = []
    edges = []
    node_ids = set()
    edge_keys = set()

    customer_node_id = f"customer:{customer_id}"
    nodes.append(make_node("customer", customer_id, customer_id))
    node_ids.add(customer_node_id)

    for row in rows:
        order_id = row["sales_order_id"]
        delivery_id = row["delivery_id"]
        billing_id = row["billing_document_id"]
        payment_id = row["accounting_document"]

        if order_id:
            nid = f"order:{order_id}"
            if nid not in node_ids:
                nodes.append(make_node("order", order_id, order_id))
                node_ids.add(nid)
            key = ("customer", customer_id, "order", order_id, "PLACED")
            if key not in edge_keys:
                edges.append(make_edge("customer", customer_id, "order", order_id, "PLACED"))
                edge_keys.add(key)

        if delivery_id:
            nid = f"delivery:{delivery_id}"
            if nid not in node_ids:
                nodes.append(make_node("delivery", delivery_id, delivery_id))
                node_ids.add(nid)
            if order_id:
                key = ("order", order_id, "delivery", delivery_id, "FULFILLED_BY")
                if key not in edge_keys:
                    edges.append(make_edge("order", order_id, "delivery", delivery_id, "FULFILLED_BY"))
                    edge_keys.add(key)

        if billing_id:
            nid = f"billing:{billing_id}"
            if nid not in node_ids:
                nodes.append(make_node("billing", billing_id, billing_id))
                node_ids.add(nid)
            if delivery_id:
                key = ("delivery", delivery_id, "billing", billing_id, "BILLED_BY")
                if key not in edge_keys:
                    edges.append(make_edge("delivery", delivery_id, "billing", billing_id, "BILLED_BY"))
                    edge_keys.add(key)

        if payment_id:
            nid = f"payment:{payment_id}"
            if nid not in node_ids:
                nodes.append(make_node("payment", payment_id, payment_id))
                node_ids.add(nid)
            if billing_id:
                key = ("billing", billing_id, "payment", payment_id, "SETTLED_IN")
                if key not in edge_keys:
                    edges.append(make_edge("billing", billing_id, "payment", payment_id, "SETTLED_IN"))
                    edge_keys.add(key)

    return {
        "found": True,
        "start_node": {"type": "customer", "id": customer_id},
        "nodes": nodes,
        "edges": edges
    }


def get_delivery_graph(delivery_id: str):
    if not table_exists("outbound_delivery_items") or not table_exists("billing_document_items"):
        return {"available": False, "message": "Required raw tables are not loaded."}

    sql = """
        SELECT DISTINCT
            d.delivery_id,
            o.sales_order_id,
            c.customer_id,
            b.billing_document_id,
            p.accounting_document
        FROM delivery_node d
        LEFT JOIN outbound_delivery_items odi
          ON d.delivery_id = odi.deliveryDocument
        LEFT JOIN order_node o
          ON odi.referenceSdDocument = o.sales_order_id
        LEFT JOIN customer_node c
          ON o.sold_to_party = c.customer_id
        LEFT JOIN billing_document_items bdi
          ON d.delivery_id = bdi.referenceSdDocument
        LEFT JOIN billing_document_node b
          ON bdi.billingDocument = b.billing_document_id
        LEFT JOIN payment_node p
          ON b.accounting_document = p.accounting_document
        WHERE d.delivery_id = ?
    """
    rows = run_query(sql, (delivery_id,))

    if not rows:
        return {"found": False, "message": f"No graph found for delivery {delivery_id}"}

    nodes = []
    edges = []
    node_ids = set()
    edge_keys = set()

    for row in rows:
        for node_type, key_name in [
            ("delivery", "delivery_id"),
            ("order", "sales_order_id"),
            ("customer", "customer_id"),
            ("billing", "billing_document_id"),
            ("payment", "accounting_document"),
        ]:
            value = row[key_name]
            if value:
                nid = f"{node_type}:{value}"
                if nid not in node_ids:
                    nodes.append(make_node(node_type, value, value))
                    node_ids.add(nid)

        if row["customer_id"] and row["sales_order_id"]:
            key = ("customer", row["customer_id"], "order", row["sales_order_id"], "PLACED")
            if key not in edge_keys:
                edges.append(make_edge("customer", row["customer_id"], "order", row["sales_order_id"], "PLACED"))
                edge_keys.add(key)

        if row["sales_order_id"] and row["delivery_id"]:
            key = ("order", row["sales_order_id"], "delivery", row["delivery_id"], "FULFILLED_BY")
            if key not in edge_keys:
                edges.append(make_edge("order", row["sales_order_id"], "delivery", row["delivery_id"], "FULFILLED_BY"))
                edge_keys.add(key)

        if row["delivery_id"] and row["billing_document_id"]:
            key = ("delivery", row["delivery_id"], "billing", row["billing_document_id"], "BILLED_BY")
            if key not in edge_keys:
                edges.append(make_edge("delivery", row["delivery_id"], "billing", row["billing_document_id"], "BILLED_BY"))
                edge_keys.add(key)

        if row["billing_document_id"] and row["accounting_document"]:
            key = ("billing", row["billing_document_id"], "payment", row["accounting_document"], "SETTLED_IN")
            if key not in edge_keys:
                edges.append(make_edge("billing", row["billing_document_id"], "payment", row["accounting_document"], "SETTLED_IN"))
                edge_keys.add(key)

    return {
        "found": True,
        "start_node": {"type": "delivery", "id": delivery_id},
        "nodes": nodes,
        "edges": edges
    }


def get_billing_graph(billing_document_id: str):
    if not table_exists("billing_document_items") or not table_exists("outbound_delivery_items"):
        return {"available": False, "message": "Required raw tables are not loaded."}

    sql = """
        SELECT DISTINCT
            b.billing_document_id,
            c.customer_id,
            d.delivery_id,
            o.sales_order_id,
            p.accounting_document
        FROM billing_document_node b
        LEFT JOIN customer_node c
          ON b.sold_to_party = c.customer_id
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
    rows = run_query(sql, (billing_document_id,))

    if not rows:
        return {"found": False, "message": f"No graph found for billing document {billing_document_id}"}

    nodes = []
    edges = []
    node_ids = set()
    edge_keys = set()

    for row in rows:
        for node_type, key_name in [
            ("billing", "billing_document_id"),
            ("customer", "customer_id"),
            ("delivery", "delivery_id"),
            ("order", "sales_order_id"),
            ("payment", "accounting_document"),
        ]:
            value = row[key_name]
            if value:
                nid = f"{node_type}:{value}"
                if nid not in node_ids:
                    nodes.append(make_node(node_type, value, value))
                    node_ids.add(nid)

        if row["customer_id"] and row["sales_order_id"]:
            key = ("customer", row["customer_id"], "order", row["sales_order_id"], "PLACED")
            if key not in edge_keys:
                edges.append(make_edge("customer", row["customer_id"], "order", row["sales_order_id"], "PLACED"))
                edge_keys.add(key)

        if row["sales_order_id"] and row["delivery_id"]:
            key = ("order", row["sales_order_id"], "delivery", row["delivery_id"], "FULFILLED_BY")
            if key not in edge_keys:
                edges.append(make_edge("order", row["sales_order_id"], "delivery", row["delivery_id"], "FULFILLED_BY"))
                edge_keys.add(key)

        if row["delivery_id"] and row["billing_document_id"]:
            key = ("delivery", row["delivery_id"], "billing", row["billing_document_id"], "BILLED_BY")
            if key not in edge_keys:
                edges.append(make_edge("delivery", row["delivery_id"], "billing", row["billing_document_id"], "BILLED_BY"))
                edge_keys.add(key)

        if row["billing_document_id"] and row["accounting_document"]:
            key = ("billing", row["billing_document_id"], "payment", row["accounting_document"], "SETTLED_IN")
            if key not in edge_keys:
                edges.append(make_edge("billing", row["billing_document_id"], "payment", row["accounting_document"], "SETTLED_IN"))
                edge_keys.add(key)

    return {
        "found": True,
        "start_node": {"type": "billing", "id": billing_document_id},
        "nodes": nodes,
        "edges": edges
    }


def get_payment_graph(accounting_document_id: str):
    if not table_exists("billing_document_items") or not table_exists("outbound_delivery_items"):
        return {"available": False, "message": "Required raw tables are not loaded."}

    sql = """
        SELECT DISTINCT
            p.accounting_document,
            c.customer_id,
            b.billing_document_id,
            d.delivery_id,
            o.sales_order_id
        FROM payment_node p
        LEFT JOIN customer_node c
          ON p.customer_id = c.customer_id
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
    rows = run_query(sql, (accounting_document_id,))

    if not rows:
        return {"found": False, "message": f"No graph found for payment {accounting_document_id}"}

    nodes = []
    edges = []
    node_ids = set()
    edge_keys = set()

    for row in rows:
        for node_type, key_name in [
            ("payment", "accounting_document"),
            ("customer", "customer_id"),
            ("billing", "billing_document_id"),
            ("delivery", "delivery_id"),
            ("order", "sales_order_id"),
        ]:
            value = row[key_name]
            if value:
                nid = f"{node_type}:{value}"
                if nid not in node_ids:
                    nodes.append(make_node(node_type, value, value))
                    node_ids.add(nid)

        if row["customer_id"] and row["sales_order_id"]:
            key = ("customer", row["customer_id"], "order", row["sales_order_id"], "PLACED")
            if key not in edge_keys:
                edges.append(make_edge("customer", row["customer_id"], "order", row["sales_order_id"], "PLACED"))
                edge_keys.add(key)

        if row["sales_order_id"] and row["delivery_id"]:
            key = ("order", row["sales_order_id"], "delivery", row["delivery_id"], "FULFILLED_BY")
            if key not in edge_keys:
                edges.append(make_edge("order", row["sales_order_id"], "delivery", row["delivery_id"], "FULFILLED_BY"))
                edge_keys.add(key)

        if row["delivery_id"] and row["billing_document_id"]:
            key = ("delivery", row["delivery_id"], "billing", row["billing_document_id"], "BILLED_BY")
            if key not in edge_keys:
                edges.append(make_edge("delivery", row["delivery_id"], "billing", row["billing_document_id"], "BILLED_BY"))
                edge_keys.add(key)

        if row["billing_document_id"] and row["accounting_document"]:
            key = ("billing", row["billing_document_id"], "payment", row["accounting_document"], "SETTLED_IN")
            if key not in edge_keys:
                edges.append(make_edge("billing", row["billing_document_id"], "payment", row["accounting_document"], "SETTLED_IN"))
                edge_keys.add(key)

    return {
        "found": True,
        "start_node": {"type": "payment", "id": accounting_document_id},
        "nodes": nodes,
        "edges": edges
    }


def get_product_graph(product_id: str):
    if not table_exists("sales_order_items") or not table_exists("billing_document_items"):
        return {"available": False, "message": "Required raw tables are not loaded."}

    sql = """
        SELECT DISTINCT
            p.product_id,
            o.sales_order_id,
            c.customer_id,
            b.billing_document_id
        FROM product_node p
        LEFT JOIN sales_order_items soi
          ON p.product_id = soi.material
        LEFT JOIN order_node o
          ON soi.salesOrder = o.sales_order_id
        LEFT JOIN customer_node c
          ON o.sold_to_party = c.customer_id
        LEFT JOIN billing_document_items bdi
          ON p.product_id = bdi.material
        LEFT JOIN billing_document_node b
          ON bdi.billingDocument = b.billing_document_id
        WHERE p.product_id = ?
    """
    rows = run_query(sql, (product_id,))

    if not rows:
        return {"found": False, "message": f"No graph found for product {product_id}"}

    nodes = []
    edges = []
    node_ids = set()
    edge_keys = set()

    for row in rows:
        for node_type, key_name in [
            ("product", "product_id"),
            ("order", "sales_order_id"),
            ("customer", "customer_id"),
            ("billing", "billing_document_id"),
        ]:
            value = row[key_name]
            if value:
                nid = f"{node_type}:{value}"
                if nid not in node_ids:
                    nodes.append(make_node(node_type, value, value))
                    node_ids.add(nid)

        if row["customer_id"] and row["sales_order_id"]:
            key = ("customer", row["customer_id"], "order", row["sales_order_id"], "PLACED")
            if key not in edge_keys:
                edges.append(make_edge("customer", row["customer_id"], "order", row["sales_order_id"], "PLACED"))
                edge_keys.add(key)

        if row["sales_order_id"] and row["product_id"]:
            key = ("order", row["sales_order_id"], "product", row["product_id"], "CONTAINS")
            if key not in edge_keys:
                edges.append(make_edge("order", row["sales_order_id"], "product", row["product_id"], "CONTAINS"))
                edge_keys.add(key)

        if row["product_id"] and row["billing_document_id"]:
            key = ("product", row["product_id"], "billing", row["billing_document_id"], "BILLED_IN")
            if key not in edge_keys:
                edges.append(make_edge("product", row["product_id"], "billing", row["billing_document_id"], "BILLED_IN"))
                edge_keys.add(key)

    return {
        "found": True,
        "start_node": {"type": "product", "id": product_id},
        "nodes": nodes,
        "edges": edges
    }


def find_orders_delivered_not_billed():
    if not table_exists("outbound_delivery_items") or not table_exists("billing_document_items"):
        return {"available": False, "message": "Required raw tables are not loaded."}

    sql = """
        SELECT DISTINCT
            o.sales_order_id,
            o.sold_to_party,
            d.delivery_id
        FROM order_node o
        JOIN outbound_delivery_items odi
          ON o.sales_order_id = odi.referenceSdDocument
        JOIN delivery_node d
          ON odi.deliveryDocument = d.delivery_id
        LEFT JOIN billing_document_items bdi
          ON d.delivery_id = bdi.referenceSdDocument
        WHERE bdi.billingDocument IS NULL
        ORDER BY o.sales_order_id
    """
    return run_query(sql)


def find_orders_billed_not_paid():
    sql = """
        SELECT DISTINCT
            o.sales_order_id,
            o.sold_to_party,
            b.billing_document_id,
            b.accounting_document
        FROM order_node o
        JOIN outbound_delivery_items odi
          ON o.sales_order_id = odi.referenceSdDocument
        JOIN billing_document_items bdi
          ON odi.deliveryDocument = bdi.referenceSdDocument
        JOIN billing_document_node b
          ON bdi.billingDocument = b.billing_document_id
        LEFT JOIN payment_node p
          ON b.accounting_document = p.accounting_document
        WHERE p.accounting_document IS NULL
        ORDER BY o.sales_order_id
    """
    return run_query(sql)


def get_top_products_by_billing_count(limit: int = 10):
    if not table_exists("billing_document_items"):
        return {"available": False, "message": "billing_document_items table is not loaded."}

    sql = """
        SELECT
            bdi.material AS product_id,
            COALESCE(p.product_description, '') AS product_description,
            COUNT(DISTINCT bdi.billingDocument) AS billing_document_count
        FROM billing_document_items bdi
        LEFT JOIN product_node p
          ON bdi.material = p.product_id
        GROUP BY bdi.material, p.product_description
        ORDER BY billing_document_count DESC, product_id ASC
        LIMIT ?
    """
    return run_query(sql, (limit,))
