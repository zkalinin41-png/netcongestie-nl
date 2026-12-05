export type Point = {
  pc4: string;
  op: string;
  name: string | null;
  mun: string | null;
  prov: string | null;
  lat: number;
  lon: number;
  n: number | null;
  af: number | null;
  in: number | null;
  supply_area_id?: string | null;
  queue_mw_offtake?: number | null;
  queue_mw_feed_in?: number | null;
  queue_requests_offtake?: number | null;
  queue_requests_feed_in?: number | null;
  capacity_mw_offtake?: number | null;
  capacity_mw_feed_in?: number | null;
  relief_year_offtake?: number | null;
  relief_year_feed_in?: number | null;
};

export type MapFile = {
  retrieved_at?: string;
  demo?: boolean;
  demo_note?: string | null;
  attribution?: string;
  geometry_attribution?: string;
  operators?: string[];
  points: Point[];
};

export type HistoryEvent = {
  id?: string;
  area_id?: string;
  operator?: string;
  direction?: string;
  before_status?: string | null;
  after_status?: string | null;
  before_code?: number | null;
  after_code?: number | null;
  retrieved_at?: string | null;
};

export type HistoryFile = {
  since?: string | null;
  month?: string;
  note?: string;
  month_changes?: HistoryEvent[];
  areas?: Record<string, HistoryEvent[]>;
};

export type GradeRow = {
  name: string;
  province?: string;
  areas: number;
  scored: number;
  mean: number | null;
  grade: string | null;
  counts: Record<string, number>;
};

export type AggregatesFile = {
  method: string;
  municipalities: GradeRow[];
  provinces: GradeRow[];
};

export type SupplyArea = {
  id: string;
  operator?: string;
  province?: string;
  queue_mw_offtake?: number;
  queue_mw_feed_in?: number;
  queue_requests_offtake?: number;
  queue_requests_feed_in?: number;
  capacity_mw_offtake?: number;
  capacity_mw_feed_in?: number;
  relief_year_offtake?: number;
  relief_year_feed_in?: number;
};

export type SupplyFile = { note?: string; areas: SupplyArea[] };

export const COLOURS: Record<string, string> = {
  "-1": "#8d8a84",
  "0": "#3d8b5f",
  "1": "#d4a017",
  "2": "#d46a1e",
  "3": "#c83b2e",
};
