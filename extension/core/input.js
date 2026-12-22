// Lecture d'un fichier de features. Refuse tout binaire : cette version n'analyse pas d'exécutable.
import { vectorize } from "./vectorize.js";

export const MAX_BYTES = 5_000_000;
const MAGICS = ["MZ", "\x7fELF", "PK\x03\x04", "%PDF", "Rar!", "7z\xbc\xaf"];

export function readLines(bytes, config) {
  if (bytes.length > MAX_BYTES) throw new Error("Fichier trop gros : 5 Mo au plus.");
  const head = String.fromCharCode(...bytes.subarray(0, 4));
  if (MAGICS.some((m) => head.startsWith(m)) || bytes.subarray(0, 4096).includes(0)) {
    throw new Error("Fichier binaire refusé. Cette version lit des features EMBER2024 (.jsonl), pas des programmes.");
  }
  let text;
  try { text = new TextDecoder("utf-8", { fatal: true }).decode(bytes); }
  catch { throw new Error("Ce fichier n'est pas du texte UTF-8."); }
  let items;
  try { const whole = JSON.parse(text); items = Array.isArray(whole) ? whole : [whole]; }
  catch { items = text.split(/\r?\n/).filter((line) => line.trim()); }
  const rows = [], errors = [];
  items.forEach((item, i) => {
    try {
      const row = typeof item === "string" ? JSON.parse(item) : item;
      vectorize(row, config);
      rows.push(row);
    } catch (error) { errors.push(`ligne ${i + 1} : ${error instanceof TypeError ? "ce n'est pas une ligne de features EMBER2024 complète" : error.message}`); }
  });
  if (!rows.length) throw new Error("Aucune ligne de features EMBER2024 valide dans ce fichier.");
  return { rows, errors };
}

/** Données statiques lisibles d'une ligne (mêmes valeurs que core.static_summary). */
export function staticSummary(row) {
  const g = row.general || {}, imports = row.imports || {}, stamp = row.header?.coff?.timestamp;
  const number = (v, d) => Number(v || 0).toLocaleString("fr-FR", { maximumFractionDigits: d });
  return {
    "Taille": `${number(g.size / 1000, 1)} Ko`,
    "Entropie": `${number(g.entropy, 2)} sur 8`,
    "Sections": String(row.section?.sections?.length ?? 0),
    "DLL importées": String(Object.keys(imports).length),
    "Fonctions importées": number(Object.values(imports).reduce((s, f) => s + f.length, 0), 0),
    "Rich header": row.richheader?.length ? "oui" : "non",
    "Date de l'en-tête": stamp > 0 ? new Date(stamp * 1000).toLocaleDateString("fr-FR", { timeZone: "UTC" }) : "?",
    "Détections antivirus": row.detection_ratio || "?",
  };
}
