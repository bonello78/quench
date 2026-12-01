#!/usr/bin/env node
/*
 * Audit del frontend distribuito da Quench (custom_components/quench/frontend).
 *
 * Il file viene caricato in ogni pagina di Home Assistant con la sessione
 * dell'utente, quindi deve fare solo quello che dichiara:
 *   - definire la strategia di dashboard e la card Admin;
 *   - aggiungersi a window.customStrategies e window.customCards;
 *   - parlare con HA solo tramite i comandi websocket di Quench (quench/*).
 *
 * Uso:  node tools/audit.mjs [file]        esce con 1 e i motivi se qualcosa non va
 *       node tools/audit.mjs --self-test  verifica che l'audit fallisca su una copia manomessa
 */

import fs from "node:fs";
import vm from "node:vm";

const DEFAULT = "custom_components/quench/frontend/quench-strategy.js";

const FORBIDDEN = [
  "fetch", "XMLHttpRequest", "WebSocket", "EventSource", "sendBeacon", "eval", "Function(",
  "import(", "importScripts", "localStorage", "sessionStorage", "indexedDB", "cookie",
  "postMessage", "atob", "fromCharCode", "innerHTML", "location", "navigator",
  "callApi", "callWS", "sendMessage", "\\u", "\\x",
];

// Eccezioni motivate. Ogni voce dice quante volte il token può comparire e
// quale vincolo in più viene verificato.
const ALLOW = {
  // La card Admin legge e salva la configurazione con l'API websocket di Quench
  // (solo admin). Ogni chiamata deve usare un tipo letterale quench/*.
  callWS: { max: 4, check: "callws" },
  // La card Admin disegna il proprio shadow root; i valori passano da esc().
  innerHTML: { max: 1, check: "innerhtml" },
};

const EXPECTED_GLOBALS = ["customCards", "customStrategies"];
const EXPECTED_ELEMENTS = ["ll-strategy-dashboard-quench", "quench-admin-card"];
const ALLOWED_WS = ["quench/get_config", "quench/save_plant", "quench/save_area", "quench/delete_area"];

function scan(src) {
  const problems = [];
  for (const token of FORBIDDEN) {
    const count = src.split(token).length - 1;
    if (!count) continue;
    const rule = ALLOW[token];
    if (!rule) problems.push(`token vietato: ${token} (${count}x)`);
    else if (count > rule.max) problems.push(`${token}: ${count} occorrenze, massimo ${rule.max}`);
  }
  // callWS: solo tipi letterali dell'API di Quench.
  const calls = [...src.matchAll(/callWS\(\s*\{\s*type:\s*"([^"]+)"/g)].map((m) => m[1]);
  const total = src.split("callWS").length - 1;
  if (calls.length !== total) problems.push(`callWS senza tipo letterale (${total - calls.length})`);
  for (const type of calls) if (!ALLOWED_WS.includes(type)) problems.push(`callWS verso ${type}`);
  // innerHTML: solo sullo shadow root della card.
  for (const m of src.matchAll(/([\w.]+)\.innerHTML\s*=/g)) {
    if (m[1] !== "this.shadowRoot") problems.push(`innerHTML su ${m[1]}`);
  }
  return problems;
}

function run(src) {
  const problems = [];
  const defined = [];
  const written = new Set();
  const fakeWindow = new Proxy(
    {},
    {
      set(target, key, value) {
        written.add(String(key));
        target[key] = value;
        return true;
      },
    }
  );
  const sandbox = {
    HTMLElement: class {},
    customElements: { get: () => undefined, define: (name) => defined.push(name) },
    console: { info() {}, log() {}, warn() {}, error() {} },
    setTimeout() {},
    confirm: () => false,
  };
  sandbox.window = fakeWindow;
  try {
    vm.runInNewContext(src, sandbox, { timeout: 2000 });
  } catch (err) {
    problems.push(`esecuzione fallita: ${err.message}`);
    return problems;
  }
  const globals = [...written].sort();
  if (JSON.stringify(globals) !== JSON.stringify(EXPECTED_GLOBALS)) {
    problems.push(`globali scritte: ${globals.join(",")} (attese ${EXPECTED_GLOBALS.join(",")})`);
  }
  if (JSON.stringify([...defined].sort()) !== JSON.stringify(EXPECTED_ELEMENTS)) {
    problems.push(`elementi definiti: ${defined.join(",")}`);
  }
  // Anche le variabili globali implicite contano. Le uniche ammesse oltre al
  // sandbox sono le funzioni dichiarate al primo livello del file stesso
  // (nello scope dello script, non su window).
  const declared = new Set([...src.matchAll(/^function\s+(\w+)/gm)].map((m) => m[1]));
  const base = ["HTMLElement", "customElements", "console", "setTimeout", "confirm", "window"];
  const extra = Object.keys(sandbox).filter((k) => !base.includes(k) && !declared.has(k));
  if (extra.length) problems.push(`variabili globali create: ${extra.join(",")}`);
  return problems;
}

export function audit(src) {
  const problems = scan(src);
  // Il bundle si esegue solo se la scansione testuale è pulita.
  return problems.length ? problems : run(src);
}

function main() {
  const args = process.argv.slice(2);
  const file = args.find((a) => !a.startsWith("--")) || DEFAULT;
  const src = fs.readFileSync(file, "utf8");

  if (args.includes("--self-test")) {
    const cases = {
      fetch: src + '\nfetch("https://example.com/x");',
      global: src + "\nwindow.stolen = 1;",
      implicit: src + "\nleaked = 1;",
      ws: src.replace('type: "quench/get_config"', 'type: "auth/current_user"'),
    };
    let ok = true;
    for (const [name, tampered] of Object.entries(cases)) {
      const found = audit(tampered);
      console.log(`self-test ${name}: ${found.length ? "bloccato" : "NON bloccato"}`);
      ok &&= found.length > 0;
    }
    if (audit(src).length) ok = false;
    process.exit(ok ? 0 : 1);
  }

  const problems = audit(src);
  if (problems.length) {
    console.error(`Audit frontend fallito (${file}):`);
    for (const p of problems) console.error(`  - ${p}`);
    process.exit(1);
  }
  console.log(`Audit frontend OK: ${file}`);
}

main();
