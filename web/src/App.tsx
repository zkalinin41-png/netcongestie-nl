import { Moon, Sun } from "lucide-react";
import { useEffect, useMemo, useRef, useState, type ReactNode } from "react";

import { MapCanvas } from "@/components/MapCanvas";
import { copy, type Copy, type Lang } from "@/lib/i18n";
import {
  COLOURS,
  type AggregatesFile,
  type GradeRow,
  type HistoryFile,
  type MapFile,
  type Point,
} from "@/lib/types";
import { apiUrl, classify, fold } from "@/lib/utils";

type View = "map" | "changes" | "places" | "data";

const GRADE_COLOUR: Record<string, string> = {
  A: "#3d8b5f",
  B: "#8fb339",
  C: "#d4a017",
  D: "#d46a1e",
  E: "#d4532e",
  F: "#c83b2e",
};

export function App() {
  const params = new URLSearchParams(window.location.search);
  const embed = params.get("embed") === "1";
  const [lang, setLang] = useState<Lang>(params.get("lang") === "nl" ? "nl" : "en");
  const [dark, setDark] = useState(() => document.documentElement.classList.contains("dark"));
  const [view, setView] = useState<View>("map");
  const [query, setQuery] = useState(params.get("q") ?? "");
  const [direction, setDirection] = useState<"af" | "in">("af");
  const [operator, setOperator] = useState("all");
  const [selected, setSelected] = useState<Point | null>(null);
  const [mapFile, setMapFile] = useState<MapFile | null>(null);
  const [history, setHistory] = useState<HistoryFile | null>(null);
  const [aggregates, setAggregates] = useState<AggregatesFile | null>(null);
  const [error, setError] = useState("");
  const [addressNote, setAddressNote] = useState("");
  const text = copy(lang);
  const searchRef = useRef<HTMLInputElement | null>(null);

  function openPoint(point: Point) {
    setSelected(point);
    setView("map");
    const next = `#area=${encodeURIComponent(`pc4:${point.pc4}:${point.op}`)}`;
    if (window.location.hash !== next) {
      window.history.replaceState(null, "", `${window.location.pathname}${window.location.search}${next}`);
    }
  }

  function closePoint() {
    setSelected(null);
    if (window.location.hash.startsWith("#area=")) {
      window.history.replaceState(null, "", `${window.location.pathname}${window.location.search}`);
    }
  }

  useEffect(() => {
    document.documentElement.lang = lang === "nl" ? "nl" : "en";
    localStorage.setItem("lang", lang);
  }, [lang]);

  useEffect(() => {
    function onKey(event: KeyboardEvent) {
      if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k") {
        event.preventDefault();
        setView("map");
        searchRef.current?.focus();
      }
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  useEffect(() => {
    let cancelled = false;
    Promise.all([
      fetch(apiUrl("api/map.json")).then((response) => {
        if (!response.ok) throw new Error("map.json " + response.status);
        return response.json() as Promise<MapFile>;
      }),
      fetch(apiUrl("api/history.json")).then((response) => (response.ok ? response.json() : null)),
      fetch(apiUrl("api/aggregates.json")).then((response) => (response.ok ? response.json() : null)),
    ])
      .then(([map, historyFile, grades]) => {
        if (cancelled) return;
        setMapFile(map);
        setHistory(historyFile as HistoryFile | null);
        setAggregates(grades as AggregatesFile | null);
      })
      .catch((reason: unknown) => {
        if (!cancelled) setError(reason instanceof Error ? reason.message : text.failed);
      });
    return () => {
      cancelled = true;
    };
  }, [text.failed]);

  useEffect(() => {
    if (!mapFile) return;
    const hash = window.location.hash;
    if (!hash.startsWith("#area=")) return;
    const id = decodeURIComponent(hash.slice("#area=".length));
    const parts = id.split(":");
    if (parts[0] !== "pc4" || parts.length < 3) return;
    const pc4 = parts[1];
    const op = parts.slice(2).join(":");
    const point = mapFile.points.find((item) => item.pc4 === pc4 && item.op === op);
    if (!point) return;
    setSelected(point);
    setQuery(pc4);
    setView("map");
  }, [mapFile]);

  const filtered = useMemo(() => {
    const points = mapFile?.points ?? [];
    const kind = classify(query);
    return points.filter((point) => {
      if (operator !== "all" && point.op !== operator) return false;
      const code = direction === "af" ? point.af : point.in;
      if (code === null || code === undefined) return false;
      if (!query.trim()) return true;
      if (kind.kind === "pc4" || kind.kind === "pc6") return point.pc4 === kind.key;
      const hay = fold(`${point.pc4} ${point.mun ?? ""} ${point.prov ?? ""} ${point.name ?? ""} ${point.op}`);
      return hay.includes(kind.key);
    });
  }, [mapFile, query, operator, direction]);

  useEffect(() => {
    const kind = classify(query);
    if (kind.kind !== "text" || kind.key.length < 3 || filtered.length > 0 || !mapFile) {
      setAddressNote("");
      return;
    }
    const handle = window.setTimeout(() => {
      const url =
        "https://api.pdok.nl/bzk/locatieserver/search/v3_1/free?rows=1&q=" + encodeURIComponent(query.trim());
      setAddressNote(text.addressSearching);
      fetch(url)
        .then((response) => (response.ok ? response.json() : Promise.reject(new Error(String(response.status)))))
        .then((payload: { response?: { docs?: { postcode?: string; weergavenaam?: string }[] } }) => {
          const postcode = payload.response?.docs?.[0]?.postcode;
          if (!postcode) {
            setAddressNote(text.addressFailed);
            return;
          }
          setAddressNote(`${payload.response?.docs?.[0]?.weergavenaam ?? postcode}. BAG, Kadaster, via PDOK.`);
          setQuery(postcode);
        })
        .catch(() => setAddressNote(text.addressFailed));
    }, 450);
    return () => window.clearTimeout(handle);
  }, [query, filtered.length, mapFile, text.addressFailed, text.addressSearching]);

  function toggleTheme() {
    const next = !dark;
    setDark(next);
    document.documentElement.classList.toggle("dark", next);
    localStorage.setItem("theme", next ? "dark" : "light");
  }

  const shown = filtered.slice(0, 12);
  const red = filtered.filter((point) => String(direction === "af" ? point.af : point.in) === "3").length;
  const share = filtered.length ? Math.round((100 * red) / filtered.length) : 0;
  const kind = classify(query);
  const tabs: View[] = ["map", "changes", "places", "data"];

  return (
    <div className="flex h-full min-h-screen flex-col" style={{ background: "var(--bg)", color: "var(--ink)" }}>
      <a className="skip" href="#map">
        {text.skip}
      </a>
      <header className="flex items-center gap-3 border-b px-3" style={{ height: 44, borderColor: "var(--line)", background: "var(--bg-2)" }}>
        <div className="min-w-0">
          <p className="text-[10px] uppercase tracking-[0.14em]" style={{ color: "var(--muted)" }}>{text.kicker}</p>
          <h1 className="truncate text-[14px] font-normal leading-none tracking-tight">Netcongestie NL</h1>
        </div>
        {!embed ? (
          <div role="tablist" aria-label="Sections" className="flex items-center gap-1">
            {tabs.map((item) => (
              <button
                key={item}
                type="button"
                role="tab"
                aria-selected={view === item}
                className="h-7 rounded-lg px-2.5 text-[13px]"
                style={{ background: view === item ? "var(--surface-2)" : "transparent" }}
                onClick={() => setView(item)}
              >
                {text[item]}
              </button>
            ))}
          </div>
        ) : null}
        <div className="ml-auto flex items-center gap-1">
          <button id="lang-toggle" type="button" className="h-7 rounded-lg border px-2 text-[12px]" style={{ borderColor: "var(--line)" }} onClick={() => setLang(lang === "en" ? "nl" : "en")}>
            {lang === "en" ? "NL" : "EN"}
          </button>
          <button
            id="theme-toggle"
            type="button"
            className="flex h-7 items-center gap-1 rounded-lg border px-2 text-[12px]"
            style={{ borderColor: "var(--line)" }}
            aria-pressed={dark}
            aria-label={dark ? text.themeToLight : text.themeToDark}
            onClick={toggleTheme}
          >
            {dark ? <Sun size={14} strokeWidth={1.5} aria-hidden /> : <Moon size={14} strokeWidth={1.5} aria-hidden />}
            {dark ? text.themeToLight : text.themeToDark}
          </button>
        </div>
      </header>
      {mapFile?.demo ? (
        <p className="border-b px-3 py-1.5 text-[12px]" style={{ borderColor: "var(--line)", color: "var(--muted)" }}>
          Demo excerpt, not the full country.
        </p>
      ) : null}
      {error ? <p className="px-3 py-2 text-[13px]">{text.failed} {error}</p> : null}
      {view === "map" || embed ? (
        <div className="flex min-h-0 flex-1 flex-col lg:flex-row">
          <aside className="flex max-h-[42vh] w-full shrink-0 flex-col gap-2 overflow-auto border-b p-3 lg:max-h-none lg:w-[280px] lg:border-b-0 lg:border-r" style={{ borderColor: "var(--line)", background: "var(--bg-2)" }}>
            <label className="text-[11px]" style={{ color: "var(--muted)" }} htmlFor="search">{text.search}</label>
            <input
              ref={searchRef}
              id="search"
              type="search"
              role="searchbox"
              aria-label={text.search}
              placeholder={text.searchPlaceholder}
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              className="h-8 w-full rounded-lg border bg-transparent px-2 text-[13px] outline-none"
              style={{ borderColor: "var(--line)" }}
            />
            {kind.kind === "pc6" ? <p className="text-[11px]" style={{ color: "var(--muted)" }}>{text.pc6}</p> : null}
            {addressNote ? <p className="text-[11px]" style={{ color: "var(--muted)" }}>{addressNote}</p> : null}
            <div className="grid grid-cols-2 gap-1">
              <button type="button" className="h-7 rounded-lg text-[13px]" style={chip(direction === "af")} onClick={() => setDirection("af")}>{text.offtake}</button>
              <button type="button" className="h-7 rounded-lg text-[13px]" style={chip(direction === "in")} onClick={() => setDirection("in")}>{text.feedin}</button>
            </div>
            <label className="text-[11px]" style={{ color: "var(--muted)" }} htmlFor="operator">{text.operator}</label>
            <select id="operator" className="h-8 rounded-lg border bg-transparent px-2 text-[13px]" style={{ borderColor: "var(--line)" }} value={operator} onChange={(event) => setOperator(event.target.value)}>
              <option value="all">{text.all}</option>
              {(mapFile?.operators ?? []).map((name) => <option key={name} value={name}>{name}</option>)}
            </select>
            <div className="grid grid-cols-2 gap-1 text-[12px]">
              <div className="rounded-lg border px-2 py-1.5" style={{ borderColor: "var(--line)" }}>
                <b className="block text-[14px] font-normal">{mapFile ? filtered.length : "..."}</b>
                <span style={{ color: "var(--muted)" }}>{text.points}</span>
              </div>
              <div className="rounded-lg border px-2 py-1.5" style={{ borderColor: "var(--line)" }}>
                <b className="block text-[14px] font-normal">{mapFile ? `${share}%` : "..."}</b>
                <span style={{ color: "var(--muted)" }}>{text.redShare}</span>
              </div>
            </div>
            <ul role="listbox" aria-label={text.search} className="flex flex-col gap-0.5">
              {!mapFile && !error ? <li className="text-[12px]" style={{ color: "var(--muted)" }}>{text.loading}</li> : null}
              {mapFile && shown.length === 0 ? <li className="text-[12px]" style={{ color: "var(--muted)" }}>{text.noMatch}</li> : null}
              {shown.map((point) => {
                const code = direction === "af" ? point.af : point.in;
                const active = selected?.pc4 === point.pc4 && selected.op === point.op;
                return (
                  <li key={point.pc4 + point.op}>
                    <button
                      type="button"
                      role="option"
                      aria-selected={active}
                      className="flex w-full items-center gap-2 rounded-lg px-2 py-1.5 text-left"
                      style={{ background: active ? "var(--surface-2)" : "transparent" }}
                      onClick={() => openPoint(point)}
                    >
                      <Dot code={code} />
                      <span className="min-w-0">
                        <span className="block text-[13px]">{point.pc4} {point.op}</span>
                        <span className="block text-[11px]" style={{ color: "var(--muted)" }}>{point.mun}</span>
                      </span>
                    </button>
                  </li>
                );
              })}
            </ul>
            <p className="text-[11px]" style={{ color: "var(--muted)" }}>{text.aggregate}</p>
          </aside>
          <div id="map" className="relative min-h-[48vh] flex-1 lg:min-h-0">
            <MapCanvas points={filtered} direction={direction} query={query.trim()} dark={dark} onSelect={openPoint} />
          </div>
          {selected ? (
            <Detail
              point={selected}
              direction={direction}
              text={text}
              history={history}
              onClose={closePoint}
            />
          ) : null}
        </div>
      ) : null}
      {view === "changes" && !embed ? <Changes text={text} history={history} /> : null}
      {view === "places" && !embed ? <Places text={text} aggregates={aggregates} onPick={(name) => { setQuery(name); setView("map"); }} /> : null}
      {view === "data" && !embed ? <DataView text={text} points={mapFile?.points ?? []} supplyNote={lang === "nl" ? supplyNoteNl : supplyNoteEn} /> : null}
    </div>
  );
}

const supplyNoteEn = "Queue, request count, capacity, and relief year come from voedingsgebieden.csv. They are published per supply area, not per postcode.";
const supplyNoteNl = "Wachtrij, aanvragen, capaciteit en oplosjaar komen uit voedingsgebieden.csv. Ze gelden per voedingsgebied, niet per postcode.";

function chip(on: boolean): { background: string; border: string } {
  return on
    ? { background: "var(--surface-2)", border: "1px solid var(--line)" }
    : { background: "transparent", border: "1px solid var(--line)" };
}

function Dot({ code }: { code: number | null }) {
  return <span className="inline-block h-2 w-2 shrink-0 rounded-full" style={{ background: COLOURS[String(code ?? "")] ?? COLOURS["-1"] }} aria-hidden />;
}

function formatMw(value: number | null | undefined): string {
  if (value === null || value === undefined || Number.isNaN(value)) return "n/a";
  const rounded = Math.round(value * 10) / 10;
  return `${Number.isInteger(rounded) ? String(rounded) : rounded.toFixed(1)} MW`;
}

function formatCount(value: number | null | undefined): string {
  if (value === null || value === undefined || Number.isNaN(value)) return "n/a";
  return String(Math.round(value));
}

function Detail({
  point,
  direction,
  text,
  history,
  onClose,
}: {
  point: Point;
  direction: "af" | "in";
  text: Copy;
  history: HistoryFile | null;
  onClose: () => void;
}) {
  const code = direction === "af" ? point.af : point.in;
  const recordId = `pc4:${point.pc4}:${point.op}:${direction === "af" ? "offtake" : "feed_in"}`;
  const events = history?.areas?.[recordId] ?? [];
  const queue = direction === "af" ? point.queue_mw_offtake : point.queue_mw_feed_in;
  const requests = direction === "af" ? point.queue_requests_offtake : point.queue_requests_feed_in;
  const relief = direction === "af" ? point.relief_year_offtake : point.relief_year_feed_in;
  const capacity = direction === "af" ? point.capacity_mw_offtake : point.capacity_mw_feed_in;
  const label = text.status[String(code ?? "")];
  return (
    <aside
      role="complementary"
      aria-label={text.detail}
      className="flex w-full shrink-0 flex-col gap-3 overflow-auto border-t p-3 lg:w-[320px] lg:border-l lg:border-t-0"
      style={{ borderColor: "var(--line)", background: "var(--bg-2)" }}
    >
      <div className="flex items-start justify-between gap-2">
        <div className="min-w-0">
          <h2 className="text-[14px] font-normal leading-snug">{point.pc4} {point.op}</h2>
          <p className="text-[11px]" style={{ color: "var(--muted)" }}>{point.mun}{point.prov ? `, ${point.prov}` : ""}</p>
        </div>
        <button type="button" className="h-7 shrink-0 rounded-lg border px-2 text-[12px]" style={{ borderColor: "var(--line)" }} onClick={onClose}>{text.close}</button>
      </div>
      <p className="flex items-center gap-2 text-[13px]"><Dot code={code} />{label}</p>
      {point.name ? <p className="text-[13px] leading-snug">{point.name}</p> : null}
      <p className="text-[11px]" style={{ color: "var(--muted)" }}>
        {point.supply_area_id ? `${text.supplyLinked} ${point.supply_area_id}. ` : `${text.supplyMissing} `}
        {text.indicative}
      </p>
      <dl className="grid grid-cols-2 gap-1 text-[12px]">
        <Stat label={text.queue} value={formatMw(queue)} />
        <Stat label={text.requests} value={formatCount(requests)} />
        <Stat label={text.capacity} value={formatMw(capacity)} />
        <Stat label={text.relief} value={relief === null || relief === undefined ? "n/a" : String(relief)} />
      </dl>
      <div className="h-2 overflow-hidden rounded-full" style={{ background: "var(--surface-2)" }}>
        <div className="h-full" style={{ width: code === null || code < 0 ? "8%" : `${((code + 1) / 4) * 100}%`, background: COLOURS[String(code ?? "")] ?? COLOURS["-1"] }} />
      </div>
      <p className="text-[12px]" style={{ color: "var(--muted)" }}>
        {events.length === 0 ? `${text.historyEmpty} ${history?.since ?? ""}.` : null}
      </p>
      {events.length > 0 ? (
        <ul className="flex flex-col gap-1 text-[12px]">
          {events.map((event, index) => (
            <li key={`${event.retrieved_at}-${index}`}>
              {event.retrieved_at}: {String(event.before_status ?? "")} {"->"} {String(event.after_status ?? "")}
            </li>
          ))}
        </ul>
      ) : null}
    </aside>
  );
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-lg border px-2 py-1.5" style={{ borderColor: "var(--line)" }}>
      <dt className="text-[11px]" style={{ color: "var(--muted)" }}>{label}</dt>
      <dd>{value}</dd>
    </div>
  );
}

function Changes({ text, history }: { text: Copy; history: HistoryFile | null }) {
  const rows = history?.month_changes ?? [];
  return (
    <main className="flex-1 overflow-auto p-4">
      <h2 className="text-[14px] font-normal">{text.changes} {history?.month}</h2>
      {rows.length === 0 ? (
        <div className="mt-4 max-w-xl rounded-xl border p-4" style={{ borderColor: "var(--line)", background: "var(--surface)" }}>
          <h3 className="text-[14px] font-normal">{text.emptyTitle}</h3>
          <p className="mt-1 text-[13px]" style={{ color: "var(--muted)" }}>{text.emptyBody}</p>
        </div>
      ) : (
        <table className="mt-3 w-full text-[13px]">
          <tbody>
            {rows.map((row, index) => (
              <tr key={`${row.id}-${index}`} className="border-b" style={{ borderColor: "var(--line)" }}>
                <td className="py-1.5">{row.area_id}</td>
                <td>{row.operator}</td>
                <td>{row.before_status} {"->"} {row.after_status}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </main>
  );
}

function Places({
  text,
  aggregates,
  onPick,
}: {
  text: Copy;
  aggregates: AggregatesFile | null;
  onPick: (name: string) => void;
}) {
  const [filter, setFilter] = useState("");
  const [sort, setSort] = useState<{ key: "name" | "grade" | "mean" | "areas"; dir: 1 | -1 }>({ key: "name", dir: 1 });
  const needle = fold(filter);
  const provinces = sortRows(aggregates?.provinces ?? [], sort, needle);
  const municipalities = sortRows(aggregates?.municipalities ?? [], sort, needle);
  return (
    <main className="flex-1 overflow-auto p-4">
      <h2 className="text-[14px] font-normal">{text.grades}</h2>
      <p className="mt-1 max-w-3xl text-[12px]" style={{ color: "var(--muted)" }}>{text.gradeMethod}</p>
      <input
        type="search"
        aria-label={text.filterPlaces}
        placeholder={text.filterPlaces}
        value={filter}
        onChange={(event) => setFilter(event.target.value)}
        className="mt-3 h-8 w-full max-w-sm rounded-lg border bg-transparent px-2 text-[13px]"
        style={{ borderColor: "var(--line)" }}
      />
      <GradeTable title={text.provinces} rows={provinces} text={text} sort={sort} setSort={setSort} onPick={onPick} />
      <GradeTable title={text.municipalities} rows={municipalities} text={text} sort={sort} setSort={setSort} onPick={onPick} />
    </main>
  );
}

function sortRows(
  rows: GradeRow[],
  sort: { key: "name" | "grade" | "mean" | "areas"; dir: 1 | -1 },
  needle: string,
): GradeRow[] {
  const order = ["A", "B", "C", "D", "E", "F"];
  const filtered = needle ? rows.filter((row) => fold(`${row.name} ${row.province ?? ""}`).includes(needle)) : rows;
  return [...filtered].sort((a, b) => {
    const dir = sort.dir;
    if (sort.key === "name") return a.name.localeCompare(b.name) * dir;
    if (sort.key === "areas") return (a.areas - b.areas) * dir;
    if (sort.key === "mean") return ((a.mean ?? 99) - (b.mean ?? 99)) * dir;
    return (order.indexOf(a.grade ?? "Z") - order.indexOf(b.grade ?? "Z")) * dir;
  });
}

function GradeTable({
  title,
  rows,
  text,
  sort,
  setSort,
  onPick,
}: {
  title: string;
  rows: GradeRow[];
  text: Copy;
  sort: { key: "name" | "grade" | "mean" | "areas"; dir: 1 | -1 };
  setSort: (value: { key: "name" | "grade" | "mean" | "areas"; dir: 1 | -1 }) => void;
  onPick: (name: string) => void;
}) {
  function header(key: "name" | "grade" | "mean" | "areas", label: string) {
    return (
      <button
        type="button"
        className="text-left text-[11px]"
        style={{ color: "var(--muted)" }}
        onClick={() => setSort({ key, dir: sort.key === key && sort.dir === 1 ? -1 : 1 })}
      >
        {label}
      </button>
    );
  }
  return (
    <section className="mt-4">
      <h3 className="mb-2 text-[13px] font-normal">{title}</h3>
      <div className="grid grid-cols-[1.4fr_70px_70px_1fr] gap-2 border-b py-1" style={{ borderColor: "var(--line)" }}>
        {header("name", text.name)}
        {header("grade", text.grade)}
        {header("mean", text.mean)}
        {header("areas", text.areas)}
      </div>
      {rows.map((row) => (
        <div key={`${title}-${row.name}-${row.province ?? ""}`} className="grid grid-cols-[1.4fr_70px_70px_1fr] items-center gap-2 border-b py-1.5 text-[13px]" style={{ borderColor: "var(--line)" }}>
          <button type="button" className="truncate text-left" onClick={() => onPick(row.name)}>{row.name}</button>
          <span>{row.grade ?? ""}</span>
          <span>{row.mean ?? ""}</span>
          <span className="flex items-center gap-2">
            <span className="h-1.5 flex-1 overflow-hidden rounded-full" style={{ background: "var(--surface-2)" }}>
              <span className="block h-full" style={{ width: `${((row.mean ?? 0) / 3) * 100}%`, background: GRADE_COLOUR[row.grade ?? ""] ?? "var(--muted)" }} />
            </span>
            <span className="w-8 text-[11px]" style={{ color: "var(--muted)" }}>{row.areas}</span>
          </span>
        </div>
      ))}
    </section>
  );
}

function DataView({ text, points, supplyNote }: { text: Copy; points: Point[]; supplyNote: string }) {
  const [copied, setCopied] = useState(false);
  const [report, setReport] = useState<string[][]>([]);
  const fileRef = useRef<HTMLInputElement | null>(null);
  const widget = `<iframe src="https://zkalinin41-png.github.io/netcongestie-nl/?embed=1" title="Netcongestie NL" width="100%" height="480" style="border:0"></iframe>`;
  return (
    <main className="flex flex-1 flex-col gap-3 overflow-auto p-4">
      <Card title={text.exports} body={text.exportsHint}>
        <p className="flex flex-wrap gap-3 text-[13px]">
          <a className="underline" href="api/export.geojson">GeoJSON</a>
          <a className="underline" href="api/export.csv">CSV</a>
          <a className="underline" href="api/latest.json">latest.json</a>
        </p>
      </Card>
      <Card title={text.feeds} body={text.feedsHint}>
        <p className="flex flex-wrap gap-3 text-[13px]">
          <a className="underline" href="alerts.xml">Atom</a>
          <a className="underline" href="api/alerts.json">JSON</a>
          <a className="underline" href="api/feeds/index.json">{text.source}</a>
        </p>
      </Card>
      <Card title={text.batch} body={text.batchHint}>
        <button type="button" className="h-8 rounded-lg border px-3 text-[13px]" style={{ borderColor: "var(--line)" }} onClick={() => fileRef.current?.click()}>{text.chooseFile}</button>
        <input
          ref={fileRef}
          className="sr-only"
          aria-label={text.batch}
          type="file"
          accept=".csv,text/csv"
          onChange={(event) => {
            const file = event.target.files?.[0];
            if (!file) return;
            void file.text().then((body) => setReport(screenLocal(body, points)));
          }}
        />
        {report.length > 1 ? <button type="button" className="ml-2 h-8 rounded-lg border px-3 text-[13px]" style={{ borderColor: "var(--line)" }} onClick={() => download(report)}>{text.download}</button> : null}
      </Card>
      <Card title={text.widget} body={text.embedHint}>
        <textarea className="h-16 w-full rounded-lg border bg-transparent p-2 text-[12px]" style={{ borderColor: "var(--line)" }} readOnly value={widget} aria-label={text.widget} />
        <button
          type="button"
          className="mt-2 h-8 rounded-lg border px-3 text-[13px]"
          style={{ borderColor: "var(--line)" }}
          onClick={() => {
            void navigator.clipboard?.writeText(widget).catch(() => undefined);
            setCopied(true);
          }}
        >
          {copied ? text.copied : text.copy}
        </button>
      </Card>
      <Card title={text.grades} body={text.gradeMethod}>
        <p className="text-[12px]" style={{ color: "var(--muted)" }}>{supplyNote}</p>
        <p className="mt-2 text-[13px]"><a className="underline" href="https://github.com/zkalinin41-png/netcongestie-nl/blob/main/docs/SOURCES.md">{text.source}</a></p>
      </Card>
    </main>
  );
}

function Card({ title, body, children }: { title: string; body: string; children: ReactNode }) {
  return (
    <section className="rounded-xl border p-3" style={{ borderColor: "var(--line)", background: "var(--surface)" }}>
      <h2 className="text-[14px] font-normal">{title}</h2>
      <p className="my-1 text-[12px]" style={{ color: "var(--muted)" }}>{body}</p>
      {children}
    </section>
  );
}

function screenLocal(body: string, points: Point[]): string[][] {
  const lines = body.split(/\r?\n/).filter((line) => line.trim());
  if (lines.length < 2) return [["note", "The screening file has no rows."]];
  const header = lines[0].split(/[;,]/).map((cell) => fold(cell.replace(/"/g, "")));
  const index = header.findIndex((name) => ["postcode", "pc4", "pc6", "address", "query"].includes(name));
  if (index < 0) return [["note", "Need a postcode column."]];
  const rows = [["input", "pc4", "operator", "status"]];
  for (const line of lines.slice(1)) {
    const cells = line.split(/[;,]/).map((cell) => cell.replace(/"/g, "").trim());
    const value = cells[index] ?? "";
    const parsed = classify(value);
    if (parsed.kind === "text") {
      rows.push([value, "", "", "No local postcode match."]);
      continue;
    }
    const hits = points.filter((point) => point.pc4 === parsed.key);
    if (!hits.length) rows.push([value, parsed.key, "", "Not in this snapshot."]);
    hits.forEach((point) => rows.push([value, point.pc4, point.op, String(point.af ?? "")]));
  }
  return rows;
}

function download(rows: string[][]) {
  const csv = rows.map((row) => row.map((cell) => `"${cell.replace(/"/g, '""')}"`).join(",")).join("\n");
  const blob = new Blob([csv], { type: "text/csv" });
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = "netcongestie-screen.csv";
  link.click();
  URL.revokeObjectURL(link.href);
}
