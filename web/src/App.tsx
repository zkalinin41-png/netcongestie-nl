import * as Dialog from "@radix-ui/react-dialog";
import * as Tabs from "@radix-ui/react-tabs";
import { Command } from "cmdk";
import { Moon, Sun } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

import { MapCanvas } from "@/components/MapCanvas";
import { Button, Card, Input } from "@/components/ui";
import { copy, type Lang } from "@/lib/i18n";
import { COLOURS, type AggregatesFile, type HistoryFile, type MapFile, type Point, type SupplyFile } from "@/lib/types";
import { apiUrl, classify, fold } from "@/lib/utils";

type View = "map" | "changes" | "places" | "data";

export function App() {
  const params = new URLSearchParams(window.location.search);
  const embed = params.get("embed") === "1";
  const [lang, setLang] = useState<Lang>(params.get("lang") === "nl" ? "nl" : "en");
  const [dark, setDark] = useState(() => document.documentElement.classList.contains("dark"));
  const [view, setView] = useState<View>("map");
  const [query, setQuery] = useState(params.get("q") ?? "");
  const [direction, setDirection] = useState<"af" | "in">("af");
  const [operator, setOperator] = useState("all");
  const [palette, setPalette] = useState(false);
  const [selected, setSelected] = useState<Point | null>(null);
  const [mapFile, setMapFile] = useState<MapFile | null>(null);
  const [history, setHistory] = useState<HistoryFile | null>(null);
  const [aggregates, setAggregates] = useState<AggregatesFile | null>(null);
  const [supply, setSupply] = useState<SupplyFile | null>(null);
  const [error, setError] = useState("");
  const [addressNote, setAddressNote] = useState("");
  const text = copy(lang);

  function openPoint(point: Point) {
    setSelected(point);
    const next = `#area=${encodeURIComponent(`pc4:${point.pc4}:${point.op}`)}`;
    if (window.location.hash !== next) {
      const path = `${window.location.pathname}${window.location.search}`;
      window.history.replaceState(null, "", `${path}${next}`);
    }
  }

  function closePoint() {
    setSelected(null);
    if (window.location.hash.startsWith("#area=")) {
      window.history.replaceState(null, "", `${window.location.pathname}${window.location.search}`);
    }
  }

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
    if (point) setSelected(point);
  }, [mapFile]);

  useEffect(() => {
    document.documentElement.lang = lang === "nl" ? "nl" : "en";
    localStorage.setItem("lang", lang);
  }, [lang]);

  useEffect(() => {
    function onKey(event: KeyboardEvent) {
      if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k") {
        event.preventDefault();
        setPalette(true);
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
      fetch(apiUrl("api/supply.json")).then((response) => (response.ok ? response.json() : null)),
    ])
      .then(([map, historyFile, grades, supplyFile]) => {
        if (cancelled) return;
        setMapFile(map);
        setHistory(historyFile as HistoryFile | null);
        setAggregates(grades as AggregatesFile | null);
        setSupply(supplyFile as SupplyFile | null);
      })
      .catch((reason: unknown) => {
        if (!cancelled) setError(reason instanceof Error ? reason.message : text.failed);
      });
    return () => {
      cancelled = true;
    };
  }, [text.failed]);

  const filtered = useMemo(() => {
    const points = mapFile?.points ?? [];
    const kind = classify(query);
    const needle = kind.kind === "text" ? kind.key : kind.key;
    return points.filter((point) => {
      if (operator !== "all" && point.op !== operator) return false;
      const code = direction === "af" ? point.af : point.in;
      if (code === null || code === undefined) return false;
      if (!query.trim()) return true;
      if (kind.kind === "pc4" || kind.kind === "pc6") return point.pc4 === kind.key;
      const hay = fold(`${point.pc4} ${point.mun ?? ""} ${point.prov ?? ""} ${point.name ?? ""} ${point.op}`);
      return hay.includes(needle);
    });
  }, [mapFile, query, operator, direction]);

  useEffect(() => {
    const kind = classify(query);
    if (kind.kind !== "text" || kind.key.length < 3 || filtered.length > 0 || !mapFile) {
      setAddressNote("");
      return;
    }
    const handle = window.setTimeout(() => {
      const url = "https://api.pdok.nl/bzk/locatieserver/search/v3_1/free?rows=1&q=" + encodeURIComponent(query.trim());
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

  const shown = filtered.slice(0, 8);
  const red = filtered.filter((point) => String(direction === "af" ? point.af : point.in) === "3").length;
  const share = filtered.length ? Math.round((100 * red) / filtered.length) : 0;
  const kind = classify(query);

  return (
    <div className="flex h-full min-h-screen flex-col bg-paper text-ink">
      <a className="skip" href="#map">
        {text.skip}
      </a>
      <header className="bg-header text-header-ink">
        <div className="flex flex-wrap items-center justify-between gap-3 px-4 py-3">
          <div>
            <p className="text-[0.68rem] uppercase tracking-[0.16em] text-[#c9ddd4]">{text.kicker}</p>
            <h1 className="font-serif text-2xl leading-none">Netcongestie NL</h1>
            <p className="text-sm text-[#d7e4de]">{text.tagline}</p>
          </div>
          <div className="flex items-center gap-2">
            <Button id="lang-toggle" variant="outline" className="border-white/30 bg-transparent text-header-ink" onClick={() => setLang(lang === "en" ? "nl" : "en")}>
              {lang === "en" ? "NL" : "EN"}
            </Button>
            <Button id="theme-toggle" variant="outline" className="border-white/30 bg-transparent text-header-ink" aria-pressed={dark} aria-label={dark ? text.themeToLight : text.themeToDark} onClick={toggleTheme}>
              {dark ? <Sun size={16} aria-hidden /> : <Moon size={16} aria-hidden />}
              {dark ? text.themeToLight : text.themeToDark}
            </Button>
          </div>
        </div>
        <div className="flex h-1" aria-hidden>
          <span className="flex-1 bg-[#3d8b5f]" />
          <span className="flex-1 bg-[#d4a017]" />
          <span className="flex-1 bg-[#d46a1e]" />
          <span className="flex-1 bg-[#c83b2e]" />
        </div>
      </header>
      {mapFile?.demo ? (
        <p className="bg-[#f3d48a] px-4 py-2 text-sm text-[#3d2e08]">
          Demo excerpt, not the full country. {mapFile.demo_note}
        </p>
      ) : null}
      {!embed ? (
        <Tabs.Root value={view} onValueChange={(value) => setView(value as View)}>
          <Tabs.List className="flex gap-1 overflow-x-auto border-b border-line bg-panel px-3 py-2" aria-label="Sections">
            {(["map", "changes", "places", "data"] as const).map((item) => (
              <Tabs.Trigger key={item} value={item} className="rounded-md px-3 py-1.5 text-sm data-[state=active]:bg-header data-[state=active]:text-header-ink">
                {text[item]}
              </Tabs.Trigger>
            ))}
          </Tabs.List>
        </Tabs.Root>
      ) : null}
      {error ? <p className="px-4 py-3 text-sm">{text.failed} {error}</p> : null}
      {(embed || view === "map") && (
        <div className="flex min-h-0 flex-1 flex-col lg:flex-row">
          <aside className="flex max-h-[48vh] flex-col gap-3 overflow-auto border-line p-4 lg:max-h-none lg:w-[22rem] lg:border-r">
            <label className="text-xs uppercase tracking-wide text-muted" htmlFor="search">
              {text.search}
            </label>
            <Input
              id="search"
              type="search"
              role="searchbox"
              aria-label={text.search}
              placeholder={text.searchPlaceholder}
              value={query}
              onChange={(event) => setQuery(event.target.value)}
            />
            <Button variant="outline" onClick={() => setPalette(true)}>
              {text.command}
              <span className="text-xs text-muted">Ctrl K</span>
            </Button>
            {kind.kind === "pc6" ? <p className="text-sm text-muted">{text.pc6}</p> : null}
            {addressNote ? <p className="text-sm text-muted">{addressNote}</p> : null}
            <div className="grid grid-cols-2 gap-2">
              <button type="button" className={chip(direction === "af")} onClick={() => setDirection("af")}>{text.offtake}</button>
              <button type="button" className={chip(direction === "in")} onClick={() => setDirection("in")}>{text.feedin}</button>
            </div>
            <label className="text-xs uppercase tracking-wide text-muted" htmlFor="operator">{text.operator}</label>
            <select id="operator" className="h-10 rounded-md border border-line bg-panel px-2 text-sm" value={operator} onChange={(event) => setOperator(event.target.value)}>
              <option value="all">{text.all}</option>
              {(mapFile?.operators ?? []).map((name) => (
                <option key={name} value={name}>{name}</option>
              ))}
            </select>
            <div className="grid grid-cols-2 gap-2">
              <Card className="p-3">
                <b className="block text-xl">{mapFile ? filtered.length : "..."}</b>
                <span className="text-xs text-muted">{text.points}</span>
              </Card>
              <Card className="p-3">
                <b className="block text-xl">{mapFile ? `${share}%` : "..."}</b>
                <span className="text-xs text-muted">{text.redShare}</span>
              </Card>
            </div>
            <p className="text-xs uppercase tracking-wide text-muted" id="results-label">{text.results}</p>
            <ul role="listbox" aria-labelledby="results-label" className="flex flex-col gap-1">
              {mapFile && shown.length === 0 ? <li className="text-sm text-muted">{text.noMatch}</li> : null}
              {!mapFile && !error ? <li className="text-sm text-muted">{text.loading}</li> : null}
              {shown.map((point) => (
                <li key={point.pc4 + point.op}>
                  <button type="button" role="option" aria-selected={selected?.pc4 === point.pc4 && selected.op === point.op} className="flex w-full items-center gap-2 rounded-md border border-line bg-panel px-2 py-1.5 text-left text-sm" onClick={() => openPoint(point)}>
                    <Swatch code={direction === "af" ? point.af : point.in} />
                    <span>{point.pc4} {point.op}</span>
                    <span className="truncate text-muted">{point.mun}</span>
                  </button>
                </li>
              ))}
            </ul>
            <p className="text-sm text-muted">{text.aggregate}</p>
            <p className="text-sm text-muted">{text.indicative}</p>
          </aside>
          <div id="map" className="min-h-[52vh] flex-1 lg:min-h-0">
            <MapCanvas points={filtered} direction={direction} query={query.trim()} onSelect={openPoint} />
          </div>
        </div>
      )}
      {view === "changes" && !embed ? <Changes text={text} history={history} /> : null}
      {view === "places" && !embed ? <Places text={text} aggregates={aggregates} onPick={(name) => { setQuery(name); setView("map"); }} /> : null}
      {view === "data" && !embed ? <DataView text={text} aggregates={aggregates} supply={supply} points={mapFile?.points ?? []} /> : null}
      <AreaSheet point={selected} direction={direction} text={text} history={history} onClose={closePoint} />
      <CommandPalette open={palette} text={text} points={mapFile?.points ?? []} onClose={() => setPalette(false)} onPick={(point) => { openPoint(point); setQuery(point.pc4); setPalette(false); setView("map"); }} />
    </div>
  );
}

function chip(on: boolean): string {
  return on
    ? "h-9 rounded-md bg-header text-sm text-header-ink"
    : "h-9 rounded-md border border-line bg-panel text-sm";
}

function Swatch({ code }: { code: number | null }) {
  return <span className="inline-block h-3 w-3 rounded-full" style={{ background: COLOURS[String(code)] ?? COLOURS["-1"] }} aria-hidden />;
}

function AreaSheet({
  point,
  direction,
  text,
  history,
  onClose,
}: {
  point: Point | null;
  direction: "af" | "in";
  text: ReturnType<typeof copy>;
  history: HistoryFile | null;
  onClose: () => void;
}) {
  const code = point ? (direction === "af" ? point.af : point.in) : null;
  const recordId = point ? `pc4:${point.pc4}:${point.op}:${direction === "af" ? "offtake" : "feed_in"}` : "";
  const events = history?.areas?.[recordId] ?? [];
  const chart = events.length
    ? events.map((event, index) => ({ label: String(index + 1), code: event.after_code ?? 0 }))
    : [{ label: "Now", code: code ?? 0 }];
  const queue = direction === "af" ? point?.queue_mw_offtake : point?.queue_mw_feed_in;
  const requests = direction === "af" ? point?.queue_requests_offtake : point?.queue_requests_feed_in;
  const relief = direction === "af" ? point?.relief_year_offtake : point?.relief_year_feed_in;
  const capacity = direction === "af" ? point?.capacity_mw_offtake : point?.capacity_mw_feed_in;
  return (
    <Dialog.Root open={point !== null} onOpenChange={(open) => { if (!open) onClose(); }}>
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 bg-black/40" />
        <Dialog.Content className="fixed inset-y-0 right-0 flex w-full max-w-md flex-col gap-3 overflow-auto bg-panel p-5 shadow-[var(--shadow)]">
          <Dialog.Title className="font-serif text-2xl">{point?.pc4} {point?.op}</Dialog.Title>
          <Dialog.Description className="text-sm text-muted">
            {point?.mun} {point?.prov ? `, ${point.prov}` : ""}
          </Dialog.Description>
          <p className="flex items-center gap-2 text-sm">
            <Swatch code={code} />
            {text.status[String(code)]}
          </p>
          <p className="text-sm">{point?.name}</p>
          {point?.supply_area_id ? (
            <p className="text-sm text-muted">{text.supplyLinked} {point.supply_area_id}. {text.indicative}</p>
          ) : (
            <p className="text-sm text-muted">{text.supplyMissing}</p>
          )}
          <dl className="grid grid-cols-2 gap-2 text-sm">
            <Stat label={text.queue} value={queue} />
            <Stat label={text.requests} value={requests} />
            <Stat label={text.capacity} value={capacity} />
            <Stat label={text.relief} value={relief} />
          </dl>
          <p className="text-sm text-muted">
            {events.length ? "" : `${text.historyEmpty} ${history?.since ?? ""}.`}
          </p>
          <div className="h-40">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chart}>
                <XAxis dataKey="label" />
                <YAxis domain={[-1, 3]} allowDecimals={false} />
                <Tooltip />
                <Bar dataKey="code" fill="#0c5c48" />
              </BarChart>
            </ResponsiveContainer>
          </div>
          <Dialog.Close className="h-9 rounded-md border border-line px-3 text-sm">{text.close}</Dialog.Close>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}

function Stat({ label, value }: { label: string; value: number | null | undefined }) {
  return (
    <div className="rounded-md border border-line p-2">
      <dt className="text-xs text-muted">{label}</dt>
      <dd>{value === null || value === undefined ? "n/a" : value}</dd>
    </div>
  );
}

function Changes({ text, history }: { text: ReturnType<typeof copy>; history: HistoryFile | null }) {
  const rows = history?.month_changes ?? [];
  return (
    <main className="flex-1 overflow-auto p-4">
      <h2 className="font-serif text-2xl">{text.changes} {history?.month}</h2>
      <p className="mb-3 text-sm text-muted">{history?.note}</p>
      {rows.length === 0 ? <p>{text.monthEmpty}</p> : (
        <table className="w-full border-collapse text-sm">
          <thead>
            <tr className="border-b border-line text-left">
              <th className="py-2">Area</th>
              <th>Operator</th>
              <th>Change</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row, index) => (
              <tr key={`${row.id}-${index}`} className="border-b border-line">
                <td className="py-2">{row.area_id}</td>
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
  text: ReturnType<typeof copy>;
  aggregates: AggregatesFile | null;
  onPick: (name: string) => void;
}) {
  return (
    <main className="flex-1 overflow-auto p-4">
      <h2 className="font-serif text-2xl">{text.grades}</h2>
      <p className="mb-4 max-w-3xl text-sm text-muted">{aggregates?.method}</p>
      <GradeTable title={text.provinces} rows={aggregates?.provinces ?? []} onPick={onPick} />
      <GradeTable title={text.municipalities} rows={(aggregates?.municipalities ?? []).slice(0, 40)} onPick={onPick} />
    </main>
  );
}

function GradeTable({ title, rows, onPick }: { title: string; rows: AggregatesFile["provinces"]; onPick: (name: string) => void }) {
  return (
    <section className="mb-6">
      <h3 className="mb-2 font-serif text-xl">{title}</h3>
      <table className="w-full border-collapse text-sm">
        <thead>
          <tr className="border-b border-line text-left">
            <th className="py-2">Name</th>
            <th>Grade</th>
            <th>Mean</th>
            <th>Areas</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={`${title}-${row.name}-${row.province ?? ""}`} className="border-b border-line">
              <td className="py-2">
                <button type="button" className="underline" onClick={() => onPick(row.name)}>{row.name}</button>
              </td>
              <td>{row.grade ?? ""}</td>
              <td>{row.mean ?? ""}</td>
              <td>{row.areas}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}

function DataView({
  text,
  aggregates,
  supply,
  points,
}: {
  text: ReturnType<typeof copy>;
  aggregates: AggregatesFile | null;
  supply: SupplyFile | null;
  points: Point[];
}) {
  const [report, setReport] = useState<string[][]>([]);
  const widget = `<iframe src="https://zkalinin41-png.github.io/netcongestie-nl/?embed=1" title="Netcongestie NL" width="100%" height="480" style="border:0"></iframe>`;
  return (
    <main className="flex flex-1 flex-col gap-4 overflow-auto p-4">
      <Card>
        <h2 className="font-serif text-xl">{text.exports}</h2>
        <p className="mt-2 flex flex-wrap gap-3 text-sm">
          <a className="underline" href="api/export.geojson">GeoJSON</a>
          <a className="underline" href="api/export.csv">CSV</a>
          <a className="underline" href="api/latest.json">latest.json</a>
        </p>
      </Card>
      <Card>
        <h2 className="font-serif text-xl">{text.feeds}</h2>
        <p className="mt-2 flex flex-wrap gap-3 text-sm">
          <a className="underline" href="alerts.xml">Atom</a>
          <a className="underline" href="api/alerts.json">JSON</a>
          <a className="underline" href="api/feeds/index.json">Index</a>
        </p>
      </Card>
      <Card>
        <h2 className="font-serif text-xl">{text.batch}</h2>
        <p className="my-2 text-sm text-muted">{text.batchHint}</p>
        <input
          aria-label={text.batch}
          type="file"
          accept=".csv,text/csv"
          onChange={(event) => {
            const file = event.target.files?.[0];
            if (!file) return;
            void file.text().then((body) => setReport(screenLocal(body, points)));
          }}
        />
        {report.length > 0 ? (
          <>
            <table className="mt-3 w-full text-sm">
              <tbody>
                {report.slice(0, 12).map((row, index) => (
                  <tr key={index} className="border-b border-line">
                    {row.slice(0, 4).map((cell, cellIndex) => <td key={cellIndex} className="py-1 pr-3">{cell}</td>)}
                  </tr>
                ))}
              </tbody>
            </table>
            <Button className="mt-3" onClick={() => download(report)}>{text.download}</Button>
          </>
        ) : null}
      </Card>
      <Card>
        <h2 className="font-serif text-xl">{text.widget}</h2>
        <textarea className="mt-2 h-20 w-full rounded-md border border-line bg-paper p-2 text-xs" readOnly value={widget} aria-label={text.widget} />
      </Card>
      <Card>
        <h2 className="font-serif text-xl">{text.grades}</h2>
        <p className="text-sm text-muted">{aggregates?.method}</p>
        <p className="mt-2 text-sm text-muted">{supply?.note}</p>
        <p className="mt-3 text-sm">
          <a className="underline" href="https://github.com/zkalinin41-png/netcongestie-nl/blob/main/docs/SOURCES.md">{text.source}</a>
        </p>
      </Card>
    </main>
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
    hits.forEach((point) => rows.push([value, point.pc4, point.op, String(point.af)]));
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

function CommandPalette({
  open,
  text,
  points,
  onClose,
  onPick,
}: {
  open: boolean;
  text: ReturnType<typeof copy>;
  points: Point[];
  onClose: () => void;
  onPick: (point: Point) => void;
}) {
  const [value, setValue] = useState("");
  const matches = useMemo(() => {
    const needle = fold(value);
    if (!needle) return points.slice(0, 8);
    return points.filter((point) => fold(`${point.pc4} ${point.mun ?? ""} ${point.op} ${point.name ?? ""}`).includes(needle)).slice(0, 12);
  }, [points, value]);
  return (
    <Dialog.Root open={open} onOpenChange={(next) => { if (!next) onClose(); }}>
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 bg-black/40" />
        <Dialog.Content className="fixed left-1/2 top-24 w-[min(32rem,calc(100%-2rem))] -translate-x-1/2 rounded-lg border border-line bg-panel p-3 shadow-[var(--shadow)]" aria-describedby={undefined}>
          <Dialog.Title className="sr-only">{text.command}</Dialog.Title>
          <Command label={text.command} shouldFilter={false}>
            <Command.Input value={value} onValueChange={setValue} placeholder={text.searchPlaceholder} className="h-10 w-full bg-transparent text-sm outline-none" />
            <Command.List className="mt-2 max-h-64 overflow-auto">
              <Command.Empty className="px-2 py-3 text-sm text-muted">{text.noMatch}</Command.Empty>
              {matches.map((point) => (
                <Command.Item key={point.pc4 + point.op} value={`${point.pc4} ${point.op}`} className="cursor-pointer rounded-md px-2 py-1.5 text-sm aria-selected:bg-paper" onSelect={() => onPick(point)}>
                  {point.pc4} {point.op} <span className="text-muted">{point.mun}</span>
                </Command.Item>
              ))}
            </Command.List>
          </Command>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
