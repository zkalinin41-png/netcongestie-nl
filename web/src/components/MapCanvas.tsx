import maplibregl, { type GeoJSONSource, type Map as MlMap } from "maplibre-gl";
import { useEffect, useRef, useState } from "react";
import "maplibre-gl/dist/maplibre-gl.css";

import type { Point } from "@/lib/types";
import { COLOURS } from "@/lib/types";

type Props = {
  points: Point[];
  direction: "af" | "in";
  query: string;
  dark: boolean;
  onSelect: (point: Point) => void;
};

export function MapCanvas({ points, direction, query, dark, onSelect }: Props) {
  const holder = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<MlMap | null>(null);
  const selectRef = useRef(onSelect);
  selectRef.current = onSelect;
  const pointsRef = useRef(points);
  pointsRef.current = points;
  const directionRef = useRef(direction);
  directionRef.current = direction;
  const queryRef = useRef(query);
  queryRef.current = query;
  const [cover, setCover] = useState(false);

  useEffect(() => {
    const node = holder.current;
    if (!node) return;
    const map = new maplibregl.Map({
      container: node,
      style: basemap(dark),
      center: [5.2, 52.15],
      zoom: 6.2,
    });
    map.addControl(new maplibregl.NavigationControl({ showCompass: false }), "top-right");
    map.on("load", () => {
      addAreas(map, pointsRef.current, directionRef.current);
      moveTo(map, pointsRef.current, queryRef.current, setCover);
    });
    map.on("click", "areas", (event) => {
      const feature = event.features?.[0];
      const pc4 = feature?.properties?.pc4;
      const op = feature?.properties?.op;
      const found = pointsRef.current.find((point) => point.pc4 === pc4 && point.op === op);
      if (found) selectRef.current(found);
    });
    map.on("mouseenter", "areas", () => {
      map.getCanvas().style.cursor = "pointer";
    });
    map.on("mouseleave", "areas", () => {
      map.getCanvas().style.cursor = "";
    });
    mapRef.current = map;
    return () => {
      map.remove();
      mapRef.current = null;
    };
  }, [dark]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map?.isStyleLoaded() || !map.getSource("areas")) return;
    (map.getSource("areas") as GeoJSONSource).setData(collection(points, direction));
    const handle = window.setTimeout(() => moveTo(map, points, query, setCover), 180);
    return () => window.clearTimeout(handle);
  }, [points, direction, query]);

  return (
    <div className="relative h-full min-h-[320px] w-full">
      <div ref={holder} className="h-full w-full" />
      {cover ? <div className="absolute inset-0" style={{ background: "var(--bg)" }} /> : null}
    </div>
  );
}

function basemap(dark: boolean): string {
  return dark
    ? "https://tiles.openfreemap.org/styles/dark"
    : "https://tiles.openfreemap.org/styles/positron";
}

function addAreas(map: MlMap, points: Point[], direction: "af" | "in") {
  if (map.getSource("areas")) return;
  map.addSource("areas", { type: "geojson", data: collection(points, direction) });
  map.addLayer({
    id: "areas",
    type: "circle",
    source: "areas",
    paint: {
      "circle-radius": 4.5,
      "circle-color": ["get", "colour"],
      "circle-stroke-width": 1,
      "circle-stroke-color": "#141413",
    },
  });
}

function moveTo(
  map: MlMap | null | undefined,
  points: Point[],
  query: string,
  cover: (value: boolean) => void,
) {
  if (!map || !query.trim() || points.length === 0 || points.length > 40) return;
  const bounds = new maplibregl.LngLatBounds();
  points.forEach((point) => bounds.extend([point.lon, point.lat]));
  cover(true);
  map.fitBounds(bounds, { padding: 72, maxZoom: 12, animate: false, duration: 0 });
  map.once("idle", () => cover(false));
}

function collection(points: Point[], direction: "af" | "in") {
  return {
    type: "FeatureCollection" as const,
    features: points.map((point) => {
      const code = direction === "af" ? point.af : point.in;
      return {
        type: "Feature" as const,
        geometry: { type: "Point" as const, coordinates: [point.lon, point.lat] as [number, number] },
        properties: {
          pc4: point.pc4,
          op: point.op,
          colour: COLOURS[String(code ?? "")] ?? COLOURS["-1"],
        },
      };
    }),
  };
}
