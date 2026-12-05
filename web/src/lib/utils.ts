import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]): string {
  return twMerge(clsx(inputs));
}

export function apiUrl(path: string): string {
  return new URL(path, document.baseURI).toString();
}

export function fold(value: string): string {
  return value
    .normalize("NFC")
    .toLocaleLowerCase("nl")
    .replace(/[\u2019\u2018\u0060\u00b4]/g, "'")
    .replace(/\s+/g, " ")
    .trim();
}

export function classify(query: string): { kind: "pc4" | "pc6" | "text"; key: string } {
  const compact = fold(query).replace(/ /g, "");
  const pc6 = /^(\d{4})([a-z]{2})$/.exec(compact);
  if (pc6) return { kind: "pc6", key: pc6[1] };
  if (/^\d{4}$/.test(compact)) return { kind: "pc4", key: compact };
  return { kind: "text", key: fold(query) };
}
