export type Lang = "en" | "nl";

export type Copy = {
  skip: string;
  kicker: string;
  search: string;
  searchPlaceholder: string;
  offtake: string;
  feedin: string;
  operator: string;
  all: string;
  themeToDark: string;
  themeToLight: string;
  noMatch: string;
  loading: string;
  failed: string;
  pc6: string;
  addressSearching: string;
  addressFailed: string;
  points: string;
  redShare: string;
  aggregate: string;
  indicative: string;
  map: string;
  changes: string;
  places: string;
  data: string;
  historyEmpty: string;
  emptyTitle: string;
  emptyBody: string;
  supplyMissing: string;
  supplyLinked: string;
  queue: string;
  requests: string;
  relief: string;
  capacity: string;
  close: string;
  detail: string;
  filterPlaces: string;
  name: string;
  grade: string;
  mean: string;
  areas: string;
  batch: string;
  batchHint: string;
  download: string;
  chooseFile: string;
  widget: string;
  embedHint: string;
  copy: string;
  copied: string;
  grades: string;
  provinces: string;
  municipalities: string;
  exports: string;
  exportsHint: string;
  feeds: string;
  feedsHint: string;
  source: string;
  gradeMethod: string;
  status: Record<string, string>;
};

const en: Copy = {
  skip: "Skip to map",
  kicker: "Public dataset",
  search: "Postcode, place, or address",
  searchPlaceholder: "7471, Goor, or an address",
  offtake: "Offtake",
  feedin: "Feed-in",
  operator: "Operator",
  all: "All operators",
  themeToDark: "Dark mode",
  themeToLight: "Light mode",
  noMatch: "No areas match this search.",
  loading: "Loading the public snapshot.",
  failed: "The snapshot could not be loaded.",
  pc6: "This postcode6 uses the postcode4 rollup: the highest PC6 colour, not one address.",
  addressSearching: "Asking PDOK Locatieserver.",
  addressFailed: "Address search needs a network connection to PDOK. Postcode search works offline.",
  points: "Areas on the map",
  redShare: "Red in this view",
  aggregate: "Each dot is a postcode4 area. The colour is the highest PC6 colour for that operator.",
  indicative: "Indicative only. Not a confirmation of transport capacity.",
  map: "Map",
  changes: "Changes",
  places: "Places",
  data: "Data",
  historyEmpty: "No colour change recorded since",
  emptyTitle: "No colour changes yet",
  emptyBody:
    "The log starts at the first snapshot. A row appears here when an area changes colour. Until then, the colour on the map is the only published measurement.",
  supplyMissing:
    "This postcode name has no supply-area code, so queue and relief year are not shown. They are published per supply area.",
  supplyLinked: "Queue and relief year are for supply area",
  queue: "Queue",
  requests: "Requests",
  relief: "Expected relief",
  capacity: "Published capacity",
  close: "Close",
  detail: "Area detail",
  filterPlaces: "Filter places",
  name: "Name",
  grade: "Grade",
  mean: "Mean",
  areas: "Areas",
  batch: "Batch CSV",
  batchHint: "A column named postcode, pc4, pc6, or address. Addresses use PDOK when you are online.",
  download: "Download report",
  chooseFile: "Choose a CSV",
  widget: "Embed",
  embedHint: "Paste this into a page. The map stays read-only.",
  copy: "Copy",
  copied: "Copied",
  grades: "Grades",
  provinces: "Provinces",
  municipalities: "Municipalities",
  exports: "Exports",
  exportsHint: "Download the points as GeoJSON or CSV, or read the full snapshot.",
  feeds: "Feeds",
  feedsHint: "Colour changes as Atom or JSON, plus a feed per operator and per postcode.",
  source: "Sources and licences",
  gradeMethod:
    "This grade is not an official score. For each postcode4 and operator, offtake is weighted transparent 0, yellow 1, orange 2, red 3. No-information rows are left out. The mean is A below 0.50, B below 1.25, C below 1.75, D below 2.25, E below 2.75, and F from 2.75. A province mean uses its postcode areas, so a small municipality does not count as much as a large one.",
  status: {
    "-1": "No information",
    "0": "Transparent",
    "1": "Yellow",
    "2": "Orange",
    "3": "Red",
  },
};

const nl: Copy = {
  skip: "Naar de kaart",
  kicker: "Open dataset",
  search: "Postcode, plaats of adres",
  searchPlaceholder: "7471, Goor of een adres",
  offtake: "Afname",
  feedin: "Invoeding",
  operator: "Netbeheerder",
  all: "Alle netbeheerders",
  themeToDark: "Donkere weergave",
  themeToLight: "Lichte weergave",
  noMatch: "Geen gebieden bij deze zoekopdracht.",
  loading: "De openbare momentopname wordt geladen.",
  failed: "De momentopname kon niet worden geladen.",
  pc6: "Deze postcode6 gebruikt de postcode4-samenvoeging: de hoogste PC6-kleur, niet een adres.",
  addressSearching: "PDOK Locatieserver wordt geraadpleegd.",
  addressFailed: "Adreszoeken heeft een netwerkverbinding met PDOK nodig. Postcodes werken offline.",
  points: "Gebieden op de kaart",
  redShare: "Rood in deze weergave",
  aggregate: "Elke stip is een postcode4-gebied. De kleur is de hoogste PC6-kleur van die netbeheerder.",
  indicative: "Alleen indicatief. Geen bevestiging van transportcapaciteit.",
  map: "Kaart",
  changes: "Wijzigingen",
  places: "Plaatsen",
  data: "Gegevens",
  historyEmpty: "Geen kleurwijziging sinds",
  emptyTitle: "Nog geen kleurwijzigingen",
  emptyBody:
    "Het logboek begint bij de eerste momentopname. Een rij verschijnt hier wanneer een gebied van kleur verandert. Tot die tijd is de kleur op de kaart de enige meting.",
  supplyMissing:
    "In de naam van deze postcode staat geen voedingsgebiedcode, dus wachtrij en oplosjaar ontbreken. Die cijfers staan per voedingsgebied.",
  supplyLinked: "Wachtrij en oplosjaar horen bij voedingsgebied",
  queue: "Wachtrij",
  requests: "Aanvragen",
  relief: "Verwacht oplosjaar",
  capacity: "Gepubliceerde capaciteit",
  close: "Sluiten",
  detail: "Gebiedsdetail",
  filterPlaces: "Filter plaatsen",
  name: "Naam",
  grade: "Cijfer",
  mean: "Gemiddelde",
  areas: "Gebieden",
  batch: "CSV-lijst",
  batchHint: "Een kolom postcode, pc4, pc6 of address. Adressen gaan via PDOK als u online bent.",
  download: "Rapport downloaden",
  chooseFile: "Kies een CSV",
  widget: "Insluiten",
  embedHint: "Plak dit in een pagina. De kaart blijft alleen-lezen.",
  copy: "Kopieer",
  copied: "Gekopieerd",
  grades: "Cijfers",
  provinces: "Provincies",
  municipalities: "Gemeenten",
  exports: "Uitvoer",
  exportsHint: "Download de punten als GeoJSON of CSV, of lees de volledige momentopname.",
  feeds: "Meldingen",
  feedsHint: "Kleurwijzigingen als Atom of JSON, plus een feed per netbeheerder en per postcode.",
  source: "Bronnen en licenties",
  gradeMethod:
    "Dit cijfer is geen officiële score. Per postcode4 en netbeheerder telt afname: transparant 0, geel 1, oranje 2, rood 3. Geen informatie telt niet mee. Het gemiddelde is A onder 0,50, B onder 1,25, C onder 1,75, D onder 2,25, E onder 2,75 en F vanaf 2,75. Een provincie is het gemiddelde van haar postcodegebieden, niet van haar gemeenten.",
  status: {
    "-1": "Geen informatie",
    "0": "Transparant",
    "1": "Geel",
    "2": "Oranje",
    "3": "Rood",
  },
};

export function copy(lang: Lang): Copy {
  return lang === "nl" ? nl : en;
}
