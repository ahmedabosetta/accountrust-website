import zlib from "node:zlib";

const API = "https://api.didww.com/v3";
const AUTH = "https://auth.didww.com/token";
const API_VERSION = "2026-11-19";
const RETRY_GAP_MS = 30 * 1000;
const CACHE_MS = 60 * 1000;
const POLL_MS = 1500;
const MAX_POLLS = 25;

const localTime = new Intl.DateTimeFormat("en-CA", {
  timeZone: "America/Edmonton",
  weekday: "short",
  month: "short",
  day: "numeric",
  year: "numeric",
  hour: "numeric",
  minute: "2-digit",
});

export function didwwConfigured() {
  return Boolean(process.env.DIDWW_API_KEY);
}

export function parseCsv(text) {
  const rows = [];
  let row = [];
  let cell = "";
  let quoted = false;
  const src = text.replace(/^\uFEFF/, "");
  for (let i = 0; i < src.length; i++) {
    const c = src[i];
    if (quoted) {
      if (c === '"' && src[i + 1] === '"') {
        cell += '"';
        i++;
      } else if (c === '"') quoted = false;
      else cell += c;
    } else if (c === '"') quoted = true;
    else if (c === ",") {
      row.push(cell);
      cell = "";
    } else if (c === "\n") {
      row.push(cell.replace(/\r$/, ""));
      rows.push(row);
      row = [];
      cell = "";
    } else cell += c;
  }
  if (cell || row.length) rows.push([...row, cell.replace(/\r$/, "")]);

  const [header = [], ...body] = rows;
  return body
    .filter((r) => r.length === header.length)
    .map((r) => Object.fromEntries(header.map((name, i) => [name.trim(), r[i].trim()])));
}

const utcMs = (s) => Date.parse(`${s.slice(0, 19).replace(" ", "T")}Z`);

function formatNumber(number) {
  if (!/^\d{7,15}$/.test(number)) return number || "Unknown";
  return number.length === 10 ? `+1${number}` : `+${number}`;
}

// The two logs name the other person's columns differently.
const COLUMNS = {
  incoming: { number: "Source Number", country: "Source Country", seconds: "Duration (sec)" },
  outgoing: { number: "Destination Number", country: "Destination Country", seconds: "Call Duration (sec)" },
};

/**
 * One entry per call, oldest first. When the phone system rejects an incoming call, the caller's
 * network retries within seconds and every retry is a new row with a new Call ID, so back-to-back
 * rejections from the same number count as one call.
 */
export function toCalls(rows, direction) {
  const columns = COLUMNS[direction];
  const calls = [];
  const lastRejected = new Map();
  const sorted = rows
    .filter((r) => r["Date/Time Start (UTC)"] && r["Date/Time End (UTC)"])
    .sort((a, b) => (a["Date/Time Start (UTC)"] < b["Date/Time Start (UTC)"] ? -1 : 1));

  for (const r of sorted) {
    const start = utcMs(r["Date/Time Start (UTC)"]);
    const end = utcMs(r["Date/Time End (UTC)"]);
    const number = r[columns.number];
    let result = "answered";
    if (!r["Date/Time Connect (UTC)"]) {
      // 487 is "cancelled by the caller"; any other unanswered incoming call was refused by the phone system.
      if (direction === "outgoing") result = "no_answer";
      else result = r["Disconnect Code"] === "487" ? "missed" : "fault";
    }

    const previous = lastRejected.get(number);
    if (result === "fault" && previous && start - previous.end <= RETRY_GAP_MS) {
      previous.end = end;
      continue;
    }
    const call = {
      id: r["Call ID"],
      direction,
      start: new Date(start).toISOString(),
      startLocal: localTime.format(start),
      number: formatNumber(number),
      country: r[columns.country] || "",
      result,
      seconds: result === "answered" ? Number(r[columns.seconds]) || 0 : Math.round((end - start) / 1000),
    };
    calls.push(call);
    if (result === "fault") lastRejected.set(number, { end });
    else lastRejected.delete(number);
  }
  return calls;
}

async function request(url, options = {}) {
  const resp = await fetch(url, { ...options, signal: AbortSignal.timeout(15000) });
  if (!resp.ok) throw new Error(`DIDWW ${resp.status} on ${new URL(url).pathname}`);
  return resp;
}

const stamp = (d) => d.toISOString().slice(0, 19).replace("T", " ");

async function fetchLog(exportType, headers, filters) {
  const created = await request(`${API}/exports`, {
    method: "POST",
    headers,
    body: JSON.stringify({
      data: { type: "exports", attributes: { export_type: exportType, filters } },
    }),
  });
  let item = (await created.json()).data;
  for (let i = 0; String(item.attributes.status).toLowerCase() !== "completed"; i++) {
    if (i >= MAX_POLLS) throw new Error("DIDWW export timed out");
    await new Promise((resolve) => setTimeout(resolve, POLL_MS));
    item = (await (await request(`${API}/exports/${item.id}`, { headers })).json()).data;
  }

  const file = item.attributes.url.split("/").pop();
  const gz = await request(`${API}/exports/${file}`, { headers: { Authorization: headers.Authorization } });
  return parseCsv(zlib.gunzipSync(Buffer.from(await gz.arrayBuffer())).toString("utf8"));
}

async function fetchCalls() {
  const tokenResp = await request(AUTH, {
    method: "POST",
    headers: { "Api-Key": process.env.DIDWW_API_KEY, "Content-Type": "application/json" },
    // Creating an export is a POST, which a "read" token may not do.
    body: JSON.stringify({ aud: "api.didww.com", api_version: API_VERSION, scope: "full", expires_in: 300 }),
  });
  const headers = {
    Authorization: `Bearer ${(await tokenResp.json()).access_token}`,
    Accept: "application/vnd.api+json",
    "Content-Type": "application/vnd.api+json",
  };

  // DIDWW keeps the current month and the two before it, and rejects a range ending in the future.
  const now = new Date();
  const from = new Date(Date.UTC(now.getUTCFullYear(), now.getUTCMonth() - 2, 1));
  const to = new Date(Math.max(from.getTime() + 1000, now.getTime() - 60 * 1000));
  const filters = { from: stamp(from), to: stamp(to) };
  const [incoming, outgoing] = await Promise.all([
    fetchLog("cdr_in", headers, filters),
    fetchLog("cdr_out", headers, filters),
  ]);
  const calls = [...toCalls(incoming, "incoming"), ...toCalls(outgoing, "outgoing")];
  calls.sort((x, y) => (x.start < y.start ? 1 : -1));
  return { calls, fetchedAt: now.toISOString() };
}

let cache = null;
let inFlight = null;

/** Incoming and outgoing calls, newest first, cached for a minute so refreshing does not pile up exports at DIDWW. */
export async function getCalls() {
  if (cache && Date.now() - Date.parse(cache.fetchedAt) < CACHE_MS) return cache;
  inFlight ??= fetchCalls().finally(() => {
    inFlight = null;
  });
  cache = await inFlight;
  return cache;
}
