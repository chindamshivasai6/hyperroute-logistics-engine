import math
from contextlib import asynccontextmanager
from typing import List, Dict, Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from database import init_db

# ---------------------------------------------------------
# Pydantic Schema Definitions
# ---------------------------------------------------------

class OrderInput(BaseModel):
    id: int
    latitude: float = Field(..., ge=0.0, le=100.0, description="Latitude coordinate (0-100)")
    longitude: float = Field(..., ge=0.0, le=100.0, description="Longitude coordinate (0-100)")
    weight_kg: int = Field(..., gt=0, le=15, description="Weight of the order in kg (max 15kg)")
    priority_level: str = Field(..., description="Priority scale: Critical, Express, or Normal")
    traffic_multiplier: float = Field(1.0, description="Traffic congestion latency multiplier (default 1.0)")

class OptimizeRequest(BaseModel):
    orders: List[OrderInput]
    active_riders: int = Field(..., gt=0, description="Number of active fleet agents")
    traffic_multiplier: float = Field(1.0, description="Payload-defined traffic multiplier (default 1.0)")

class CongestionRequest(BaseModel):
    active: bool = Field(..., description="Toggle state of traffic congestion event")

# ---------------------------------------------------------
# Lifespan Hook (Startup/Shutdown Events)
# ---------------------------------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup operations: initialize SQLite schema
    try:
        init_db()
    except Exception as e:
        print(f"Failed to initialize database on startup: {e}")
    yield
    # Shutdown operations (e.g., database connection cleanups)

# ---------------------------------------------------------
# FastAPI App Initialization
# ---------------------------------------------------------

app = FastAPI(
    title="HyperRoute API",
    description="Python FastAPI backend for HyperRoute full-stack routing optimization",
    version="0.1.0",
    lifespan=lifespan
)

# CORS configuration to allow local development access from Next.js client
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_headers=["*"],
    allow_methods=["*"],
)

# ---------------------------------------------------------
# Multi-Objective Routing Engine Helper Functions
# ---------------------------------------------------------

def calculate_euclidean_distance(p1: tuple, p2: tuple) -> float:
    """
    Computes standard straight-line Euclidean distance between two 2D points.
    """
    return math.sqrt((p1[0] - p2[0])**2 + (p1[1] - p2[1])**2)

def solve_nearest_neighbor(orders_list: List[OrderInput], hub: tuple) -> Dict[str, Any]:
    """
    Executes a congestion-aware nearest-neighbor path sequencing traversal.
    Calculates sequence, physical distance, and latency-weighted travel distance.
    """
    if not orders_list:
        return {"path": [], "distance": 0.0, "latency_distance": 0.0, "weight": 0}

    path = []
    unvisited = list(orders_list)
    current_loc = hub
    physical_distance = 0.0
    latency_distance = 0.0

    while unvisited:
        closest_idx = -1
        min_effective_dist = float('inf')
        min_phys_dist = 0.0
        
        # Congestion-aware Nearest-Neighbor comparison loop
        for idx, order in enumerate(unvisited):
            phys_dist = calculate_euclidean_distance(current_loc, (order.latitude, order.longitude))
            # Latency constraint: multiply physical distance by traffic multiplier
            effective_dist = phys_dist * order.traffic_multiplier
            
            if effective_dist < min_effective_dist:
                min_effective_dist = effective_dist
                min_phys_dist = phys_dist
                closest_idx = idx

        # Pick nearest node, append, and shift current location
        closest_order = unvisited.pop(closest_idx)
        path.append(closest_order)
        physical_distance += min_phys_dist
        latency_distance += min_effective_dist
        current_loc = (closest_order.latitude, closest_order.longitude)

    # Sequence concludes by returning to the central hub point (hub is not congested, multiplier=1.0)
    return_dist = calculate_euclidean_distance(current_loc, hub)
    physical_distance += return_dist
    latency_distance += return_dist

    return {
        "path": [
            {
                "id": o.id,
                "latitude": o.latitude,
                "longitude": o.longitude,
                "weight_kg": o.weight_kg,
                "priority_level": o.priority_level,
                "traffic_multiplier": o.traffic_multiplier
            } for o in path
        ],
        "distance": round(physical_distance, 2),
        "latency_distance": round(latency_distance, 2),
        "weight": sum(o.weight_kg for o in path)
    }

def run_routing_partition(orders: List[OrderInput], active_riders: int, sort_by_priority: bool, traffic_multiplier: float) -> Dict[str, Any]:
    """
    Coordinates fleet partitioning (Round-Robin with 15kg limit) and sequences path loops.
    """
    hub = (50.0, 50.0)

    # 1. Priority Sorting Layer
    if sort_by_priority:
        # Map priorities to numeric indexes: lower number represents higher priority
        priority_map = {'Critical': 1, 'Express': 2, 'Normal': 3}
        sorted_orders = sorted(orders, key=lambda x: priority_map.get(x.priority_level, 4))
    else:
        # Keep original sequence as baseline comparison
        sorted_orders = list(orders)

    # Adjust orders traffic multiplier dynamically based on request payload parameter
    # Any order inside top-right quadrant (latitude > 50 and longitude > 50) gets multiplier injected
    is_congestion_active = traffic_multiplier > 1.0
    adjusted_orders = []
    for order in sorted_orders:
        is_top_right = order.latitude > 50.0 and order.longitude > 50.0
        mult = 2.5 if (is_top_right and is_congestion_active) else 1.0
        adjusted_orders.append(
            OrderInput(
                id=order.id,
                latitude=order.latitude,
                longitude=order.longitude,
                weight_kg=order.weight_kg,
                priority_level=order.priority_level,
                traffic_multiplier=mult
            )
        )

    # 2. Multi-Agent Fleet Partitioning (Round-Robin with capacity checking)
    rider_assignments = {i: [] for i in range(1, active_riders + 1)}
    rider_weights = {i: 0 for i in range(1, active_riders + 1)}
    unassigned_orders = []

    current_rider_idx = 0
    for order in adjusted_orders:
        assigned = False
        
        # Iterate through riders starting from the current round-robin index
        for step in range(active_riders):
            rider_id = ((current_rider_idx + step) % active_riders) + 1
            # Check capacity constraint (15kg limit)
            if rider_weights[rider_id] + order.weight_kg <= 15:
                rider_assignments[rider_id].append(order)
                rider_weights[rider_id] += order.weight_kg
                # Advance round-robin pointer to next rider for balanced routing
                current_rider_idx = (current_rider_idx + step + 1) % active_riders
                assigned = True
                break
        
        # If order doesn't fit on any active rider due to weight constraints
        if not assigned:
            unassigned_orders.append(order)

    # 3. Path Sequencing (Nearest-Neighbor) per Rider Queue
    rider_paths = {}
    total_travel_distance = 0.0
    total_latency_distance = 0.0

    for rider_id, assigned_list in rider_assignments.items():
        if not assigned_list:
            continue
        route_data = solve_nearest_neighbor(assigned_list, hub)
        total_travel_distance += route_data["distance"]
        total_latency_distance += route_data["latency_distance"]
        rider_paths[str(rider_id)] = {
            "rider_id": rider_id,
            "path": route_data["path"],
            "distance": route_data["distance"],
            "latency_distance": route_data["latency_distance"],
            "weight": route_data["weight"]
        }

    return {
        "rider_paths": rider_paths,
        "total_travel_distance": round(total_travel_distance, 2),
        "total_latency_distance": round(total_latency_distance, 2),
        "unassigned_orders": [
            {
                "id": o.id,
                "latitude": o.latitude,
                "longitude": o.longitude,
                "weight_kg": o.weight_kg,
                "priority_level": o.priority_level,
                "traffic_multiplier": o.traffic_multiplier
            } for o in unassigned_orders
        ]
    }

# ---------------------------------------------------------
# REST Endpoint Implementations
# ---------------------------------------------------------

@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "service": "HyperRoute Python API Backend",
        "version": "0.1.0"
    }

@app.get("/")
async def root():
    return {"message": "Welcome to the HyperRoute backend API. Visit /docs for documentation."}

@app.get("/api/orders")
async def get_orders():
    """
    Fetches all orders from the SQLite database.
    """
    from database import get_db_conn
    with get_db_conn() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id, latitude, longitude, weight_kg, priority_level, assigned_rider_id, traffic_multiplier FROM orders;")
        rows = cursor.fetchall()
        return [
            {
                "id": r[0],
                "latitude": r[1],
                "longitude": r[2],
                "weight_kg": r[3],
                "priority_level": r[4],
                "assigned_rider_id": r[5],
                "traffic_multiplier": r[6]
            } for r in rows
        ]

@app.get("/api/riders")
async def get_riders():
    """
    Fetches all active fleet riders from the SQLite database.
    """
    from database import get_db_conn
    with get_db_conn() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id, name, active_status, capacity_limit_kg FROM riders;")
        rows = cursor.fetchall()
        return [
            {
                "id": r[0],
                "name": r[1],
                "active_status": r[2],
                "capacity_limit_kg": r[3]
            } for r in rows
        ]

@app.post("/api/congestion")
async def toggle_congestion(payload: CongestionRequest):
    """
    Simulates traffic congestion events by injecting a 2.5 multiplier
    to specific database coordinate nodes in the top-right quadrant.
    """
    from database import get_db_conn
    with get_db_conn() as conn:
        cursor = conn.cursor()
        if payload.active:
            # Apply traffic_multiplier = 2.5 to specific coordinates (e.g. lat > 50 and lon > 50)
            cursor.execute("UPDATE orders SET traffic_multiplier = 2.5 WHERE latitude > 50 AND longitude > 50;")
        else:
            # Reset traffic_multiplier back to normal (1.0)
            cursor.execute("UPDATE orders SET traffic_multiplier = 1.0;")
        conn.commit()
        
        # Read the updated count of congested nodes
        cursor.execute("SELECT COUNT(*) FROM orders WHERE traffic_multiplier > 1.0;")
        congested_count = cursor.fetchone()[0]
        
    return {
        "status": "success",
        "congestion_active": payload.active,
        "congested_nodes_count": congested_count
    }

@app.post("/api/optimize")
async def optimize_routing(payload: OptimizeRequest):
    """
    Optimizes multi-agent vehicle routes using priority classification,
    capacity-constrained partitions, and Nearest-Neighbor traversals.
    """
    if not payload.orders:
        raise HTTPException(status_code=400, detail="Order list cannot be empty.")
    # Run the optimized engine (sorts orders by priority first)
    optimized_result = run_routing_partition(
        orders=payload.orders,
        active_riders=payload.active_riders,
        sort_by_priority=True,
        traffic_multiplier=payload.traffic_multiplier
    )

    # Run a baseline comparison (original order, no priority-based routing)
    baseline_result = run_routing_partition(
        orders=payload.orders,
        active_riders=payload.active_riders,
        sort_by_priority=False,
        traffic_multiplier=payload.traffic_multiplier
    )

    # Compute physical improvement analytics
    savings_pct = 0.0
    if baseline_result["total_travel_distance"] > 0:
        savings = baseline_result["total_travel_distance"] - optimized_result["total_travel_distance"]
        savings_pct = round((savings / baseline_result["total_travel_distance"]) * 100, 2)

    return {
        "rider_paths": optimized_result["rider_paths"],
        "unassigned_orders": optimized_result["unassigned_orders"],
        "analytics": {
            "total_travel_distance": optimized_result["total_travel_distance"],
            "total_latency_distance": optimized_result["total_latency_distance"],
            "comparison_mock_baseline_score": baseline_result["total_travel_distance"],
            "comparison_mock_baseline_latency": baseline_result["total_latency_distance"],
            "efficiency_improvement_pct": savings_pct,
            "total_orders_optimized": len(payload.orders) - len(optimized_result["unassigned_orders"]),
            "unassigned_orders_count": len(optimized_result["unassigned_orders"])
        }
    }
