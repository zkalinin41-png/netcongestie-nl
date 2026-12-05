import maplibregl, { type GeoJSONSource, type Map as MlMap } from "maplibre-gl";
import { useEffect, useRef } from "react";
import "maplibre-gl/dist/maplibre-gl.css";

import type { Point } from "@/lib/types";
import { COLOURS } from "@/lib/types";

const style: maplibregl.StyleSpecification = {
  version: 8,
  sources: {
    osm: {
      type: "raster",
      tiles: ["https://tile.openstreetmap.org/{z}/{x}/{y}.png"],
      tileSize: 256,
      attribution: "&copy; OpenStreetMap contributors",
    },
  },
  layers: [{ id: "osm", type: "raster", source: "osm" }],
};

type Props = {
  points: Point[];
  direction: "af" | "in";
  query: string;
  onSelect: (point: Point) => void;
};

export function MapCanvas({ points, direction, query, onSelect }: Props) {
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

  useEffect(() => {
    const node = holder.current;
    if (!node) return;
    const map = new maplibregl.Map({
      container: node,
      style,
      center: [5.2, 52.15],
      zoom: 6.2,
    });
    map.addControl(new maplibregl.NavigationControl({ showCompass: false }), "top-right");
    map.on("load", () => {
      map.addSource("areas", {
        type: "geojson",
        data: collection(pointsRef.current, directionRef.current),
      });
      map.addLayer({
        id: "areas",
        type: "circle",
        source: "areas",
        paint: {
          "circle-radius": 5.5,
          "circle-color": ["get", "colour"],
          "circle-stroke-width": 1,
          "circle-stroke-color": "#f7f4ef",
        },
      });
      fit(map, pointsRef.current, queryRef.current);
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
  }, []);

  useEffect(() => {
    const map = mapRef.current;
    const source = map?.getSource("areas") as GeoJSONSource | undefined;
    if (!source) return;
    source.setData(collection(points, direction));
    fit(map, points, query);
  }, [points, direction, query]);

  return <div ref={holder} className="h-full min-h-[320px] w-full" />;
}

function fit(map: MlMap | null | undefined, points: Point[], query: string) {
  if (!map || !query || points.length === 0 || points.length > 80) return;
  const bounds = new maplibregl.LngLatBounds();
  points.forEach((point) => bounds.extend([point.lon, point.lat]));
  map.fitBounds(bounds, { padding: 48, maxZoom: 11, duration: 0 });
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
          colour: COLOURS[String(code)] ?? COLOURS["-1"],
        },
      };
    }),
  };
}
