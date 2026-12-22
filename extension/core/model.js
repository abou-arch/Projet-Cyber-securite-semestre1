// Prédiction et explication SHAP d'un HistGradientBoosting exporté par scripts/export_extension.py.

function goesLeft(model, tree, node, x) {
  const feature = tree.feature[node], value = x[feature], categories = tree.left_values[node];
  if (categories === undefined) return Number.isNaN(value) ? !!tree.missing_left[node] : value <= tree.threshold[node];
  // Catégorie jamais vue à l'entraînement : même branche qu'une valeur manquante.
  return model.categories[feature].includes(value) ? categories.includes(value) : !!tree.missing_left[node];
}

function treeValue(model, tree, x) {
  let node = 0;
  while (tree.feature[node] >= 0) node = goesLeft(model, tree, node, x) ? tree.left[node] : tree.right[node];
  return tree.value[node];
}

/** Probabilité de chaque classe (softmax, ou sigmoïde pour un modèle à deux classes). */
export function predict(model, x) {
  const scores = model.trees.map((trees, k) => trees.reduce((s, t) => s + treeValue(model, t, x), model.baseline[k]));
  if (scores.length === 1) { const p = 1 / (1 + Math.exp(-scores[0])); return [1 - p, p]; }
  const top = Math.max(...scores), exp = scores.map((s) => Math.exp(s - top)), total = exp.reduce((a, b) => a + b, 0);
  return exp.map((e) => e / total);
}

/** Classe la plus probable ; « inconnue » si sa probabilité est sous le seuil. */
export function decide(model, proba, threshold = model.threshold) {
  const index = proba.indexOf(Math.max(...proba));
  return { index, label: model.labels[index], p: proba[index], unknown: proba[index] < threshold };
}

/** Valeurs SHAP exactes de la classe k (même calcul que malware_family/tree_shap.py). */
export function shapValues(model, x, k) {
  const binary = model.trees.length === 1, phi = new Float64Array(model.n_features);
  for (const tree of model.trees[binary ? 0 : k]) addTree(model, tree, x, phi);
  return binary && k === 0 ? phi.map((v) => -v) : phi;
}

function addTree(model, tree, x, phi) {
  const stack = [[0, new Map()]]; // nœud, feature -> [part des effectifs, suit-il la branche ?]
  while (stack.length) {
    const [node, path] = stack.pop(), feature = tree.feature[node];
    if (feature >= 0) {
      const left = goesLeft(model, tree, node, x), [zero, one] = path.get(feature) || [1, 1];
      for (const [child, follows] of [[tree.left[node], left], [tree.right[node], !left]]) {
        const next = new Map(path);
        next.set(feature, [(zero * tree.count[child]) / tree.count[node], one && follows ? 1 : 0]);
        stack.push([child, next]);
      }
      continue;
    }
    const items = [...path], d = items.length;
    items.forEach(([f, [zero, one]], i) => {
      let poly = [1];
      items.forEach(([, [z, o]], j) => {
        if (j === i) return;
        const next = new Array(poly.length + 1).fill(0);
        poly.forEach((c, m) => { next[m] += c * z; next[m + 1] += c * o; });
        poly = next;
      });
      let weight = 1 / d, total = 0;
      poly.forEach((c, m) => { total += c * weight; weight *= (m + 1) / (d - m - 1); });
      phi[f] += tree.value[node] * (one - zero) * total;
    });
  }
}

/** Les n features qui pèsent le plus, avec leur vrai nom. */
export function explain(model, x, k, n = 8) {
  const phi = shapValues(model, x, k);
  return [...phi.keys()].filter((j) => phi[j] !== 0).sort((a, b) => Math.abs(phi[b]) - Math.abs(phi[a])).slice(0, n)
    .map((j) => ({ feature: model.names[j], value: x[j], contribution: phi[j] }));
}
