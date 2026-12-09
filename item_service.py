import logging


def get_items_filtered(conn, filters: dict = None) -> list:
    filters = filters or {}
    base_query = """
        SELECT 
            id AS "ID", 
            name AS "Name", 
            status AS "Status"
        FROM items
    """
    where_clauses = ["1=1"]
    params = []


    if filters.get("name"):
        where_clauses.append("name ILIKE %s")
        params.append(f"%{filters['name'].strip()}%")


    full_query = f"{base_query} WHERE {' AND '.join(where_clauses)} ORDER BY id DESC LIMIT 100;"


    cursor = conn.cursor()
    cursor.execute(full_query, tuple(params))
    columns = [desc[0] for desc in cursor.description]
    results = [dict(zip(columns, row)) for row in cursor.fetchall()]
    cursor.close()
    return results

def add_item_to_pg(conn, data: dict) -> tuple[bool, dict | str]:
    query = """
        INSERT INTO items (name, status) 
        VALUES (%s, %s) 
        RETURNING id, name, status;
    """
    try:
        cursor = conn.cursor()
        cursor.execute(query, (data.get("name").strip(), data.get("status", "Aktywny")))
        row = cursor.fetchone()
        conn.commit()
        cursor.close()
        return True, {"ID": row[0], "Name": row[1], "Status": row[2]}
    except Exception as e:
        conn.rollback()
        logging.error(f"Błąd w add_item_to_pg: {e}")
        return False, str(e)