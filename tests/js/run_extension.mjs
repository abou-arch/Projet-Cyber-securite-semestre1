// Pont de test : lit {model, lines?, X?} sur l'entrée standard, renvoie ce que calcule l'extension.
import { predict, shapValues } from "../../extension/core/model.js";
import { vectorize } from "../../extension/core/vectorize.js";
let input = "";
for await (const chunk of process.stdin) input += chunk;
const { model, lines, X, shapRows } = JSON.parse(input);
const vectors = lines ? lines.map((l) => vectorize(l, model.vectorizer)) : X.map((x) => Float32Array.from(x, (v) => v ?? NaN));
const trees = model.trees;
console.log(JSON.stringify({
  vectors: lines ? vectors.map((v) => Array.from(v)) : null,
  proba: trees && vectors.map((v) => predict(model, v)),
  shap: trees && vectors.slice(0, shapRows).map((v) => Array.from(shapValues(model, v, 1))),
}));
