// Pont de test : lit {files, config}, écrit une ligne JSON par fichier avec son vecteur extrait en JavaScript.
import { readFileSync } from "node:fs";
import { extract } from "../../extension/core/extract.js";
import { vectorize } from "../../extension/core/vectorize.js";
let input = "";
for await (const chunk of process.stdin) input += chunk;
const { files, config } = JSON.parse(input);
for (const file of files) {
  const buffer = readFileSync(file), row = extract(new Uint8Array(buffer.buffer, buffer.byteOffset, buffer.length));
  console.log(JSON.stringify({ x: Array.from(vectorize(row, config)) }));
}
