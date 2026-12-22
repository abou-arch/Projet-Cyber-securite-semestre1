// Ligne de features EMBER2024 -> vecteur de 2 568 valeurs.
// Portage de malware_family/ember_features.py : même ordre, même hachage (tests/test_extension.py).
const encoder = new TextEncoder();

/** MurmurHash3 32 bits signé, graine 0 : le hachage de FeatureHasher (scikit-learn). */
export function murmur3(text) {
  const data = encoder.encode(text), blocks = data.length >> 2;
  let h = 0;
  const mix = (k) => {
    k = Math.imul(k, 0xcc9e2d51); k = (k << 15) | (k >>> 17);
    return Math.imul(k, 0x1b873593);
  };
  for (let i = 0; i < blocks; i++) {
    const p = 4 * i;
    h ^= mix(data[p] | (data[p + 1] << 8) | (data[p + 2] << 16) | (data[p + 3] << 24));
    h = (h << 13) | (h >>> 19);
    h = (Math.imul(h, 5) + 0xe6546b64) | 0;
  }
  const tail = data.subarray(4 * blocks);
  if (tail.length) h ^= mix(tail[0] | ((tail[1] || 0) << 8) | ((tail[2] || 0) << 16));
  h ^= data.length;
  h ^= h >>> 16; h = Math.imul(h, 0x85ebca6b);
  h ^= h >>> 13; h = Math.imul(h, 0xc2b2ae35);
  return (h ^ (h >>> 16)) | 0;
}

function hashPairs(pairs, size, signed = true) {
  const out = new Array(size).fill(0);
  for (const [name, value] of pairs) {
    const h = murmur3(String(name));
    out[Math.abs(h) % size] += signed && h < 0 ? -value : value;
  }
  return out;
}
const hashStrings = (strings, size, signed = true) => hashPairs(strings.map((s) => [s, 1]), size, signed);

const zeros = (n) => new Array(n).fill(0);
const empty = (raw) => !raw || (typeof raw === "object" && Object.keys(raw).length === 0);
const sum = (values) => values.reduce((a, b) => a + b, 0);

function normalized(counts) {
  const total = Math.fround(sum(counts));
  return total > 0 ? counts.map((c) => Math.fround(c) / total) : counts;
}

function strings(raw, config) {
  const divisor = raw.printables > 0 ? raw.printables : 1;
  return [raw.numstrings, raw.avlength, raw.printables, ...raw.printabledist.map((c) => c / divisor),
    raw.entropy, ...config.patterns.map((p) => (Object.hasOwn(raw.string_counts, p) ? raw.string_counts[p] : 0))];
}

function header(raw, config) {
  if (empty(raw)) return zeros(74);
  const { coff, optional, dos } = raw;
  const index = (list, prefix, value) => Math.max(0, list.findIndex((name) => prefix + name === value));
  return [...config.coff.map((f) => coff[f]),
    index(config.machines, "IMAGE_FILE_MACHINE_", coff.machine),
    index(config.subsystems, "IMAGE_SUBSYSTEM_", optional.subsystem),
    ...config.optional.map((f) => optional[f]),
    ...config.characteristics.map((f) => coff.characteristics.includes(f)),
    ...config.dll_characteristics.map((f) => optional.dll_characteristics.includes(f)),
    ...config.dos.map((f) => dos[f])];
}

function section(raw) {
  if (empty(raw)) return zeros(224);
  const { sections, overlay } = raw, count = (test) => sections.filter(test).length;
  const range = (values) => [Math.max(...values), Math.min(...values)];
  return [sections.length, count((s) => s.size === 0), count((s) => s.name === ""),
    count((s) => s.props.includes("MEM_READ") && s.props.includes("MEM_EXECUTE")),
    count((s) => s.props.includes("MEM_WRITE")),
    ...range([...sections.map((s) => s.entropy), overlay.entropy, 0]),
    ...range([...sections.map((s) => s.size_ratio), overlay.size_ratio, 0]),
    ...range([...sections.map((s) => s.vsize_ratio), 0]),
    ...hashPairs(sections.map((s) => [s.name, s.size]), 50),
    ...hashPairs(sections.map((s) => [s.name, s.vsize]), 50),
    ...hashPairs(sections.map((s) => [s.name, s.entropy]), 50),
    ...hashStrings(sections.flatMap((s) => s.props.map((p) => `${s.name}:${p}`)), 50),
    ...hashStrings([raw.entry], 10),
    overlay.size, overlay.size_ratio, overlay.entropy];
}

function imports(raw) {
  if (empty(raw)) return zeros(1282);
  const libraries = [...new Set(Object.keys(raw).map((l) => l.toLowerCase()))];
  const functions = Object.entries(raw).flatMap(([l, names]) => names.map((f) => `${l.toLowerCase()}:${f}`));
  return [functions.length, libraries.length, ...hashStrings(libraries, 256, false),
    ...hashStrings(functions, 1024, false)];
}

function directories(raw, config) {
  const values = zeros(34);
  if (empty(raw)) return values;
  for (const directory of raw.slice(1, -1)) {
    const i = config.directories.indexOf(directory.name);
    if (i >= 0) { values[2 * i] = directory.size; values[2 * i + 1] = directory.virtual_address; }
  }
  values[32] = raw[0].has_relocs; values[33] = raw[0].has_dynamic_relocs;
  return values;
}

function richHeader(raw) {
  if (empty(raw)) return zeros(33);
  const pairs = [];
  for (let i = 0; i + 1 < raw.length; i += 2) pairs.push([raw[i], raw[i + 1]]);
  return [Math.floor(raw.length / 2), ...hashPairs(pairs, 32)];
}

function warnings(raw, config) {
  const found = new Set(raw || []);
  return [...config.warnings.map((w) => found.has(w)), (raw || []).length];
}

/** Lève une erreur si la ligne n'a pas toutes les features attendues. */
export function vectorize(row, config, nFeatures = 2568) {
  const general = row.general;
  const x = Float32Array.from([
    general.size, general.entropy, general.is_pe, ...general.start_bytes,
    ...normalized(row.histogram), ...normalized(row.byteentropy), ...strings(row.strings, config),
    ...header(row.header, config), ...section(row.section), ...imports(row.imports),
    ...(empty(row.exports) ? zeros(129) : [128, ...hashStrings(row.exports, 128)]),
    ...directories(row.datadirectories, config), ...richHeader(row.richheader),
    ...(empty(row.authenticode) ? zeros(8) : config.authenticode.map((f) => row.authenticode[f])),
    ...warnings(row.pefilewarnings, config)], Number);
  if (x.length !== nFeatures) throw new Error(`${x.length} valeurs au lieu de ${nFeatures}`);
  if (x.some(Number.isNaN)) throw new Error("une feature est absente ou n'est pas un nombre");
  return x;
}
