// Lecture de la structure d'un programme Windows (format PE), sans jamais l'exécuter.
// Portage de la partie utile de pefile 2024.8.26 (licence MIT) : mêmes règles, y compris pour les
// fichiers abîmés, car EMBER2024 a été construit avec cette bibliothèque.
import { ORDINALS } from "./tables.js";

export class PEFormatError extends Error {}
/** Anomalie qui fait planter pefile : EMBER2024 classe alors tout le fichier comme « non PE ». */
class PEFatalError extends PEFormatError {}

const MAX_IMPORTS = 0x2000, MAX_EXPORTS = 0x2000, MAX_NAME = 0x200;
const DOS_NAME = /^[A-Za-z0-9!#$%&'()\-@^_`{}~+,.;=[\]:\\/]*$/;
const FUNCTION_NAME = /^[A-Za-z0-9._?@$()<>]*$/;
const EXPORT_NAME = /^[A-Za-z0-9!"#$%&'()*+,\-./:<>?[\\\]^_`{|}~@]*$/;
const INVALID = "*invalid*";

const DOS_FIELDS = { e_magic: 0, e_cblp: 2, e_cp: 4, e_crlc: 6, e_cparhdr: 8, e_minalloc: 10, e_maxalloc: 12, e_ss: 14,
  e_sp: 16, e_csum: 18, e_ip: 20, e_cs: 22, e_lfarlc: 24, e_ovno: 26, e_oemid: 36, e_oeminfo: 38 };
// Tailles des champs de LOAD_CONFIG (32 bits, 64 bits), dans l'ordre.
const repeat = (n, size) => new Array(n).fill(size);
const LOAD_CONFIG = {
  32: [4, 4, 2, 2, ...repeat(10, 4), 2, 2, ...repeat(9, 4), 2, 2, ...repeat(11, 4), 2, 2, ...repeat(12, 4)],
  64: [4, 4, 2, 2, 4, 4, 4, ...repeat(6, 8), 4, 2, 2, ...repeat(8, 8), 4, 2, 2, 4, 4, ...repeat(8, 8), 4, 2, 2, 8, 4, 4,
    ...repeat(9, 8)],
};
const RELOC_OFFSET_FIELD = 37; // DynamicValueRelocTableOffset, suivi de DynamicValueRelocTableSection

const sum = (values) => values.reduce((a, b) => a + b, 0);
const view = (bytes) => new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);

export class PE {
  /** Lève PEFormatError si ce n'est pas un programme PE. */
  constructor(bytes) {
    this.bytes = bytes;
    this.view = view(bytes);
    this.sections = [];
    this.importCount = 0;
    this.readHeaders();
    this.readSections();
    this.readDirectories();
    this.rich = this.readRichHeader();
  }

  slice(start, end) {
    const n = this.bytes.length, from = Math.min(Math.max(start, 0), n);
    return this.bytes.subarray(from, Math.max(from, Math.min(end, n)));
  }

  readHeaders() {
    const { view: v, bytes } = this, n = bytes.length;
    if (n < 64) throw new PEFormatError("en-tête DOS incomplet");
    if (v.getUint16(0, true) !== 0x5a4d) throw new PEFormatError("signature MZ absente");
    this.dos = Object.fromEntries(Object.entries(DOS_FIELDS).map(([name, offset]) => [name, v.getUint16(offset, true)]));
    const nt = v.getUint32(60, true);
    this.dos.e_lfanew = nt;
    if (nt + 4 > n || v.getUint32(nt, true) !== 0x4550) throw new PEFormatError("signature PE absente");
    if (nt + 24 > n) throw new PEFormatError("en-tête COFF incomplet");
    const u16 = (o) => v.getUint16(o, true), u32 = (o) => v.getUint32(o, true);
    this.file = { machine: u16(nt + 4), sections: u16(nt + 6), timestamp: u32(nt + 8), symbolTable: u32(nt + 12),
      symbols: u32(nt + 16), optionalSize: u16(nt + 20), characteristics: u16(nt + 22) };
    this.optionalOffset = nt + 24;

    // Un en-tête optionnel trop court est complété par des zéros, comme le fait Windows.
    const raw = this.slice(this.optionalOffset, this.optionalOffset + 0x200);
    if (raw.length < 69) throw new PEFormatError("en-tête optionnel absent");
    const padded = new Uint8Array(raw.length + 128);
    padded.set(raw);
    const o = view(padded), magic = o.getUint16(0, true);
    this.is64 = magic === 0x20b;
    if (this.is64 && raw.length < 73) throw new PEFormatError("en-tête optionnel absent");
    const wide = this.is64 ? 8 : 4, word = (p) => o.getUint16(p, true), dword = (p) => o.getUint32(p, true);
    const address = (p) => (this.is64 ? Number(o.getBigUint64(p, true)) : dword(p));
    this.knownMagic = this.is64 || magic === 0x10b;
    this.optionalLength = 80 + 4 * wide;
    this.optional = {
      magic, major_linker_version: padded[2], minor_linker_version: padded[3], sizeof_code: dword(4),
      sizeof_initialized_data: dword(8), sizeof_uninitialized_data: dword(12), address_of_entrypoint: dword(16),
      base_of_code: dword(20), image_base: address(this.is64 ? 24 : 28), section_alignment: dword(32),
      file_alignment: dword(36), major_operating_system_version: word(40), minor_operating_system_version: word(42),
      major_image_version: word(44), minor_image_version: word(46), major_subsystem_version: word(48),
      minor_subsystem_version: word(50), sizeof_image: dword(56), sizeof_headers: dword(60), checksum: dword(64),
      subsystem: word(68), dll_characteristics: word(70), sizeof_stack_reserve: address(72),
      sizeof_stack_commit: address(72 + wide), sizeof_heap_reserve: address(72 + 2 * wide),
      sizeof_heap_commit: address(72 + 3 * wide), number_of_rvas_and_sizes: dword(76 + 4 * wide),
    };

    this.directories = [];
    const count = Math.min(this.optional.number_of_rvas_and_sizes & 0x7fffffff, 16);
    for (let i = 0; i < count; i++) {
      const p = this.optionalOffset + this.optionalLength + 8 * i;
      if (p >= n) break;
      const entry = new Uint8Array(8);
      entry.set(this.slice(p, p + 8));
      this.directories.push({ rva: view(entry).getUint32(0, true), size: view(entry).getUint32(4, true) });
    }
  }

  alignSection(value) {
    const { section_alignment: s, file_alignment: f } = this.optional, step = s < 0x1000 ? f : s;
    return step ? value - (value % step) : value;
  }

  readSections() {
    const n = this.bytes.length, start = this.optionalOffset + this.file.optionalSize;
    for (let i = 0; i < Math.min(this.file.sections, 0x800); i++) {
      const p = start + 40 * i, data = this.slice(p, p + 40);
      if (!data.length || (data.length === 40 && data.every((b) => b === 0))) break;
      if (data.length < 40) throw new PEFormatError("table des sections incomplète");
      const d = view(data), u32 = (o) => d.getUint32(o, true);
      const s = { name: data.subarray(0, 8), vsize: u32(8), va: u32(12), size: u32(16), pointer: u32(20), flags: u32(36) };
      s.start = s.pointer - (s.pointer % 0x200);
      s.vaStart = this.alignSection(s.va);
      const problems = [s.size + s.pointer > n, s.start > n, s.vsize > 0x10000000, s.vaStart > 0x10000000,
        this.optional.file_alignment !== 0 && s.pointer % this.optional.file_alignment !== 0];
      if (problems.filter(Boolean).length >= 3) break;
      if (this.optional.section_alignment < 0x1000 && s.pointer === s.va) s.start = s.va;
      this.sections.push(s);
    }
    this.sections.sort((a, b) => a.va - b.va);
    this.sections.forEach((s, i) => {
      let size = n - s.start < s.size ? s.vsize : Math.max(s.size, s.vsize);
      const next = this.sections[i + 1]?.va;
      if (next !== undefined && next > s.va && s.vaStart + size > next) size = next - s.vaStart;
      s.vaEnd = s.vaStart + size;
    });
    const end = this.sections.length ? start + 40 * this.file.sections : start;
    const pointers = this.sections.filter((s) => s.pointer > 0).map((s) => s.pointer - (s.pointer % 0x200));
    const lowest = pointers.length ? Math.min(...pointers) : 0;
    this.headerLength = Math.min(!lowest || lowest < end ? end : lowest, n);
  }

  sectionAt(rva) {
    const inside = (s) => s.vaStart <= rva && rva < s.vaEnd;
    if (this.lastSection && inside(this.lastSection)) return this.lastSection;
    const found = this.sections.find(inside);
    if (found) this.lastSection = found;
    return found;
  }

  /** Contenu brut d'une section, ou un morceau à partir d'une adresse. */
  sectionData(s, rva = s.vaStart, length = s.size) {
    const offset = rva - s.vaStart + s.start;
    return this.slice(offset, Math.min(offset + length, s.pointer + s.size));
  }

  dataAt(rva, length) {
    const s = this.sectionAt(rva);
    if (s) return this.sectionData(s, rva, length);
    if (rva < this.headerLength) return this.slice(rva, Math.min(rva + length, this.headerLength));
    if (rva < this.bytes.length) return this.slice(rva, rva + length);
    throw new PEFormatError("adresse hors du fichier");
  }

  offsetAt(rva) {
    const s = this.sectionAt(rva);
    if (s) return rva - s.vaStart + s.start;
    if (rva < this.bytes.length) return rva;
    throw new PEFormatError("adresse hors du fichier");
  }

  /** Texte terminé par un zéro (un caractère par octet). */
  stringAt(rva, max) {
    const s = this.sectionAt(rva), data = s ? this.sectionData(s, rva, max) : this.slice(rva, rva + max);
    let text = "";
    for (const byte of data) { if (!byte) break; text += String.fromCharCode(byte); }
    return text;
  }

  readDirectories() {
    // pefile s'arrête au premier répertoire absent, en les lisant dans cet ordre : 1, 0, 2, 6, 5, 9, 10.
    const n = this.directories.length;
    const read = (index, needed, parse) => {
      const directory = this.directories[index];
      if (n <= needed || !directory.rva) return null;
      try { return parse(directory.rva, directory.size); } catch (error) {
        if (error instanceof PEFormatError && !(error instanceof PEFatalError)) return null;
        throw error;
      }
    };
    this.imports = read(1, 1, (rva) => this.readImports(rva)) || [];
    this.exports = read(0, 1, (rva, size) => this.readExports(rva, size)) || [];
    read(6, 6, (rva, size) => this.checkDebug(rva, size));
    this.hasRelocs = !!read(5, 6, (rva, size) => this.readFirstReloc(rva, size));
    this.hasDynamicRelocs = !!read(10, 10, (rva) => this.readDynamicRelocs(rva));
  }

  readImports(rva) {
    const imports = [];
    for (let errors = 0; ;) {
      let data;
      try { data = this.dataAt(rva, 20); } catch { break; }
      const offset = this.offsetAt(rva);
      if (data.length < 20 || data.every((b) => b === 0)) break;
      const d = view(data), lookup = d.getUint32(0, true), nameRva = d.getUint32(12, true), address = d.getUint32(16, true);
      rva += 20;
      const max = rva > lookup || rva > address ? Math.max(rva - lookup, rva - address) : this.bytes.length - offset;
      let functions = [];
      try { functions = this.readFunctions(lookup, address, max); } catch (error) {
        if (!(error instanceof PEFormatError)) throw error;
      }
      if (errors > 5) break;
      if (!functions.length) { errors++; continue; }
      let dll = this.stringAt(nameRva, MAX_NAME);
      if (!DOS_NAME.test(dll)) dll = INVALID;
      if (!dll) continue;
      const known = ORDINALS[dll.toLowerCase()];
      imports.push({ dll, functions: functions.map(({ name, ordinal }) =>
        name || (known ? known[ordinal] || `ord${ordinal}` : `${dll}:ordinal${ordinal}`)) });
    }
    return imports;
  }

  readFunctions(lookupRva, addressRva, max) {
    const lookup = this.readThunks(lookupRva, max), address = this.readThunks(addressRva, max);
    const table = lookup?.length ? lookup : address || [], functions = [];
    let invalid = 0;
    table.forEach(({ value, isOrdinal, ordinal }, index) => {
      if (isOrdinal) {
        if (ordinal) functions.push({ ordinal });
        return;
      }
      try { this.dataAt(value, 2); } catch { throw new PEFormatError("table d'imports abîmée"); }
      const name = this.stringAt(value + 2, MAX_NAME);
      if (!FUNCTION_NAME.test(name)) {
        if (invalid > 1000 && invalid === index) throw new PEFormatError("trop de noms invalides");
        invalid++;
      } else if (name) functions.push({ name });
    });
    return functions;
  }

  /** Table de pointeurs vers les noms importés ; null si elle est illisible, vide si elle est suspecte. */
  readThunks(start, max) {
    const table = [], size = this.is64 ? 8 : 4, seen = new Set();
    const spread = { low: [Infinity, -Infinity], high: [Infinity, -Infinity] };
    let repeated = 0;
    for (let rva = start; rva; rva += size) {
      if (rva >= start + max || this.importCount > MAX_IMPORTS) break;
      this.importCount++;
      if (repeated >= 15 || Object.values(spread).some(([low, high]) => high - low > 2 ** 27)) return [];
      let data;
      try { data = this.dataAt(rva, size); } catch { return null; }
      if (data.length !== size) return null;
      const d = view(data), low = d.getUint32(0, true), high = this.is64 ? d.getUint32(4, true) : 0;
      const value = high * 2 ** 32 + low, isOrdinal = (this.is64 ? high : low) >= 0x80000000;
      if (value >= start && value <= rva) break;
      if (!value) break;
      if (isOrdinal) {
        if ((low & 0x7fffffff) > 0xffff) return [];
      } else {
        if (seen.has(value)) repeated++;
        seen.add(value);
        const range = value >= 2 ** 32 ? spread.high : spread.low;
        range[0] = Math.min(range[0], value); range[1] = Math.max(range[1], value);
      }
      table.push({ value, isOrdinal, ordinal: low & 0xffff });
    }
    return table;
  }

  /** Noms exportés, puis « ordinalN » pour les fonctions sans nom. */
  readExports(rva, size) {
    const data = this.dataAt(rva, 40);
    this.offsetAt(rva);
    if (data.length < 40) return [];
    const d = view(data), [base, nFunctions, nNames, functionsRva, namesRva, ordinalsRva] =
      [16, 20, 24, 28, 32, 36].map((o) => d.getUint32(o, true));
    const table = (at, bytes) => {
      const part = this.dataAt(at, Math.min(this.bytes.length - this.offsetAt(at), bytes));
      return { length: part.length, view: view(part) };
    };
    const names = table(namesRva, 4 * nNames), ordinals = table(ordinalsRva, 4 * nNames);
    const functions = table(functionsRva, 4 * nFunctions);
    const limit = (at) => {
      const s = this.sectionAt(at), room = s ? s.va + this.sectionData(s).length - at : this.bytes.length;
      return Math.trunc(room / 4);
    };
    const found = [], used = new Set(), counts = new Map();
    const tooMany = (key, repeats) => {
      counts.set(key, (counts.get(key) || 0) + 1);
      return counts.get(key) > repeats || counts.size > MAX_EXPORTS;
    };

    for (let i = 0; i < Math.min(nNames, limit(namesRva)); i++) {
      if (2 * i + 2 > ordinals.length) return [];
      const ordinal = ordinals.view.getUint16(2 * i, true);
      if (4 * ordinal >= functions.length) return [];
      const address = 4 * ordinal + 4 > functions.length ? 0 : functions.view.getUint32(4 * ordinal, true);
      if (!address) continue;
      if (4 * i + 4 > names.length) break;
      const nameRva = names.view.getUint32(4 * i, true), name = this.stringAt(nameRva, MAX_NAME);
      if (!EXPORT_NAME.test(name)) break;
      try { this.offsetAt(nameRva); } catch { continue; }
      if (tooMany(`${name} ${address}`, 10)) break;
      this.offsetAt(ordinalsRva + 2 * i); this.offsetAt(functionsRva + 4 * ordinal);
      used.add(base + ordinal);
      found.push(name || `ordinal${base + ordinal}`);
    }
    counts.clear();
    for (let i = 0, failures = 0; i < Math.min(nFunctions, limit(functionsRva)); i++) {
      if (used.has(base + i)) continue;
      const address = 4 * i + 4 > functions.length ? null : functions.view.getUint32(4 * i, true);
      if (address === null && ++failures >= 10) return [];
      if (address === 0) continue;
      if (tooMany(address, 120)) break;
      found.push(`ordinal${base + i}`);
    }
    return found;
  }

  checkDebug(rva, size) {
    for (let at = rva; at + 28 <= rva + size; at += 28) {
      const data = this.dataAt(at, 28);
      if (data.length < 28) return;
      const d = view(data), pointer = d.getUint32(24, true);
      if (d.getUint32(12, true) === 20 && this.slice(pointer, pointer + d.getUint32(16, true)).length < 4) {
        throw new PEFatalError("entrée de débogage illisible");
      }
    }
  }

  readFirstReloc(rva, size) {
    if (!size) return false;
    const data = this.dataAt(rva, 8);
    if (data.length < 8) return false;
    const d = view(data), image = this.optional.sizeof_image;
    return d.getUint32(0, true) <= image && d.getUint32(4, true) <= image;
  }

  readDynamicRelocs(rva) {
    if (!this.knownMagic) return false;
    const sizes = LOAD_CONFIG[this.is64 ? 64 : 32], declared = this.dataAt(rva, 4);
    const wanted = declared.length === 4 ? view(declared).getUint32(0, true) : null;
    let fields = 0, total = 0;
    for (const size of sizes) { fields++; total += size; if (total === wanted) break; }
    const data = this.dataAt(rva, total);
    if (data.length < total || fields <= 35) return false;
    const position = sum(sizes.slice(0, RELOC_OFFSET_FIELD));
    if (data.length < position + 6) throw new PEFatalError("LOAD_CONFIG incomplet");
    const offset = view(data).getUint32(position, true), index = view(data).getUint16(position + 4, true);
    if (!offset || !index || index > this.sections.length) return false;
    let at = this.sections[index - 1].va + offset;
    const table = this.dataAt(at, 8);
    if (table.length < 8) throw new PEFatalError("table de relocations dynamiques illisible");
    if (view(table).getUint32(0, true) !== 1) return false;
    at += 8;
    const end = at + view(table).getUint32(4, true), entry = this.is64 ? 12 : 8;
    while (at < end) {
      let data;
      try { data = this.dataAt(at, entry); } catch { return false; }
      if (data.length < entry) return false;
      const d = view(data), symbol = this.is64 ? Number(d.getBigUint64(0, true)) : d.getUint32(0, true);
      if (symbol >= 3) return true;
      at += entry + d.getUint32(entry - 4, true);
    }
    return false;
  }

  /** Valeurs du Rich header (paires outil / nombre d'utilisations), ou une liste vide. */
  readRichHeader() {
    const { bytes, optionalOffset: end } = this;
    let at = -1;
    for (let i = 0x80; i + 4 <= Math.min(end, bytes.length); i++) {
      if (bytes[i] === 0x52 && bytes[i + 1] === 0x69 && bytes[i + 2] === 0x63 && bytes[i + 3] === 0x68) { at = i; break; }
    }
    if (at < 0) return [];
    const data = this.slice(0x80, at + 8), d = view(data), words = [];
    for (let i = 0; i + 4 <= data.length; i += 4) words.push(d.getUint32(i, true));
    const RICH = 0x68636952, position = words.indexOf(RICH);
    if (position < 0 || position + 1 >= words.length) return [];
    const key = words[position + 1], values = [];
    for (let i = 4; i + 1 < words.length && words[i] !== RICH; i += 2) {
      values.push((words[i] ^ key) >>> 0, (words[i + 1] ^ key) >>> 0);
    }
    return values;
  }

  /** Données ajoutées après la fin déclarée du programme, ou null. */
  overlay() {
    const n = this.bytes.length;
    let last = 0;
    const extend = (offset, size) => { if (last < offset + size && offset + size <= n) last = offset + size; };
    extend(this.optionalOffset, this.file.optionalSize);
    for (const s of this.sections) extend(s.pointer, s.size);
    this.directories.forEach(({ rva, size }, i) => {
      if (i === 4) return; // la signature numérique est rangée après la fin
      try { extend(this.offsetAt(rva), size); } catch { /* adresse hors du fichier : ignorée */ }
    });
    return n > last ? this.slice(last, n) : null;
  }
}
