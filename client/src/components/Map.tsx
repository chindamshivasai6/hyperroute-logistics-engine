"use client";

import React from "react";
import { MapContainer, TileLayer, Marker, Popup, Polyline, useMapEvents, useMap } from "react-leaflet";
import L from "leaflet";
import "leaflet/dist/leaflet.css";

// Interface definitions
interface Order {
  id: number;
  latitude: number;
  longitude: number;
  weight_kg: number;
  priority_level: string;
  traffic_multiplier?: number;
}

interface RoutePath {
  rider_id: number;
  path: Order[];
  distance: number;
  latency_distance?: number;
  weight: number;
}

interface MapProps {
  orders: Order[];
  riderPaths: Record<string, RoutePath>;
  onMapClick: (lat: number, lng: number) => void;
}

// ---------------------------------------------------------
// Custom Glowing Neon Leaflet Markers
// ---------------------------------------------------------

const createHubIcon = () => {
  return L.divIcon({
    className: "custom-hub-icon",
    html: `
      <div class="relative flex items-center justify-center w-6 h-6">
        <div class="absolute w-full h-full bg-white opacity-25 rounded-full animate-ping"></div>
        <div class="w-4 h-4 bg-white border-2 border-[#00F2FE] rounded-full shadow-[0_0_10px_#00F2FE]"></div>
      </div>
    `,
    iconSize: [24, 24],
    iconAnchor: [12, 12],
  });
};

const createOrderIcon = (priority: string, trafficMultiplier?: number) => {
  let shadowColor = "#39FF14"; // Lime Cyber (Lime Volt)
  let bgClass = "bg-[#39FF14]";
  if (priority === "Critical") {
    shadowColor = "#F355DA"; // Radiant Magenta (Neon Rose)
    bgClass = "bg-[#F355DA]";
  } else if (priority === "Express") {
    shadowColor = "#00F2FE"; // Neon Cyan (Electric Cyan)
    bgClass = "bg-[#00F2FE]";
  }

  // If node is congested, render a pulsating warning ring
  const isCongested = trafficMultiplier && trafficMultiplier > 1.0;
  const congestedRing = isCongested 
    ? `<div class="absolute w-8 h-8 border-2 border-red-500 rounded-full animate-ping opacity-70"></div>` 
    : "";

  return L.divIcon({
    className: "custom-order-icon",
    html: `
      <div class="relative flex items-center justify-center w-6 h-6">
        ${congestedRing}
        <div class="w-3.5 h-3.5 ${bgClass} rounded-full border border-slate-950 shadow-[0_0_8px_${shadowColor}]"></div>
      </div>
    `,
    iconSize: [24, 24],
    iconAnchor: [12, 12],
  });
};

const createArrowIcon = (color: string, angle: number) => {
  return L.divIcon({
    className: "custom-arrow-icon",
    html: `
      <div style="transform: rotate(${angle}deg); transform-origin: center; display: flex; align-items: center; justify-content: center; width: 16px; height: 16px;">
        <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="${color}" stroke-width="4" stroke-linecap="round" stroke-linejoin="round">
          <polyline points="8 4 16 12 8 20"></polyline>
        </svg>
      </div>
    `,
    iconSize: [16, 16],
    iconAnchor: [8, 8],
  });
};

// Thematic color streams: Electric Cyan (Rider 1), Neon Rose (Rider 2), Lime Volt (Rider 3)
const getRiderColor = (riderId: string) => {
  if (riderId === "1") return "#00F2FE"; // Electric Cyan (Drone)
  if (riderId === "2") return "#F355DA"; // Neon Rose (Bike)
  if (riderId === "3") return "#39FF14"; // Lime Volt (EV)
  return "#8B5CF6"; // Fallback purple
};

// Map click event listener component
function MapEvents({ onMapClick }: { onMapClick: (lat: number, lng: number) => void }) {
  useMapEvents({
    click(e) {
      // Round to 2 decimal places to fit a clean 100x100 grid matrix
      const lat = Math.round(e.latlng.lat * 100) / 100;
      const lng = Math.round(e.latlng.lng * 100) / 100;
      
      // Constraint coordinates to the 100x100 grid matrix space
      if (lat >= 0 && lat <= 100 && lng >= 0 && lng <= 100) {
        onMapClick(lat, lng);
      }
    },
  });
  return null;
}

// Component to render mathematically aligned directional arrowheads along the route paths
function RouteArrows({ riderPaths }: { riderPaths: Record<string, RoutePath> }) {
  const map = useMap();
  const hubLocation: [number, number] = [50.0, 50.0];

  // Force re-renders on zoom and move to keep screen-pixel calculation in sync with map view state
  const [, setUpdateTrigger] = React.useState(0);
  useMapEvents({
    zoomend() {
      setUpdateTrigger((prev) => prev + 1);
    },
    moveend() {
      setUpdateTrigger((prev) => prev + 1);
    }
  });

  return (
    <>
      {Object.entries(riderPaths).map(([riderId, route]) => {
        if (route.path.length === 0) return null;

        const polylineCoords: [number, number][] = [
          hubLocation,
          ...route.path.map((o) => [o.latitude, o.longitude] as [number, number]),
          hubLocation,
        ];

        const color = getRiderColor(riderId);

        return polylineCoords.map((coord, idx) => {
          if (idx === polylineCoords.length - 1) return null;
          const nextCoord = polylineCoords[idx + 1];

          let angle = 0;
          try {
            // Project latlng to screen container pixels to calculate exact visual angle
            const pointA = map.latLngToContainerPoint(coord);
            const pointB = map.latLngToContainerPoint(nextCoord);
            const dy = pointB.y - pointA.y;
            const dx = pointB.x - pointA.x;
            angle = Math.atan2(dy, dx) * (180 / Math.PI);
          } catch (e) {
            // Fallback flat-plane angle computation
            const dy = nextCoord[0] - coord[0];
            const dx = nextCoord[1] - coord[1];
            angle = -Math.atan2(dy, dx) * (180 / Math.PI);
          }

          const midpoint: [number, number] = [
            (coord[0] + nextCoord[0]) / 2,
            (coord[1] + nextCoord[1]) / 2,
          ];

          return (
            <Marker
              key={`${riderId}-arrow-${idx}`}
              position={midpoint}
              icon={createArrowIcon(color, angle)}
              interactive={false}
            />
          );
        });
      })}
    </>
  );
}

// ---------------------------------------------------------
// Map Component
// ---------------------------------------------------------

export default function Map({ orders, riderPaths, onMapClick }: MapProps) {
  const hubLocation: [number, number] = [50.0, 50.0];

  return (
    <div className="w-full h-full relative overflow-hidden rounded-xl border border-white/5 bg-[#0B0F19]">
      <MapContainer
        center={hubLocation}
        zoom={3}
        minZoom={2}
        maxZoom={7}
        maxBounds={[[0, 0], [100, 100]]}
        style={{ width: "100%", height: "100%", background: "#0B0F19" }}
        attributionControl={false}
      >
        {/* Dark map tile layer provider (CartoDB Dark Matter) */}
        <TileLayer
          url="https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png"
          maxZoom={20}
        />

        {/* Listen to grid canvas click events */}
        <MapEvents onMapClick={onMapClick} />

        {/* Central Hub Point */}
        <Marker position={hubLocation} icon={createHubIcon()}>
          <Popup>
            <div className="text-slate-900 font-sans">
              <p className="font-bold text-sm">HyperRoute Core Hub</p>
              <p className="text-xs text-slate-500">Coordinate: (50.00, 50.00)</p>
            </div>
          </Popup>
        </Marker>

        {/* Display Point Markers for active orders */}
        {orders.map((order) => (
          <Marker
            key={order.id}
            position={[order.latitude, order.longitude]}
            icon={createOrderIcon(order.priority_level, order.traffic_multiplier)}
          >
            <Popup>
              <div className="text-slate-900 font-sans text-xs">
                <p className="font-bold text-sm">Order #{order.id}</p>
                <p><b>Coords:</b> ({order.latitude}, {order.longitude})</p>
                <p><b>Weight:</b> {order.weight_kg} kg</p>
                <p><b>Priority:</b> <span className={
                  order.priority_level === "Critical" ? "text-rose-600 font-bold" :
                  order.priority_level === "Express" ? "text-cyan-600 font-bold" : "text-emerald-600"
                }>{order.priority_level}</span></p>
                {order.traffic_multiplier && order.traffic_multiplier > 1.0 && (
                  <p className="text-rose-600 font-bold mt-1">⚠️ Traffic Gridlock (2.5x Latency)</p>
                )}
              </div>
            </Popup>
          </Marker>
        ))}

        {/* Draw Path Polylines for assigned Rider routes */}
        {Object.entries(riderPaths).map(([riderId, route]) => {
          if (route.path.length === 0) return null;

          // Connect routes: Hub -> Order 1 -> Order 2 ... -> Hub
          const polylineCoords: [number, number][] = [
            hubLocation,
            ...route.path.map((o) => [o.latitude, o.longitude] as [number, number]),
            hubLocation,
          ];

          return (
            <Polyline
              key={riderId}
              positions={polylineCoords}
              pathOptions={{
                color: getRiderColor(riderId),
                weight: 3,
                opacity: 0.85,
                dashArray: "4, 6",
              }}
            />
          );
        })}

        {/* Draw Mathematically Centered Directional Route Arrowheads */}
        <RouteArrows riderPaths={riderPaths} />
      </MapContainer>
    </div>
  );
}
