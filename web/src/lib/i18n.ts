export type Lang = "en" | "nl";

export type Copy = {
  skip: string;
  kicker: string;
  tagline: string;
  search: string;
  searchPlaceholder: string;
  direction: string;
  offtake: string;
  feedin: string;
  operator: string;
  all: string;
  themeToDark: string;
  themeToLight: string;
  results: string;
  noMatch: string;
  loading: string;
  failed: string;
  pc6: string;
  addressSearching: string;
  addressFailed: string;
  points: string;
  redShare: string;
  legend: string;
  aggregate: string;
  indicative: string;
  map: string;
  changes: string;
  places: string;
  data: string;
  monthEmpty: string;
  historyEmpty: string;
  supplyMissing: string;
  supplyLinked: string;
  queue: string;
  requests: string;
  relief: string;
  capacity: string;
  close: string;
  command: string;
  batch: string;
  batchHint: string;
  download: string;
  widget: string;
  grades: string;
  provinces: string;
  municipalities: string;
  exports: string;
  feeds: string;
  source: string;
  status: Record<string, string>;
};

const en: Copy = {
  skip: "Skip to map",
  kicker: "Public dataset",
  tagline: "Indicative grid congestion from public sources.",
  search: "Postcode, place, or address",
  searchPlaceholder: "7471, Goor, or an address",
  direction: "Direction",
  offtake: "Offtake",
  feedin: "Feed-in",
  operator: "Operator",
  all: "All operators",
  themeToDark: "Dark mode",
  themeToLight: "Light mode",
  results: "Matches",
  noMatch: "No areas match this search.",
  loading: "Loading the public snapshot.",
  failed: "The snapshot could not be loaded.",
  pc6: "This postcode6 uses the postcode4 rollup: the highest PC6 colour, not one address.",
  addressSearching: "Asking PDOK Locatieserver.",
  addressFailed: "Address search needs a network connection to PDOK. Postcode search works offline.",
  points: "Areas on the map",
  redShare: "Red in this view",
  legend: "Colour code",
  aggregate: "Each dot is a postcode4 area. The colour is the highest PC6 colour for that operator.",
  indicative: "Indicative only. Not a confirmation of transport capacity.",
  map: "Map",
  changes: "Changes",
  places: "Places",
  data: "Data",
  monthEmpty: "No colour changes recorded this month.",
  historyEmpty: "No colour change recorded since",
  supplyMissing: "This postcode has no supply-area code in the published name, so queue and relief year are not shown on the dot. They are listed per supply area under Data.",
  supplyLinked: "Queue and relief year are for supply area",
  queue: "Queue",
  requests: "Requests",
  relief: "Expected relief",
  capacity: "Published capacity",
  close: "Close",
  command: "Search areas",
  batch: "Batch CSV",
  batchHint: "A column named postcode, pc4, pc6, or address. Addresses use PDOK when you are online.",
  download: "Download report",
  widget: "Embed",
  grades: "Grades",
  provinces: "Provinces",
  municipalities: "Municipalities",
  exports: "Exports",
  feeds: "Feeds",
  source: "Sources and licences",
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
  tagline: "Indicatieve netcongestie uit openbare bronnen.",
  search: "Postcode, plaats of adres",
  searchPlaceholder: "7471, Goor of een adres",
  direction: "Richting",
  offtake: "Afname",
  feedin: "Invoeding",
  operator: "Netbeheerder",
  all: "Alle netbeheerders",
  themeToDark: "Donkere weergave",
  themeToLight: "Lichte weergave",
  results: "Resultaten",
  noMatch: "Geen gebieden bij deze zoekopdracht.",
  loading: "De openbare momentopname wordt geladen.",
  failed: "De momentopname kon niet worden geladen.",
  pc6: "Deze postcode6 gebruikt de postcode4-samenvoeging: de hoogste PC6-kleur, niet een adres.",
  addressSearching: "PDOK Locatieserver wordt geraadpleegd.",
  addressFailed: "Adreszoeken heeft een netwerkverbinding met PDOK nodig. Postcodes werken offline.",
  points: "Gebieden op de kaart",
  redShare: "Rood in deze weergave",
  legend: "Kleurcode",
  aggregate: "Elke stip is een postcode4-gebied. De kleur is de hoogste PC6-kleur van die netbeheerder.",
  indicative: "Alleen indicatief. Geen bevestiging van transportcapaciteit.",
  map: "Kaart",
  changes: "Wijzigingen",
  places: "Gebieden",
  data: "Data",
  monthEmpty: "Geen kleurwijzigingen in deze maand.",
  historyEmpty: "Geen kleurwijziging sinds",
  supplyMissing: "Bij deze postcode staat geen voedingsgebiedcode in de naam, dus wachtrij en oplosjaar staan niet op de stip. Ze staan per voedingsgebied onder Data.",
  supplyLinked: "Wachtrij en oplosjaar horen bij voedingsgebied",
  queue: "Wachtrij",
  requests: "Aanvragen",
  relief: "Verwacht oplosjaar",
  capacity: "Gepubliceerde capaciteit",
  close: "Sluiten",
  command: "Gebieden zoeken",
  batch: "CSV-lijst",
  batchHint: "Een kolom postcode, pc4, pc6 of address. Adressen gaan via PDOK als u online bent.",
  download: "Rapport downloaden",
  widget: "Insluiten",
  grades: "Cijfers",
  provinces: "Provincies",
  municipalities: "Gemeenten",
  exports: "Exports",
  feeds: "Feeds",
  source: "Bronnen en licenties",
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
