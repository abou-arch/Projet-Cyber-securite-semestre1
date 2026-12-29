// Programme Windows (octets) -> ligne de features brutes au format EMBER2024.
// Portage de thrember/features.py (EMBER2024, licence Apache 2.0). Le fichier est lu, jamais exécuté.
// Deux groupes ne sont pas calculés : authenticode et pefilewarnings (voir DETECTEUR.md). Ils restent
// vides, donc à zéro : les modèles doivent être entraînés avec « --sans pefilewarnings authenticode ».
import { PE, PEFormatError } from "./pe.js";
import { DLL_FLAGS, FILE_FLAGS, MACHINES, PATTERNS, SECTION_FLAGS, SUBSYSTEMS } from "./tables.js";

export const NOT_EXTRACTED = ["authenticode", "pefilewarnings"];

function counts(bytes) {
  const out = new Array(256).fill(0);
  for (const byte of bytes) out[byte]++;
  return out;
}

function entropy(bytes) {
  let h = 0;
  for (const c of counts(bytes)) if (c) h -= (c / bytes.length) * Math.log2(c / bytes.length);
  return h;
}

/** Somme en simple précision, dans l'ordre de numpy : un arrondi différent changerait de case. */
function sum32(values) {
  const add = (a, b) => Math.fround(a + b), n = values.length - (values.length % 8);
  if (!n) return values.reduce(add, 0);
  const r = values.slice(0, 8);
  for (let i = 8; i < n; i++) r[i % 8] = add(r[i % 8], values[i]);
  const total = add(add(add(r[0], r[1]), add(r[2], r[3])), add(add(r[4], r[5]), add(r[6], r[7])));
  return values.slice(n).reduce(add, total);
}

/** Histogramme 16 x 16 : entropie locale (fenêtres de 2 048 octets) et valeur des octets. */
function byteEntropy(bytes) {
  const WINDOW = 2048, STEP = 1024, out = new Array(256).fill(0);
  for (let start = 0; start === 0 || start + WINDOW <= bytes.length; start += STEP) {
    const bins = new Array(16).fill(0);
    for (const byte of bytes.subarray(start, start + WINDOW)) bins[byte >> 4]++;
    const terms = bins.filter(Boolean).map((c) => {
      const p = Math.fround(c / WINDOW);
      return Math.fround(-p * Math.fround(Math.log2(p)));
    });
    const row = Math.min(15, Math.trunc(Math.fround(Math.fround(sum32(terms) * 2) * 2)));
    bins.forEach((c, j) => { out[16 * row + j] += c; });
    if (bytes.length < WINDOW) break;
  }
  return out;
}

function strings(bytes) {
  const found = [], dist = new Array(96).fill(0), latin = new TextDecoder("latin1");
  for (let i = 0; i < bytes.length; i++) {
    const start = i;
    while (i < bytes.length && bytes[i] >= 0x20 && bytes[i] <= 0x7f) i++;
    if (i - start >= 5) found.push(bytes.subarray(start, i));
  }
  let total = 0;
  for (const s of found) { total += s.length; for (const byte of s) dist[byte - 0x20]++; }
  let h = 0;
  for (const c of dist) if (c) h -= (c / total) * Math.log2(c / total);
  const string_counts = {};
  for (const s of found) {
    const text = latin.decode(s);
    for (const [name, regex] of PATTERNS) if (regex.test(text)) string_counts[name] = (string_counts[name] || 0) + 1;
  }
  return { numstrings: found.length, avlength: found.length ? total / found.length : 0, printabledist: dist,
    printables: total, entropy: h, string_counts };
}

const flags = (table, value) => table.filter(([, bit]) => (value & bit) !== 0).map(([name]) => name);

function header(pe) {
  const { file, optional } = pe;
  return {
    coff: { timestamp: file.timestamp, machine: `IMAGE_FILE_MACHINE_${MACHINES[file.machine] || "UNKNOWN"}`,
      number_of_sections: file.sections, number_of_symbols: file.symbols, sizeof_optional_header: file.optionalSize,
      pointer_to_symbol_table: file.symbolTable, characteristics: flags(FILE_FLAGS, file.characteristics) },
    optional: { ...optional, subsystem: `IMAGE_SUBSYSTEM_${SUBSYSTEMS[optional.subsystem] || "UNKNOWN"}`,
      dll_characteristics: flags(DLL_FLAGS, optional.dll_characteristics) },
    dos: pe.dos,
  };
}

/** Nom de section : UTF-8, octets invalides ignorés, sans les zéros de remplissage. */
function sectionName(bytes) {
  let start = 0, end = bytes.length;
  while (start < end && !bytes[start]) start++;
  while (end > start && !bytes[end - 1]) end--;
  return new TextDecoder("utf-8", { ignoreBOM: true }).decode(bytes.subarray(start, end)).replaceAll("\ufffd", "").toLowerCase();
}

function section(pe) {
  const n = pe.bytes.length, entryRva = pe.optional.address_of_entrypoint;
  let entry = "";
  for (const s of pe.sections) if (s.vaStart <= entryRva && entryRva < s.vaEnd) entry = sectionName(s.name);
  for (const s of pe.sections) if (entry === "" && s.flags & 0x20000000) entry = sectionName(s.name);
  const overlay = pe.overlay();
  return {
    entry,
    sections: pe.sections.map((s) => ({
      name: sectionName(s.name), size: s.size, entropy: entropy(pe.sectionData(s)), vsize: s.vsize,
      size_ratio: s.size / n, vsize_ratio: s.size / Math.max(s.vsize, 1), props: flags(SECTION_FLAGS, s.flags) })),
    overlay: { size: overlay?.length || 0, size_ratio: (overlay?.length || 0) / n, entropy: overlay ? entropy(overlay) : 0 },
  };
}

const DIRECTORIES = ["EXPORT", "IMPORT", "RESOURCE", "EXCEPTION", "SECURITY", "BASERELOC", "DEBUG", "COPYRIGHT",
  "GLOBALPTR", "TLS", "LOAD_CONFIG", "BOUND_IMPORT", "IAT", "DELAY_IMPORT", "COM_DESCRIPTOR", "RESERVED"];

/** Ligne de features EMBER2024 d'un fichier, à donner ensuite à vectorize(). */
export function extract(bytes) {
  if (!bytes.length) throw new Error("Le fichier est vide.");
  let pe = null;
  try { pe = new PE(bytes); } catch (error) { if (!(error instanceof PEFormatError)) throw error; }
  const row = {
    general: { size: bytes.length, entropy: entropy(bytes), is_pe: pe ? 1 : 0,
      start_bytes: [0, 1, 2, 3].map((i) => bytes[i] || 0) },
    histogram: counts(bytes), byteentropy: byteEntropy(bytes), strings: strings(bytes),
    header: {}, section: {}, imports: {}, exports: [], datadirectories: [], richheader: [],
    authenticode: {}, pefilewarnings: [],
  };
  if (!pe) return row;
  row.header = header(pe);
  row.section = section(pe);
  for (const { dll, functions } of pe.imports) row.imports[dll] = functions;
  row.exports = pe.exports;
  row.datadirectories = [{ has_relocs: +pe.hasRelocs, has_dynamic_relocs: +pe.hasDynamicRelocs },
    ...pe.directories.map(({ rva, size }, i) => ({ name: DIRECTORIES[i], size, virtual_address: rva }))];
  row.richheader = pe.rich;
  return row;
}
