from config import DB_CONFIG


from contextlib import contextmanager

@contextmanager
def get_connection():
    import psycopg2
    from psycopg2.extras import RealDictCursor
    conn = psycopg2.connect(**DB_CONFIG, cursor_factory=RealDictCursor)
    try:
        with conn:
            yield conn
    finally:
        conn.close()


def fetch_all(query, params=None):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query, params or ())
            return [dict(row) for row in cur.fetchall()]


def fetch_one(query, params=None):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query, params or ())
            row = cur.fetchone()
            return dict(row) if row else None


def execute(query, params=None, returning=False):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query, params or ())
            if returning:
                row = cur.fetchone()
                return dict(row) if row else None
            return cur.rowcount


def check_connection():
    return fetch_one('SELECT current_database() AS database, version() AS version')
