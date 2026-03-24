import os
import sqlite3
import pandas as pd

DB_PATH = "graph.db"
DATA_DIR = "data"


def load_csv_to_sql(conn, csv_file_name, table_name):
    file_path = os.path.join(DATA_DIR, csv_file_name)

    if not os.path.exists(file_path):
        print(f"Skipped: {csv_file_name} not found")
        return

    df = pd.read_csv(file_path)
    df.to_sql(table_name, conn, if_exists="replace", index=False)
    print(f"Loaded: {csv_file_name} -> {table_name} ({len(df)} rows)")


if os.path.exists(DB_PATH):
    os.remove(DB_PATH)

conn = sqlite3.connect(DB_PATH)

# Main node tables
load_csv_to_sql(conn, "customer_node.csv", "customer_node")
load_csv_to_sql(conn, "order_node.csv", "order_node")
load_csv_to_sql(conn, "delivery_node.csv", "delivery_node")
load_csv_to_sql(conn, "billing_document_node.csv", "billing_document_node")
load_csv_to_sql(conn, "payment_node.csv", "payment_node")
load_csv_to_sql(conn, "product_node.csv", "product_node")

# Raw support tables used for joins / graph traversal
load_csv_to_sql(conn, "sales_order_items.csv", "sales_order_items")
load_csv_to_sql(conn, "sales_order_schedule_lines.csv", "sales_order_schedule_lines")
load_csv_to_sql(conn, "outbound_delivery_items.csv", "outbound_delivery_items")
load_csv_to_sql(conn, "billing_document_items.csv", "billing_document_items")

# Optional enrichment tables
load_csv_to_sql(conn, "business_partners.csv", "business_partners")
load_csv_to_sql(conn, "business_partner_addresses.csv", "business_partner_addresses")

conn.close()

print("\nDatabase created successfully.")

