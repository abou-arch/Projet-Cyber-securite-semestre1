import { decide, explain, predict } from "./core/model.js";
import { readLines, staticSummary } from "./core/input.js";
import { vectorize } from "./core/vectorize.js";

const $ = (id) => document.getElementById(id);
const percent = (p) => (p > 0.999 ? "> 99,9 %" : `${(100 * p).toLocaleString("fr-FR", { maximumFractionDigits: 1 })} %`);
function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

const state = { model: null, rows: [], current: null };

function bar(text, share, { number, away } = {}) {
  const row = el("div", number ? "bar" : "bar wide"), track = el("div", "track"), fill = el("div", away ? "fill away" : "fill");
  fill.style.width = `${100 * share}%`;
  track.append(fill);
  row.append(el("span", "text", text), track);
  if (number) row.append(el("span", "number", number));
  return row;
}

function showVerdict() {
  const { model, current: { row, proba } } = state;
  const d = decide(model, proba, Number($("threshold").value)), family = row.family || null;
  $("threshold-value").textContent = Number($("threshold").value).toLocaleString("fr-FR", { minimumFractionDigits: 2 });
  $("answer").textContent = d.unknown ? "famille inconnue ?" : d.label;
  const closest = d.unknown ? `au plus proche : ${d.label}, ${percent(d.p)}` : `probabilité ${percent(d.p)}`;
  let verdict = "", status = d.unknown ? "unsure" : "";
  if (family && !model.labels.includes(family)) {
    status = d.unknown ? "ok" : "ko";
    verdict = d.unknown ? ` · juste : ${family} ne fait pas partie des 10` : ` · faux : c'est ${family}, que le modèle n'a jamais appris`;
  } else if (family && !d.unknown) {
    status = d.label === family ? "ok" : "ko";
    verdict = d.label === family ? " · juste" : ` · faux : c'est ${family}`;
  } else if (family) verdict = ` · c'est ${family}`;
  $("check").className = `check ${status}`;
  $("check").textContent = closest + verdict;
}

function show(row, title) {
  const { model } = state, x = vectorize(row, model.vectorizer, model.n_features), proba = predict(model, x);
  state.current = { row, proba };
  const story = row.demo;
  $("name").textContent = story ? `${story.nom}, ${story.periode}` : title;
  $("story").textContent = story?.resume || "";
  showVerdict();

  const order = [...proba.keys()].sort((a, b) => proba[b] - proba[a]);
  $("bars").replaceChildren(...order.slice(0, 5).map((k) => bar(model.labels[k], proba[k], { number: percent(proba[k]) })));
  const reasons = explain(model, x, order[0]), max = Math.abs(reasons[0]?.contribution) || 1;
  $("shap").replaceChildren(...reasons.map((r) => bar(r.feature, Math.abs(r.contribution) / max, { away: r.contribution < 0 })));
  $("static").replaceChildren(...Object.entries(staticSummary(row)).flatMap(([k, v]) => [el("dt", "", k), el("dd", "", v)]));
  $("result").classList.remove("hidden");
}

function message(text) {
  $("message").textContent = text;
  $("message").classList.toggle("hidden", !text);
}
const press = (button) => document.querySelectorAll("#samples button").forEach((b) => b.setAttribute("aria-pressed", b === button));

function setupSamples(samples) {
  const groups = [
    ["Connus du modèle", (d) => d.connue],
    ["Très connus, mais hors des 10 familles", (d) => !d.connue && !d.hesitant],
    ["Hors des 10, et signalés « inconnue » (cas rares)", (d) => d.hesitant]];
  for (const [label, test] of groups) {
    const group = el("div", "group"), buttons = el("div");
    for (const row of samples.filter((r) => test(r.demo))) {
      const button = el("button", "", row.demo.nom.split(" (")[0]);
      button.type = "button";
      button.setAttribute("aria-pressed", "false");
      button.addEventListener("click", () => {
        press(button); message(""); $("line-row").classList.add("hidden");
        show(row);
        $("result").scrollIntoView({ block: "start" });
      });
      buttons.append(button);
    }
    group.append(el("p", "", label), buttons);
    $("samples").append(group);
  }
}

async function openFile(file) {
  if (!file) return;
  press(null); message(""); $("result").classList.add("hidden"); $("line-row").classList.add("hidden");
  try {
    if (file.size > 5_000_000) throw new Error("Fichier trop gros : 5 Mo au plus.");
    const { rows, errors } = readLines(new Uint8Array(await file.arrayBuffer()), state.model.vectorizer);
    state.rows = rows;
    $("line").replaceChildren(...rows.map((r, i) => new Option(`${i + 1} · ${r.family || "famille non indiquée"}`, i)));
    $("line-row").classList.toggle("hidden", rows.length < 2);
    showLine(0);
    if (errors.length) message(`${errors.length} ligne(s) ignorée(s). ${errors[0]}`);
  } catch (error) { message(error.message); }
}

function showLine(i) {
  const row = state.rows[i], other = row.file_type && row.file_type !== "Win32";
  show(row, `Ligne ${i + 1}`);
  message(other ? `Fichier ${row.file_type} : le modèle n'a appris que des Win32, sa réponse a peu de sens.` : "");
}

async function main() {
  try {
    const load = async (name) => (await fetch(`data/${name}.json`)).json();
    const [model, samples] = await Promise.all([load("model"), load("samples")]);
    state.model = model;
    $("threshold").value = model.threshold;
    setupSamples(samples);
  } catch (error) { message(`Le modèle n'a pas pu être chargé (${error.message}).`); return; }
  $("threshold").addEventListener("input", showVerdict);
  $("line").addEventListener("change", (e) => showLine(Number(e.target.value)));
  $("file").addEventListener("change", (e) => { openFile(e.target.files[0]); e.target.value = ""; });
  const drop = $("drop");
  for (const type of ["dragover", "drop"]) document.addEventListener(type, (e) => e.preventDefault());
  drop.addEventListener("dragover", () => drop.classList.add("over"));
  drop.addEventListener("dragleave", () => drop.classList.remove("over"));
  document.addEventListener("drop", (e) => { drop.classList.remove("over"); openFile(e.dataTransfer.files[0]); });
}
main();
