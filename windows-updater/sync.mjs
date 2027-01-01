#!/usr/bin/env node
// Click613 Grocery — Standalone Windows Self Point Updater ($0/month, zero Tab needed).
// Uses your already-installed Google Chrome or Microsoft Edge on your residential internet
// to read the 22 Self Point ("/v2/retailers") stores and push them directly to
// click613/click613-grocery (branch: state) via the GitHub API.
//
// Usage:
//   node sync.mjs                              # scheduled run (respects Shabbos & once-per-day guards)
//   node sync.mjs --force --dispatch-rebuild   # manual full run + immediate live rebuild
//   node sync.mjs --stores moishas             # test a single store (dry or live)
//   node sync.mjs --stores moishas --no-push   # local fetch test without pushing to GitHub
//   node sync.mjs --verify-token               # check that the saved GitHub token works
//   node sync.mjs --headless                   # run browser headless instead of off-screen desktop window

import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";
import zlib from "node:zlib";
import { chromium } from "playwright-core";

const REPO = "click613/click613-grocery";
const BRANCH = "state";
const WORKFLOW_FILE = "daily-refresh.yml";
const MIN_ITEMS = 500;
const MIN_RATIO = 0.70;
const PER_STORE_TIMEOUT_MS = 10 * 60 * 1000;

const DATA_DIR = process.env.CLICK613_DATA_DIR ||
  (process.platform === "win32"
    ? path.join(process.env.LOCALAPPDATA || path.join(os.homedir(), "AppData", "Local"), "Click613Grocery")
    : path.join(os.homedir(), ".click613-grocery"));

const TOKEN_PATH = path.join(DATA_DIR, "token.txt");
const LOG_PATH = path.join(DATA_DIR, "sync.log");
const COUNTS_PATH = path.join(DATA_DIR, "counts.json");
const LAST_DATE_PATH = path.join(DATA_DIR, "last-success-date.txt");
const LOCK_PATH = path.join(DATA_DIR, "running.lock");
const RAW_CACHE_DIR = path.join(DATA_DIR, "raw");

// All 22 unique Self Point stores -> exact 26 .json.gz paths on click613/click613-grocery `state` branch.
export const STORES = [
  // Lakewood (4)
  { id: "lakewood/evergreen", store: "evergreen", origin: "https://www.shopevergreenkosher.com", retailer: 1120, branchRe: /lakewood/i,
    targets: ["projects/grocery-compare/raw/evergreen.json.gz"] },
  { id: "lakewood/gourmet-glatt", store: "gourmet-glatt", origin: "https://gourmetglattl.sites.self-point.com", retailer: 1116, branchRe: /lakewood/i,
    targets: ["projects/grocery-compare/raw/gourmet-glatt.json.gz"] },
  { id: "lakewood/npgs", store: "npgs", origin: "https://www.gonpgs.com", retailer: 1135, branchRe: /jackson|lakewood/i,
    targets: ["projects/grocery-compare/raw/npgs.json.gz"] },
  { id: "lakewood/foodex", store: "foodex", origin: "https://www.foodexsupermarket.com", retailer: 1076, branchRe: /lakewood|jackson|howell|toms/i,
    targets: ["projects/grocery-compare/raw/foodex.json.gz"] },
  // Brooklyn: Boro Park & Flatbush, Williamsburg, Crown Heights (6)
  { id: "brooklyn/pomegranate", store: "pomegranate", origin: "https://www.thepompeopleonline.com", retailer: null, branchRe: /coney|brooklyn|pomegranate/i,
    targets: ["projects/grocery-brooklyn/raw/pomegranate.json.gz"] },
  { id: "brooklyn/glatt-mart", store: "glatt-mart", origin: "https://www.glattmart.com", retailer: null, branchRe: /avenue m|brooklyn|glatt/i,
    targets: ["projects/grocery-brooklyn/raw/glatt-mart.json.gz"] },
  { id: "brooklyn/kosher-corner", store: "kosher-corner", origin: "https://www.koshercornersupermarket.com", retailer: null, branchRe: /mcdonald|brooklyn|kosher corner/i,
    targets: ["projects/grocery-brooklyn/raw/kosher-corner.json.gz"] },
  { id: "brooklyn/hatzlacha", store: "hatzlacha", origin: "https://www.hatzlachakosher.com", retailer: null, branchRe: /bedford|brooklyn|williamsburg|hatzlacha/i,
    targets: ["projects/grocery-brooklyn/raw/hatzlacha.json.gz"] },
  { id: "brooklyn/kahans", store: "kahans", origin: "https://www.kahanskosher.com", retailer: null, branchRe: /kingston|brooklyn|crown/i,
    targets: ["projects/grocery-brooklyn/raw/kahans.json.gz"] },
  { id: "brooklyn/moishas", store: "moishas", origin: "https://shop.moishas.com", retailer: 1074, branchRe: /avenue m|brooklyn/i,
    targets: ["projects/grocery-brooklyn/raw/moishas.json.gz"] },
  // Five Towns + Far Rockaway shared (2 -> 4 paths)
  { id: "fivetowns/gg-cedarhurst", store: "gg-cedarhurst", origin: "https://www.gourmetglattonline.com", retailer: 1058, branchRe: /cedarhurst|spruce/i,
    targets: ["projects/grocery-fivetowns/raw/gg-cedarhurst.json.gz", "projects/grocery-farrockaway/raw/gg-cedarhurst.json.gz"] },
  { id: "fivetowns/rockaway-kosher", store: "rockaway-kosher", origin: "https://www.frankelskosher.com", retailer: null, branchRe: /rockaway|cornaga|frankel/i,
    targets: ["projects/grocery-fivetowns/raw/rockaway-kosher.json.gz", "projects/grocery-farrockaway/raw/rockaway-kosher.json.gz"] },
  // Monsey (4)
  { id: "monsey/evergreen", store: "evergreen", origin: "https://www.shopevergreenkosher.com", retailer: 1120, branchRe: /^monsey/i,
    targets: ["projects/grocery-monsey/raw/evergreen.json.gz"] },
  { id: "monsey/wesley", store: "wesley", origin: "https://www.wesleykosheronline.com", retailer: null, branchRe: /wesley|monsey|spring valley|pomona/i,
    targets: ["projects/grocery-monsey/raw/wesley.json.gz"] },
  { id: "monsey/monsey-glatt", store: "monsey-glatt", origin: "https://www.monseyglattonline.com", retailer: null, branchRe: /monsey|glatt|spring valley/i,
    targets: ["projects/grocery-monsey/raw/monsey-glatt.json.gz"] },
  { id: "monsey/newday", store: "newday", origin: "https://shop.newdaymonsey.com", retailer: null, branchRe: /monsey|newday|new day/i,
    targets: ["projects/grocery-monsey/raw/newday.json.gz"] },
  // KJ / Monroe (2)
  { id: "kj/refresh", store: "refresh", origin: "https://www.refreshsupermarket.com", retailer: null, branchRe: /kiryas|joel|refresh|monroe|kj/i,
    targets: ["projects/grocery-kj/raw/refresh.json.gz"] },
  { id: "kj/gesheft-sp", store: "gesheft-sp", origin: "https://www.gesheftkosher.com", retailer: null, branchRe: /kiryas|joel|gesheft|monroe|kj/i,
    targets: ["projects/grocery-kj/raw/gesheft-sp.json.gz"] },
  // Teaneck + Passaic shared (2 -> 4 paths)
  { id: "teaneck/glatt-express", store: "glatt-express", origin: "https://www.glattexpressonline.com", retailer: null, branchRe: /teaneck|glatt|express/i,
    targets: ["projects/grocery-teaneck/raw/glatt-express.json.gz", "projects/grocery-passaic/raw/glatt-express.json.gz"] },
  { id: "teaneck/cedar", store: "cedar", origin: "https://cedar.sites.self-point.com", retailer: null, branchRe: /teaneck|cedar/i,
    targets: ["projects/grocery-teaneck/raw/cedar.json.gz", "projects/grocery-passaic/raw/cedar.json.gz"] },
  // Passaic (1)
  { id: "passaic/aisle-one", store: "aisle-one", origin: "https://shop.aisleonekosher.com", retailer: null, branchRe: /passaic|aisle|one/i,
    targets: ["projects/grocery-passaic/raw/aisle-one.json.gz"] },
  // Queens (1)
  { id: "queens/arons", store: "arons", origin: "https://www.aronsmarket.com", retailer: null, branchRe: /aron|kissena|flushing|queens/i,
    targets: ["projects/grocery-queens/raw/arons.json.gz"] },
];

const IN_PAGE = `window.__g = async (p) => {
  for (let a = 0; a < 4; a++) {
    const x = await fetch(p, { credentials: "include", headers: { "Accept": "application/json, text/plain, */*", "Pathname": "/" } });
    if (x.status === 200) {
      const t = await x.text();
      try { return JSON.parse(t); }
      catch (e) { if (/^\\s*</.test(t) && p.indexOf("/products?") < 0 && p.indexOf("/tree?") < 0) throw new Error("not json " + p.slice(0, 60)); }
    }
    await new Promise(r => setTimeout(r, 8000 * (a + 1)));
  }
  throw new Error("blocked " + p.slice(0, 80));
};
window.__slim = (p, top) => {
  const b = p.branch || {};
  const n = (p.names && p.names["2"]) || {};
  return {
    id: p.id, pid: p.productId,
    n: n.long || n.short || p.localName || "",
    brand: p.brand && p.brand.names ? (p.brand.names["2"] || "") : "",
    w: p.weight || 0,
    u: p.unitOfMeasure && p.unitOfMeasure.names ? (p.unitOfMeasure.names["2"] || "") : (p.weightUnit && p.weightUnit.names ? p.weightUnit.names["2"] : ""),
    wg: !!p.isWeighable,
    price: b.regularPrice,
    sale: b.salePrice || null,
    oos: !!b.isOutOfStock,
    bc: p.barcode || p.localBarcode || null,
    sp: (b.specials || p.specials || []).slice(0, 2).map(s => ({ d: (s.names && (s.names["2"] || {}).name) || s.description || s.name || "", from: s.startDate, to: s.endDate, t: s.type || s.typeId })),
    cat: top
  };
};`;

function ensureDir(d) { fs.mkdirSync(d, { recursive: true }); }

function log(msg) {
  ensureDir(DATA_DIR);
  const line = `${new Date().toISOString()} ${msg}`;
  try { fs.appendFileSync(LOG_PATH, line + "\n", "utf8"); } catch {}
  console.log(line);
}

export function nyClock(now = new Date()) {
  const parts = new Intl.DateTimeFormat("en-US", {
    timeZone: "America/New_York",
    year: "numeric", month: "2-digit", day: "2-digit",
    weekday: "short", hour: "2-digit", minute: "2-digit", hour12: false
  }).formatToParts(now);
  const get = (t) => parts.find(p => p.type === t)?.value || "";
  const hour = Number(get("hour")) % 24;
  const minute = Number(get("minute"));
  return {
    dateStr: `${get("year")}-${get("month")}-${get("day")}`,
    weekday: get("weekday"), // Sun, Mon, Tue, Wed, Thu, Fri, Sat
    hour,
    minute,
    minutesSinceMidnight: hour * 60 + minute,
  };
}

export function isShabbosWindow(clk) {
  if (clk.weekday === "Sat") return true;
  if (clk.weekday === "Fri" && clk.minutesSinceMidnight >= 15 * 60) return true; // Fri >= 3:00 PM ET
  return false;
}

function readToken() {
  if (process.env.CLICK613_GITHUB_TOKEN?.trim()) return process.env.CLICK613_GITHUB_TOKEN.trim();
  for (const p of [TOKEN_PATH, path.join(path.dirname(fileURLToPath(import.meta.url)), "token.txt")]) {
    try {
      const t = fs.readFileSync(p, "utf8").trim();
      if (t) return t;
    } catch {}
  }
  return null;
}

async function ghApi(token, method, apiPath, body = null) {
  const url = `https://api.github.com${apiPath}`;
  const headers = {
    "Accept": "application/vnd.github+json",
    "Authorization": `Bearer ${token}`,
    "User-Agent": "click613-grocery-windows-updater",
    "X-GitHub-Api-Version": "2022-11-28",
  };
  const opts = { method, headers };
  if (body !== null) {
    headers["Content-Type"] = "application/json";
    opts.body = JSON.stringify(body);
  }
  const resp = await fetch(url, opts);
  const text = await resp.text();
  let json = null;
  try { json = text ? JSON.parse(text) : null; } catch {}
  if (!resp.ok) {
    const err = new Error(`GitHub ${method} ${apiPath} -> HTTP ${resp.status}: ${(json?.message || text).slice(0, 200)}`);
    err.status = resp.status;
    throw err;
  }
  return json;
}

async function verifyToken(token) {
  const repo = await ghApi(token, "GET", `/repos/${REPO}`);
  if (!repo?.permissions?.push) {
    throw new Error(`Token can read ${REPO} but does NOT have push permission (enable Contents: Read and write).`);
  }
  const ref = await ghApi(token, "GET", `/repos/${REPO}/git/ref/heads/${BRANCH}`);
  return { fullName: repo.full_name, stateSha: ref?.object?.sha?.slice(0, 10) };
}

async function launchBrowser({ headless = false, visible = false } = {}) {
  const baseArgs = [
    "--disable-blink-features=AutomationControlled",
    "--no-first-run",
    "--no-default-browser-check",
  ];
  if (!headless && !visible) {
    baseArgs.push("--window-position=-32000,-32000", "--window-size=1366,900");
  }
  const channels = ["chrome", "msedge", undefined];
  let lastErr = null;
  for (const ch of channels) {
    try {
      const opts = { headless, args: baseArgs };
      if (ch) opts.channel = ch;
      const browser = await chromium.launch(opts);
      return { browser, channel: ch || "chromium" };
    } catch (e) {
      lastErr = e;
    }
  }
  throw new Error(`Could not launch Chrome or Microsoft Edge: ${lastErr?.message || lastErr}`);
}

async function fetchOneStore(entry, { headless = false, visible = false } = {}) {
  const t0 = Date.now();
  const { browser, channel } = await launchBrowser({ headless, visible });
  try {
    const context = await browser.newContext({
      locale: "en-US",
      timezoneId: "America/New_York",
      viewport: { width: 1366, height: 900 },
    });
    const page = await context.newPage();
    page.setDefaultTimeout(60000);

    await page.goto(entry.origin + "/", { waitUntil: "load", timeout: 60000 });
    await page.waitForTimeout(9000);
    await page.evaluate(IN_PAGE);

    let r = entry.retailer;
    if (!r) {
      const urls = await page.evaluate(() =>
        performance.getEntriesByType("resource").map(e => e.name)
          .concat([document.documentElement.innerHTML.slice(0, 200000)])
      );
      for (const u of urls) {
        const m = /\/v2\/retailers\/(\d+)|\/r-(\d+)\//.exec(u);
        if (m) { r = Number(m[1] || m[2]); break; }
      }
      if (!r) throw new Error("retailer id not found on the page (Cloudflare challenge or site change)");
    }

    const info = await page.evaluate(async (rid) => {
      try {
        const ret = await window.__g(`/v2/retailers/${rid}/branches?appId=4`);
        const br = ret.branches || [];
        return { branches: br.map(x => ({ id: x.id, name: x.name, city: x.city, location: x.location, phone: x.phone, isActive: x.isActive })) };
      } catch (e) {
        return { branches: [], err: String(e) };
      }
    }, r);

    const br = (info.branches || []).find(x => entry.branchRe.test(`${x.name || ""} ${x.city || ""}`));
    if (!br) throw new Error(`no matching branch found (${info.err || (info.branches || []).length + " branches"})`);
    const b = br.id;

    const cats = await page.evaluate(async ({ rid, bid }) => {
      const t = await window.__g(`/v2/retailers/${rid}/tree?appId=4`);
      return (t.categories || [])
        .filter(c => c.isVisible && (!c.branches || !c.branches[String(bid)] || c.branches[String(bid)].hasVisibleProducts !== false))
        .map(c => [c.id, (c.names || {})["2"] || ""]);
    }, { rid: r, bid: b });

    const items = {};
    let reqs = 0;
    for (const [cid, cname] of cats) {
      let from = 0, total = 1;
      while (from < Math.min(total, 10000)) {
        if (Date.now() - t0 > PER_STORE_TIMEOUT_MS) throw new Error("per-store timeout exceeded");
        const res = await page.evaluate(async ({ rid, bid, catId, catName, start }) => {
          const f = encodeURIComponent(JSON.stringify({
            must: { exists: ["family.id", "family.categoriesPaths.id", "branch.regularPrice"], term: { "branch.isActive": true, "branch.isVisible": true, "family.categoriesPaths.id": catId } },
            mustNot: { term: { "branch.regularPrice": 0 } }
          }));
          const j = await window.__g(`/v2/retailers/${rid}/branches/${bid}/products?appId=4&languageId=2&filters=${f}&from=${start}&size=100`);
          return { total: j.total || 0, items: (j.products || []).map(p => window.__slim(p, catName)) };
        }, { rid: r, bid: b, catId: cid, catName: cname, start: from });
        reqs++;
        total = res.total || 0;
        for (const it of res.items) items[it.id] = it;
        from += 100;
        if (!res.items.length) break;
        await page.waitForTimeout(1100);
      }
    }

    const out = Object.values(items);
    const secs = Math.round((Date.now() - t0) / 1000);
    const meta = {
      store: entry.store,
      origin: entry.origin,
      retailer: r,
      branch: b,
      branchInfo: br,
      count: out.length,
      checked: new Date().toISOString(),
      secs,
    };
    const gz = zlib.gzipSync(Buffer.from(JSON.stringify({ meta, items: out }), "utf8"));
    return { ok: true, id: entry.id, store: entry.store, count: out.length, secs, reqs, channel, gz, targets: entry.targets };
  } catch (e) {
    return { ok: false, id: entry.id, store: entry.store, secs: Math.round((Date.now() - t0) / 1000), error: String(e?.message || e).slice(0, 240) };
  } finally {
    await browser.close().catch(() => {});
  }
}

async function runPool(items, concurrency, fn) {
  const results = [];
  let idx = 0;
  async function worker() {
    while (idx < items.length) {
      const i = idx++;
      results[i] = await fn(items[i]);
    }
  }
  await Promise.all(Array.from({ length: Math.min(concurrency, items.length) }, worker));
  return results;
}

function loadCounts() {
  try { return JSON.parse(fs.readFileSync(COUNTS_PATH, "utf8")); } catch { return {}; }
}

function saveCounts(counts) {
  ensureDir(DATA_DIR);
  fs.writeFileSync(COUNTS_PATH, JSON.stringify(counts, null, 2), "utf8");
}

function validateStoreResult(res, prevCounts) {
  if (!res.ok) return { valid: false, reason: res.error };
  if (res.count < MIN_ITEMS) return { valid: false, reason: `too few items (${res.count} < ${MIN_ITEMS})` };
  const prev = prevCounts[res.id];
  if (prev && res.count < Math.floor(prev * MIN_RATIO)) {
    return { valid: false, reason: `count shrunk (${res.count} < 70% of previous ${prev})` };
  }
  return { valid: true };
}

async function pushToStateBranch(token, validResults) {
  // 1. Upload one blob per unique store gz, reuse blob SHA for shared targets (farrockaway, passaic)
  const treeEntries = [];
  for (const r of validResults) {
    const blob = await ghApi(token, "POST", `/repos/${REPO}/git/blobs`, {
      content: r.gz.toString("base64"),
      encoding: "base64",
    });
    for (const targetPath of r.targets) {
      treeEntries.push({ path: targetPath, mode: "100644", type: "blob", sha: blob.sha });
    }
  }

  // 2. Atomic fast-forward commit on `state` with 422 race retry
  for (let attempt = 1; attempt <= 3; attempt++) {
    const ref = await ghApi(token, "GET", `/repos/${REPO}/git/ref/heads/${BRANCH}`);
    const headSha = ref.object.sha;
    const headCommit = await ghApi(token, "GET", `/repos/${REPO}/git/commits/${headSha}`);
    const baseTreeSha = headCommit.tree.sha;
    const newTree = await ghApi(token, "POST", `/repos/${REPO}/git/trees`, {
      base_tree: baseTreeSha,
      tree: treeEntries,
    });
    const newCommit = await ghApi(token, "POST", `/repos/${REPO}/git/commits`, {
      message: `Windows updater: ${validResults.length} Self Point stores (${treeEntries.length} paths)`,
      tree: newTree.sha,
      parents: [headSha],
    });
    try {
      await ghApi(token, "PATCH", `/repos/${REPO}/git/refs/heads/${BRANCH}`, {
        sha: newCommit.sha,
        force: false,
      });
      return { commitSha: newCommit.sha, pathCount: treeEntries.length };
    } catch (e) {
      if (e.status === 422 && attempt < 3) {
        log(`state branch moved concurrently (attempt ${attempt}), retrying...`);
        await new Promise(r => setTimeout(r, 3000));
        continue;
      }
      throw e;
    }
  }
}

async function dispatchRebuild(token) {
  await ghApi(token, "POST", `/repos/${REPO}/actions/workflows/${WORKFLOW_FILE}/dispatches`, {
    ref: "main",
    inputs: { mode: "no-fetch" },
  });
}

function parseArgs(argv) {
  const opts = { force: false, dispatchRebuild: false, noPush: false, verifyToken: false, headless: false, visible: false, concurrency: 3, stores: null, selfTest: false };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === "--force") opts.force = true;
    else if (a === "--dispatch-rebuild") opts.dispatchRebuild = true;
    else if (a === "--no-push") opts.noPush = true;
    else if (a === "--verify-token") opts.verifyToken = true;
    else if (a === "--headless") opts.headless = true;
    else if (a === "--visible") opts.visible = true;
    else if (a === "--self-test") opts.selfTest = true;
    else if (a === "--concurrency" && argv[i + 1]) opts.concurrency = Math.max(1, Math.min(4, Number(argv[++i]) || 3));
    else if (a === "--stores" && argv[i + 1]) opts.stores = argv[++i].split(",").map(s => s.trim().toLowerCase()).filter(Boolean);
  }
  return opts;
}

function acquireLock() {
  ensureDir(DATA_DIR);
  try {
    if (fs.existsSync(LOCK_PATH)) {
      const ageMs = Date.now() - fs.statSync(LOCK_PATH).mtimeMs;
      if (ageMs < 90 * 60 * 1000) return false;
    }
    fs.writeFileSync(LOCK_PATH, `${process.pid} ${new Date().toISOString()}\n`, "utf8");
    return true;
  } catch { return true; }
}

function releaseLock() {
  try { fs.unlinkSync(LOCK_PATH); } catch {}
}

async function main() {
  const opts = parseArgs(process.argv.slice(2));

  if (opts.selfTest) {
    const targets = STORES.flatMap(s => s.targets);
    const uniqueTargets = new Set(targets);
    const satCheck = isShabbosWindow({ weekday: "Sat", minutesSinceMidnight: 600 });
    const friLateCheck = isShabbosWindow({ weekday: "Fri", minutesSinceMidnight: 16 * 60 });
    const friMornCheck = isShabbosWindow({ weekday: "Fri", minutesSinceMidnight: 2 * 60 + 45 });
    const sunCheck = isShabbosWindow({ weekday: "Sun", minutesSinceMidnight: 2 * 60 + 45 });
    if (STORES.length !== 22 || targets.length !== 26 || uniqueTargets.size !== 26) {
      throw new Error(`Store table mismatch: stores=${STORES.length} targets=${targets.length} unique=${uniqueTargets.size}`);
    }
    if (!satCheck || !friLateCheck || friMornCheck || sunCheck) {
      throw new Error("Shabbos guard check failed");
    }
    console.log(JSON.stringify({ ok: true, stores: STORES.length, targets: targets.length, nyClock: nyClock() }));
    return;
  }

  const token = readToken();
  if (opts.verifyToken) {
    if (!token) { console.error("ERROR: No GitHub token found."); process.exit(2); }
    const info = await verifyToken(token);
    console.log(`OK: Token verified for ${info.fullName} (state branch ${info.stateSha})`);
    return;
  }

  if (!opts.noPush && !token) {
    log("ERROR: Missing GitHub token. Run Install.bat first.");
    process.exit(2);
  }

  const clk = nyClock();
  if (!opts.force && isShabbosWindow(clk)) {
    log(`Skipping run during Shabbos window (${clk.weekday} ${String(clk.hour).padStart(2, "0")}:${String(clk.minute).padStart(2, "0")} ET).`);
    return;
  }

  if (!opts.force && !opts.stores) {
    try {
      const lastDate = fs.readFileSync(LAST_DATE_PATH, "utf8").trim();
      if (lastDate === clk.dateStr) {
        log(`Already completed for ${clk.dateStr} ET; exiting cleanly (use --force to re-run).`);
        return;
      }
    } catch {}
  }

  if (!acquireLock()) {
    log("Another Click613 grocery updater run is already in progress; exiting.");
    return;
  }

  try {
    let selected = STORES;
    if (opts.stores) {
      selected = STORES.filter(s => opts.stores.includes(s.id.toLowerCase()) || opts.stores.includes(s.store.toLowerCase()));
      if (!selected.length) throw new Error(`No stores matched --stores=${opts.stores.join(",")}`);
    }

    const prevCounts = loadCounts();
    ensureDir(RAW_CACHE_DIR);
    log(`Starting Self Point sync (${selected.length} stores, concurrency=${opts.concurrency}, NY=${clk.dateStr} ${clk.weekday} ${String(clk.hour).padStart(2, "0")}:${String(clk.minute).padStart(2, "0")})`);

    // Pass 1
    const pass1 = await runPool(selected, opts.concurrency, async (entry) => {
      const r = await fetchOneStore(entry, { headless: opts.headless, visible: opts.visible });
      const v = validateStoreResult(r, prevCounts);
      log(v.valid
        ? `  [OK]   ${entry.id}: ${r.count} items (${r.secs}s, ${r.channel})`
        : `  [FAIL] ${entry.id}: ${v.reason} (${r.secs}s)`);
      return { entry, res: r, valid: v.valid, reason: v.reason };
    });

    const succeeded = new Map();
    const failedPass1 = [];
    for (const row of pass1) {
      if (row.valid) succeeded.set(row.entry.id, row.res);
      else failedPass1.push(row.entry);
    }

    // Pass 2 cooldown retry for any transient failures
    if (failedPass1.length > 0 && failedPass1.length <= 10) {
      log(`Cooling down 60s before retrying ${failedPass1.length} failed store(s) at concurrency=2...`);
      await new Promise(r => setTimeout(r, 60000));
      const pass2 = await runPool(failedPass1, 2, async (entry) => {
        const r = await fetchOneStore(entry, { headless: opts.headless, visible: opts.visible });
        const v = validateStoreResult(r, prevCounts);
        log(v.valid
          ? `  [OK-R] ${entry.id}: ${r.count} items (${r.secs}s, ${r.channel})`
          : `  [FAIL] ${entry.id}: ${v.reason} (${r.secs}s)`);
        return { entry, res: r, valid: v.valid };
      });
      for (const row of pass2) {
        if (row.valid) succeeded.set(row.entry.id, row.res);
      }
    }

    const validList = Array.from(succeeded.values());
    for (const r of validList) {
      prevCounts[r.id] = r.count;
      try { fs.writeFileSync(path.join(RAW_CACHE_DIR, r.id.replace("/", "_") + ".json.gz"), r.gz); } catch {}
    }
    saveCounts(prevCounts);

    log(`Finished store reads: ${validList.length}/${selected.length} valid.`);

    if (!opts.noPush && validList.length > 0) {
      const pushed = await pushToStateBranch(token, validList);
      log(`Pushed ${validList.length} store(s) (${pushed.pathCount} paths) to ${REPO}:${BRANCH} commit ${pushed.commitSha.slice(0, 10)}`);

      // If run at/after 3:35 AM ET (e.g., laptop woke up in the morning after GitHub's 3:37 AM scheduled run)
      // OR explicitly requested via --dispatch-rebuild, trigger GitHub Actions mode=no-fetch so live sites update immediately!
      const nowClk = nyClock();
      const afterScheduledWindow = nowClk.minutesSinceMidnight >= (3 * 60 + 35);
      if (opts.dispatchRebuild || (!opts.stores && afterScheduledWindow)) {
        try {
          await dispatchRebuild(token);
          log(`Triggered GitHub Actions ${WORKFLOW_FILE} (mode=no-fetch) so live sites rebuild within ~5 min.`);
        } catch (e) {
          log(`Note: state push succeeded, but workflow_dispatch returned: ${e.message} (make sure token has Actions: Read and write)`);
        }
      }
    }

    if (!opts.stores && validList.length >= Math.min(21, selected.length)) {
      fs.writeFileSync(LAST_DATE_PATH, clk.dateStr, "utf8");
    }

    if (validList.length === 0) process.exit(1);
  } finally {
    releaseLock();
  }
}

main().catch((err) => {
  log(`FATAL: ${err?.stack || err}`);
  process.exit(1);
});
