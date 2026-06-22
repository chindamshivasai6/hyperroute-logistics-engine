import sys
import os

# Ensure the server directory is in the python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database import get_db_conn, init_db

def seed_db():
    print("Initializing database schema...")
    init_db()
    
    print("Seeding database...")
    with get_db_conn() as conn:
        cursor = conn.cursor()
        
        # Clear existing data
        print("Clearing existing records...")
        cursor.execute("DELETE FROM orders;")
        cursor.execute("DELETE FROM riders;")
        
        # Reset AUTOINCREMENT sequences
        cursor.execute("DELETE FROM sqlite_sequence WHERE name IN ('orders', 'riders');")
        
        # Ingest default riders
        riders = [
            ('Rider Alpha - Drone', 'Active', 15),
            ('Rider Beta - Bike', 'Active', 15),
            ('Rider Gamma - EV', 'Active', 15)
        ]
        cursor.executemany(
            "INSERT INTO riders (name, active_status, capacity_limit_kg) VALUES (?, ?, ?);",
            riders
        )
        print(f"Successfully seeded {len(riders)} riders.")
        
        # Ingest 8 distinct order coordinates within a 100x100 spatial boundary
        # Coordinates (latitude, longitude) represent positions on a 100x100 matrix grid
        orders = [
            # lat, lon, weight, priority, assigned_rider_id (None/Null initially), traffic_multiplier
            (10.5, 20.3, 3, 'Critical', None, 1.0),
            (45.2, 85.0, 5, 'Express', None, 1.0),
            (60.1, 15.4, 2, 'Normal', None, 1.0),
            (75.8, 40.2, 8, 'Critical', None, 1.0),
            (22.4, 65.9, 4, 'Express', None, 1.0),
            (90.0, 95.0, 6, 'Normal', None, 1.0),
            (5.2,  50.1, 7, 'Critical', None, 1.0),
            (33.3, 33.3, 3, 'Express', None, 1.0)
        ]
        cursor.executemany(
            "INSERT INTO orders (latitude, longitude, weight_kg, priority_level, assigned_rider_id, traffic_multiplier) VALUES (?, ?, ?, ?, ?, ?);",
            orders
        )
        print(f"Successfully seeded {len(orders)} orders inside the 100x100 spatial boundary matrix.")
        
    print("Database seeding completed successfully.")

if __name__ == "__main__":
    seed_db()
