import os
import sqlite3
from contextlib import contextmanager

# Define path to the SQLite database file
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hyperroute.db")

@contextmanager
def get_db_conn():
    """
    Context manager that provides a SQLite connection.
    Enables foreign keys and automatically commits/rolls back.
    """
    conn = sqlite3.connect(DB_PATH)
    # Enable foreign key support in SQLite
    conn.execute("PRAGMA foreign_keys = ON;")
    try:
        yield conn
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()

def init_db():
    """
    Initializes the SQLite database tables: riders and orders.
    Recreates tables to apply migrations cleanly.
    """
    with get_db_conn() as conn:
        cursor = conn.cursor()
        
        # Drop existing tables to apply schema migrations
        cursor.execute("DROP TABLE IF EXISTS orders;")
        cursor.execute("DROP TABLE IF EXISTS riders;")
        
        # Create riders table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS riders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                active_status TEXT NOT NULL,
                capacity_limit_kg INTEGER NOT NULL
            );
        """)
        
        # Create orders table with a foreign key referencing riders and traffic_multiplier
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                latitude REAL NOT NULL,
                longitude REAL NOT NULL,
                weight_kg INTEGER NOT NULL,
                priority_level TEXT NOT NULL,
                assigned_rider_id INTEGER,
                traffic_multiplier REAL DEFAULT 1.0,
                FOREIGN KEY (assigned_rider_id) REFERENCES riders (id) ON DELETE SET NULL
            );
        """)
        
        # Create indexes for optimal querying
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_orders_assigned_rider ON orders (assigned_rider_id);")
        
        print("Database schema successfully initialized with migrations.")

if __name__ == "__main__":
    init_db()
