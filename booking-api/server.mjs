import http from "node:http";
import crypto from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import { DatabaseSync } from "node:sqlite";
import { didwwConfigured, getCalls } from "./didww.mjs";
import { sendBookingEmails, sendContactEmail } from "./mailer.mjs";

const PORT = Number(process.env.PORT || 4000);
const HOST = process.env.HOST || "127.0.0.1";
const DB_PATH =
  process.env.DB_PATH || "/var/lib/accountrust-booking/bookings.db";
const SESSION_COOKIE = "at_admin_session";
const SESSION_TTL_MS = 7 * 24 * 60 * 60 * 1000; // 7 days
const TIMEZONE = "America/Edmonton";

const SERVICES = [
  {
    slug: "free-intro-call",
    name: { en: "Free 15-min intro call", fr: "Appel découverte gratuit de 15 min" },
    price: "Free",
    durationMin: 15,
    blurb: {
      en: "A short call about your books, taxes or Odoo. We tell you what you need and what it costs.",
      fr: "Un court appel sur vos livres, vos impôts ou Odoo. Nous vous disons ce qu’il vous faut et ce que cela coûte.",
    },
  },
  {
    slug: "corporate",
    name: { en: "Corporate", fr: "Entreprises (sociétés)" },
    price: "$1,000",
    durationMin: 60,
    blurb: {
      en: "Incorporation, corporate tax, GST, payroll and CRA compliance.",
      fr: "Incorporation, impôts des sociétés, TPS, paie et conformité avec l’ARC.",
    },
  },
  {
    slug: "partnership-sole-proprietor",
    name: {
      en: "Partnership & Sole Proprietor",
      fr: "Sociétés de personnes et entreprises individuelles",
    },
    price: "$175",
    durationMin: 60,
    blurb: {
      en: "Yearly returns for business, rental and sub-contractor income.",
      fr: "Déclarations annuelles pour revenus d’entreprise, de location et de sous-traitance.",
    },
  },
  {
    slug: "personal",
    name: { en: "Personal Accounting Services", fr: "Services fiscaux personnels" },
    price: "$49.99",
    durationMin: 60,
    blurb: {
      en: "Yearly personal tax returns with the slips and receipts you bring.",
      fr: "Déclarations personnelles annuelles avec les feuillets et reçus que vous apportez.",
    },
  },
  {
    slug: "bookkeeping",
    name: { en: "Bookkeeping", fr: "Tenue de livres" },
    price: "$60/hr",
    durationMin: 60,
    blurb: {
      en: "Ongoing bookkeeping so your records stay ready for tax time.",
      fr: "Tenue de livres continue pour que vos registres restent prêts pour les impôts.",
    },
  },
  {
    slug: "odoo-consultation",
    name: { en: "Odoo ERP Consultation", fr: "Consultation ERP Odoo" },
    price: "Consultation",
    durationMin: 60,
    blurb: {
      en: "Odoo implementation, Canadian accounting setup, migration and training.",
      fr: "Mise en œuvre d’Odoo, configuration comptable canadienne, migration et formation.",
    },
  },
];

// Ensure DB directory exists
fs.mkdirSync(path.dirname(DB_PATH), { recursive: true });
const db = new DatabaseSync(DB_PATH);
db.exec("PRAGMA journal_mode = WAL;");
db.exec("PRAGMA foreign_keys = ON;");

db.exec(`
  CREATE TABLE IF NOT EXISTS bookings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ref_code TEXT NOT NULL UNIQUE,
    service_slug TEXT NOT NULL,
    service_name TEXT NOT NULL,
    date TEXT NOT NULL,
    time_slot TEXT NOT NULL,
    duration_min INTEGER NOT NULL DEFAULT 60,
    client_name TEXT NOT NULL,
    client_email TEXT NOT NULL,
    client_phone TEXT NOT NULL DEFAULT '',
    notes TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'pending',
    locale TEXT NOT NULL DEFAULT 'en',
    created_at TEXT NOT NULL
  );

  CREATE INDEX IF NOT EXISTS idx_bookings_date_slot ON bookings(date, time_slot);

  CREATE TABLE IF NOT EXISTS availability_rules (
    day_of_week INTEGER PRIMARY KEY,
    enabled INTEGER NOT NULL DEFAULT 0,
    start_time TEXT NOT NULL DEFAULT '09:00',
    end_time TEXT NOT NULL DEFAULT '17:00',
    slot_minutes INTEGER NOT NULL DEFAULT 60
  );

  CREATE TABLE IF NOT EXISTS blocked_dates (
    date TEXT PRIMARY KEY,
    reason TEXT NOT NULL DEFAULT ''
  );

  CREATE TABLE IF NOT EXISTS admin_users (
    username TEXT PRIMARY KEY,
    password_hash TEXT NOT NULL
  );

  CREATE TABLE IF NOT EXISTS sessions (
    token TEXT PRIMARY KEY,
    username TEXT NOT NULL,
    expires_at INTEGER NOT NULL
  );

  CREATE TABLE IF NOT EXISTS contact_messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT NOT NULL,
    phone TEXT NOT NULL DEFAULT '',
    topic TEXT NOT NULL DEFAULT '',
    message TEXT NOT NULL,
    locale TEXT NOT NULL DEFAULT 'en',
    created_at TEXT NOT NULL
  );
`);

// Seed default availability rules (Mon-Fri 09:00-17:00, 60 min slots)
const ruleCount = db
  .prepare("SELECT COUNT(*) AS cnt FROM availability_rules")
  .get().cnt;
if (ruleCount === 0) {
  const insertRule = db.prepare(
    "INSERT INTO availability_rules (day_of_week, enabled, start_time, end_time, slot_minutes) VALUES (?, ?, ?, ?, ?)"
  );
  for (let d = 0; d <= 6; d++) {
    const enabled = d >= 1 && d <= 5 ? 1 : 0;
    insertRule.run(d, enabled, "09:00", "17:00", 60);
  }
}

function hashPassword(password) {
  const salt = crypto.randomBytes(16).toString("hex");
  const derived = crypto.scryptSync(password, salt, 64).toString("hex");
  return `${salt}:${derived}`;
}

function verifyPassword(password, stored) {
  const parts = String(stored).split(":");
  if (parts.length !== 2) return false;
  const [salt, keyHex] = parts;
  const derived = crypto.scryptSync(password, salt, 64);
  const keyBuf = Buffer.from(keyHex, "hex");
  if (derived.length !== keyBuf.length) return false;
  return crypto.timingSafeEqual(derived, keyBuf);
}

// Bootstrap admin user if none exists
const adminCount = db
  .prepare("SELECT COUNT(*) AS cnt FROM admin_users")
  .get().cnt;
if (adminCount === 0) {
  const generatedPassword = crypto.randomBytes(18).toString("base64url");
  const hash = hashPassword(generatedPassword);
  db.prepare("INSERT INTO admin_users (username, password_hash) VALUES (?, ?)").run(
    "admin",
    hash
  );
  console.log("========================================");
  console.log("BOOTSTRAPPED ADMIN USER");
  console.log("Username: admin");
  console.log(`Password: ${generatedPassword}`);
  console.log("========================================");
}

if (process.argv.includes("--init-only")) {
  db.close();
  process.exit(0);
}

// Simple in-memory rate limiter
const rateBuckets = new Map();
function checkRateLimit(key, maxRequests, windowMs) {
  const now = Date.now();
  const bucket = rateBuckets.get(key) || [];
  const fresh = bucket.filter((ts) => now - ts < windowMs);
  if (fresh.length >= maxRequests) {
    rateBuckets.set(key, fresh);
    return false;
  }
  fresh.push(now);
  rateBuckets.set(key, fresh);
  return true;
}

// Periodically clean up expired sessions and rate buckets
setInterval(() => {
  const now = Date.now();
  db.prepare("DELETE FROM sessions WHERE expires_at < ?").run(now);
  for (const [k, arr] of rateBuckets.entries()) {
    const fresh = arr.filter((ts) => now - ts < 15 * 60 * 1000);
    if (fresh.length === 0) rateBuckets.delete(k);
    else rateBuckets.set(k, fresh);
  }
}, 10 * 60 * 1000).unref();

// A single long token with case flipping mid-word, e.g. "UOJuZXYYBaBNUJEjUSDwDGeN".
function looksRandom(text) {
  const t = String(text || "").trim();
  if (t.length < 10 || /\s/.test(t) || !/^[A-Za-z]+$/.test(t)) return false;
  const flips = (t.match(/[a-z][A-Z]|[A-Z]{2}[a-z]/g) || []).length;
  return flips >= 3;
}

const BLOCKED_EMAIL_DOMAINS = new Set([
  "jmailservice.com",
  "mailinator.com",
  "guerrillamail.com",
  "tempmail.com",
]);

function contactSpamReason(body, name, email, message) {
  if (String(body.website || "").trim()) return "honeypot";
  const elapsed = Number(body.elapsedMs);
  if (!Number.isFinite(elapsed)) return "no form timing";
  if (elapsed < 3000) return "submitted too fast";
  if (looksRandom(name) && looksRandom(message)) return "random text";
  const domain = String(email || "").split("@")[1]?.toLowerCase() || "";
  if (BLOCKED_EMAIL_DOMAINS.has(domain)) return `blocked domain (${domain})`;
  return "";
}

async function verifyTurnstile(token, ip) {
  const secret = process.env.TURNSTILE_SECRET_KEY;
  if (!secret) return true; // Not configured yet
  if (!token) return false;
  try {
    const resp = await fetch(
      "https://challenges.cloudflare.com/turnstile/v0/siteverify",
      {
        method: "POST",
        headers: { "Content-Type": "application/x-www-form-urlencoded" },
        body: new URLSearchParams({
          secret,
          response: String(token),
          remoteip: ip,
        }),
      }
    );
    const data = await resp.json();
    return Boolean(data.success);
  } catch (err) {
    console.error("[turnstile] Verification error:", err);
    return true; // Fail open on network outage so real leads aren't lost
  }
}

function getClientIp(req) {
  const xff = req.headers["x-forwarded-for"];
  if (typeof xff === "string" && xff.trim()) {
    return xff.split(",")[0].trim();
  }
  return req.socket.remoteAddress || "unknown";
}

function sendJson(res, status, data, extraHeaders = {}) {
  const body = JSON.stringify(data);
  res.writeHead(status, {
    "Content-Type": "application/json; charset=utf-8",
    "Cache-Control": "no-store",
    ...extraHeaders,
  });
  res.end(body);
}

function readJsonBody(req, maxBytes = 64 * 1024) {
  return new Promise((resolve, reject) => {
    let size = 0;
    const chunks = [];
    req.on("data", (chunk) => {
      size += chunk.length;
      if (size > maxBytes) {
        reject(new Error("BODY_TOO_LARGE"));
        req.destroy();
        return;
      }
      chunks.push(chunk);
    });
    req.on("end", () => {
      if (chunks.length === 0) return resolve({});
      try {
        resolve(JSON.parse(Buffer.concat(chunks).toString("utf8")));
      } catch {
        reject(new Error("INVALID_JSON"));
      }
    });
    req.on("error", reject);
  });
}

function parseCookies(req) {
  const header = req.headers.cookie || "";
  const out = {};
  for (const part of header.split(";")) {
    const idx = part.indexOf("=");
    if (idx === -1) continue;
    const k = part.slice(0, idx).trim();
    const v = part.slice(idx + 1).trim();
    if (k) out[k] = decodeURIComponent(v);
  }
  return out;
}

function getAuthenticatedAdmin(req) {
  const cookies = parseCookies(req);
  const token = cookies[SESSION_COOKIE];
  if (!token) return null;
  const row = db
    .prepare("SELECT token, username, expires_at FROM sessions WHERE token = ?")
    .get(token);
  if (!row) return null;
  if (row.expires_at < Date.now()) {
    db.prepare("DELETE FROM sessions WHERE token = ?").run(token);
    return null;
  }
  return { username: row.username, token: row.token };
}

function isValidDateStr(s) {
  return typeof s === "string" && /^\d{4}-\d{2}-\d{2}$/.test(s);
}

function isValidTimeStr(s) {
  return typeof s === "string" && /^\d{2}:\d{2}$/.test(s);
}

function parseMinutes(hhmm) {
  const [h, m] = hhmm.split(":").map(Number);
  return h * 60 + m;
}

function formatMinutes(total) {
  const h = Math.floor(total / 60);
  const m = total % 60;
  return `${String(h).padStart(2, "0")}:${String(m).padStart(2, "0")}`;
}

function getDayOfWeekFromDateStr(dateStr) {
  const [y, m, d] = dateStr.split("-").map(Number);
  return new Date(Date.UTC(y, m - 1, d)).getUTCDay();
}

function getAvailableSlotsForDate(dateStr) {
  const blocked = db
    .prepare("SELECT date, reason FROM blocked_dates WHERE date = ?")
    .get(dateStr);
  if (blocked) {
    return { blocked: true, reason: blocked.reason || "", slots: [] };
  }

  const dow = getDayOfWeekFromDateStr(dateStr);
  const rule = db
    .prepare("SELECT * FROM availability_rules WHERE day_of_week = ?")
    .get(dow);
  if (!rule || !rule.enabled) {
    return { blocked: false, reason: "", slots: [] };
  }

  const startMin = parseMinutes(rule.start_time);
  const endMin = parseMinutes(rule.end_time);
  const step = Math.max(15, Number(rule.slot_minutes) || 60);

  const bookedRows = db
    .prepare(
      "SELECT time_slot FROM bookings WHERE date = ? AND status != 'cancelled'"
    )
    .all(dateStr);
  const bookedSet = new Set(bookedRows.map((r) => r.time_slot));

  const slots = [];
  for (let t = startMin; t + step <= endMin; t += step) {
    const slot = formatMinutes(t);
    if (!bookedSet.has(slot)) {
      slots.push(slot);
    }
  }

  return { blocked: false, reason: "", slots };
}

function generateRefCode() {
  return "AT-" + crypto.randomBytes(3).toString("hex").toUpperCase();
}

const server = http.createServer(async (req, res) => {
  try {
    const url = new URL(req.url || "/", `http://${req.headers.host || "localhost"}`);
    const pathname = url.pathname;
    const method = req.method || "GET";

    // Public: GET /api/services
    if (method === "GET" && pathname === "/api/services") {
      return sendJson(res, 200, { services: SERVICES, timezone: TIMEZONE });
    }

    // Public: GET /api/availability?date=YYYY-MM-DD&service=<slug>
    if (method === "GET" && pathname === "/api/availability") {
      const dateStr = url.searchParams.get("date") || "";
      if (!isValidDateStr(dateStr)) {
        return sendJson(res, 400, { error: "Invalid date format. Use YYYY-MM-DD." });
      }
      const result = getAvailableSlotsForDate(dateStr);
      return sendJson(res, 200, {
        date: dateStr,
        timezone: TIMEZONE,
        ...result,
      });
    }

    // Public: POST /api/bookings
    if (method === "POST" && pathname === "/api/bookings") {
      const ip = getClientIp(req);
      if (!checkRateLimit(`book:${ip}`, 10, 15 * 60 * 1000)) {
        return sendJson(res, 429, { error: "Too many booking requests. Please try again later." });
      }

      const body = await readJsonBody(req);
      const serviceSlug = String(body.serviceSlug || body.service_slug || "").trim();
      const date = String(body.date || "").trim();
      const timeSlot = String(body.timeSlot || body.time_slot || "").trim();
      const clientName = String(body.clientName || body.client_name || "").trim();
      const clientEmail = String(body.clientEmail || body.client_email || "").trim();
      const clientPhone = String(body.clientPhone || body.client_phone || "").trim();
      const notes = String(body.notes || "").trim().slice(0, 1500);
      const locale = body.locale === "fr" ? "fr" : "en";

      const service = SERVICES.find((s) => s.slug === serviceSlug);
      if (!service) {
        return sendJson(res, 400, { error: "Invalid service selected." });
      }
      if (!isValidDateStr(date)) {
        return sendJson(res, 400, { error: "Invalid date." });
      }
      if (!isValidTimeStr(timeSlot)) {
        return sendJson(res, 400, { error: "Invalid time slot." });
      }
      if (!clientName || clientName.length < 2) {
        return sendJson(res, 400, { error: "Please enter your name." });
      }
      if (!clientEmail || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(clientEmail)) {
        return sendJson(res, 400, { error: "Please enter a valid email address." });
      }

      // Check availability
      const avail = getAvailableSlotsForDate(date);
      if (avail.blocked || !avail.slots.includes(timeSlot)) {
        return sendJson(res, 409, {
          error: "That time slot is no longer available. Please choose another.",
        });
      }

      // Double-check no non-cancelled booking exists
      const existing = db
        .prepare(
          "SELECT id FROM bookings WHERE date = ? AND time_slot = ? AND status != 'cancelled'"
        )
        .get(date, timeSlot);
      if (existing) {
        return sendJson(res, 409, {
          error: "That time slot is already booked. Please choose another.",
        });
      }

      const refCode = generateRefCode();
      const createdAt = new Date().toISOString();
      const serviceName = service.name[locale] || service.name.en;

      const info = db
        .prepare(
          `INSERT INTO bookings (
            ref_code, service_slug, service_name, date, time_slot, duration_min,
            client_name, client_email, client_phone, notes, status, locale, created_at
          ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?, ?)`
        )
        .run(
          refCode,
          service.slug,
          serviceName,
          date,
          timeSlot,
          service.durationMin,
          clientName,
          clientEmail,
          clientPhone,
          notes,
          locale,
          createdAt
        );

      const booking = db
        .prepare("SELECT * FROM bookings WHERE id = ?")
        .get(info.lastInsertRowid);

      // Fire-and-forget email notifications (errors logged inside mailer)
      sendBookingEmails(booking).catch((err) =>
        console.error("[mailer] Unhandled booking email error:", err)
      );

      return sendJson(res, 201, { ok: true, refCode, booking });
    }

    // Public: POST /api/booking-events (a visitor picked a time; logged, not stored)
    if (method === "POST" && pathname === "/api/booking-events") {
      if (!checkRateLimit(`event:${getClientIp(req)}`, 30, 15 * 60 * 1000)) {
        return sendJson(res, 429, { error: "Too many requests." });
      }
      const body = await readJsonBody(req);
      const service = SERVICES.find((s) => s.slug === body.serviceSlug);
      if (!service) {
        return sendJson(res, 400, { error: "Invalid service selected." });
      }
      const page = String(body.page || "").replace(/[^\w/-]/g, "").slice(0, 120);
      console.log(
        `[booking] Time picked: service=${service.slug} page=${page} ad=${body.fromAd === true ? "yes" : "no"}`
      );
      return sendJson(res, 200, { ok: true });
    }

    // Public: POST /api/contact
    if (method === "POST" && pathname === "/api/contact") {
      const ip = getClientIp(req);
      if (!checkRateLimit(`contact:${ip}`, 3, 15 * 60 * 1000)) {
        return sendJson(res, 429, {
          error: "Too many messages sent. Please try again later.",
        });
      }

      const body = await readJsonBody(req);
      const name = String(body.name || "").trim();
      const email = String(body.email || "").trim();
      const phone = String(body.phone || "").trim().slice(0, 60);
      const topic = String(body.topic || body.service || "").trim().slice(0, 120);
      const message = String(body.message || "").trim().slice(0, 3000);
      const locale = body.locale === "fr" ? "fr" : "en";

      if (!name || name.length < 2) {
        return sendJson(res, 400, { error: "Please enter your name." });
      }
      if (!email || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
        return sendJson(res, 400, { error: "Please enter a valid email address." });
      }
      if (!message || message.length < 3) {
        return sendJson(res, 400, { error: "Please enter your message." });
      }

      const spamReason = contactSpamReason(body, name, email, message);
      if (spamReason) {
        console.warn(`[contact] Dropped spam from ${ip}: ${spamReason}`);
        return sendJson(res, 200, { ok: true });
      }

      const turnstileOk = await verifyTurnstile(body.turnstileToken, ip);
      if (!turnstileOk) {
        console.warn(`[contact] Rejected message from ${ip}: turnstile failed`);
        return sendJson(res, 403, {
          code: "turnstile",
          error: "The security check did not complete. Please try again or call 780-652-6097.",
        });
      }

      const cutoff = new Date(Date.now() - 24 * 60 * 60 * 1000).toISOString();
      const dup = db
        .prepare(
          `SELECT id FROM contact_messages
           WHERE created_at >= ? AND (lower(email) = lower(?) OR message = ?)
           LIMIT 1`
        )
        .get(cutoff, email, message);
      if (dup) {
        console.warn(`[contact] Dropped duplicate from ${ip} (${email})`);
        return sendJson(res, 200, { ok: true });
      }

      const createdAt = new Date().toISOString();
      const info = db
        .prepare(
          `INSERT INTO contact_messages (name, email, phone, topic, message, locale, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?)`
        )
        .run(name, email, phone, topic, message, locale, createdAt);

      const saved = {
        id: Number(info.lastInsertRowid),
        name,
        email,
        phone,
        topic,
        message,
        locale,
        created_at: createdAt,
      };

      try {
        await sendContactEmail(saved);
      } catch (err) {
        console.error("[mailer] Failed to send contact email:", err);
      }

      return sendJson(res, 200, { ok: true });
    }

    // Admin: POST /api/admin/login
    if (method === "POST" && pathname === "/api/admin/login") {
      const ip = getClientIp(req);
      if (!checkRateLimit(`login:${ip}`, 10, 15 * 60 * 1000)) {
        return sendJson(res, 429, { error: "Too many login attempts. Try again later." });
      }

      const body = await readJsonBody(req);
      const username = String(body.username || "").trim();
      const password = String(body.password || "");

      const user = db
        .prepare("SELECT username, password_hash FROM admin_users WHERE username = ?")
        .get(username);
      if (!user || !verifyPassword(password, user.password_hash)) {
        return sendJson(res, 401, { error: "Invalid username or password." });
      }

      const token = crypto.randomBytes(32).toString("hex");
      const expiresAt = Date.now() + SESSION_TTL_MS;
      db.prepare(
        "INSERT INTO sessions (token, username, expires_at) VALUES (?, ?, ?)"
      ).run(token, user.username, expiresAt);

      const isHttps =
        req.headers["x-forwarded-proto"] === "https" ||
        process.env.COOKIE_SECURE !== "false";
      const cookieParts = [
        `${SESSION_COOKIE}=${encodeURIComponent(token)}`,
        "Path=/",
        "HttpOnly",
        "SameSite=Lax",
        `Max-Age=${Math.floor(SESSION_TTL_MS / 1000)}`,
      ];
      if (isHttps) cookieParts.push("Secure");

      return sendJson(
        res,
        200,
        { ok: true, username: user.username },
        { "Set-Cookie": cookieParts.join("; ") }
      );
    }

    // Admin: POST /api/admin/logout
    if (method === "POST" && pathname === "/api/admin/logout") {
      const admin = getAuthenticatedAdmin(req);
      if (admin) {
        db.prepare("DELETE FROM sessions WHERE token = ?").run(admin.token);
      }
      const isHttps =
        req.headers["x-forwarded-proto"] === "https" ||
        process.env.COOKIE_SECURE !== "false";
      const cookieParts = [
        `${SESSION_COOKIE}=`,
        "Path=/",
        "HttpOnly",
        "SameSite=Lax",
        "Max-Age=0",
      ];
      if (isHttps) cookieParts.push("Secure");

      return sendJson(
        res,
        200,
        { ok: true },
        { "Set-Cookie": cookieParts.join("; ") }
      );
    }

    // All remaining /api/admin/* endpoints require auth
    if (pathname.startsWith("/api/admin/")) {
      const admin = getAuthenticatedAdmin(req);
      if (!admin) {
        return sendJson(res, 401, { error: "Unauthorized" });
      }

      // GET /api/admin/me
      if (method === "GET" && pathname === "/api/admin/me") {
        return sendJson(res, 200, { authenticated: true, username: admin.username });
      }

      // GET /api/admin/bookings
      if (method === "GET" && pathname === "/api/admin/bookings") {
        const bookings = db
          .prepare(
            "SELECT * FROM bookings ORDER BY date DESC, time_slot DESC, id DESC"
          )
          .all();
        return sendJson(res, 200, { bookings });
      }

      // PATCH /api/admin/bookings/:id
      const bookingMatch = pathname.match(/^\/api\/admin\/bookings\/(\d+)$/);
      if (bookingMatch && method === "PATCH") {
        const id = Number(bookingMatch[1]);
        const existing = db
          .prepare("SELECT * FROM bookings WHERE id = ?")
          .get(id);
        if (!existing) {
          return sendJson(res, 404, { error: "Booking not found" });
        }

        const body = await readJsonBody(req);
        const allowedStatuses = new Set([
          "pending",
          "confirmed",
          "cancelled",
          "completed",
        ]);
        const nextStatus =
          body.status !== undefined ? String(body.status) : existing.status;
        if (!allowedStatuses.has(nextStatus)) {
          return sendJson(res, 400, { error: "Invalid status" });
        }
        const nextNotes =
          body.notes !== undefined
            ? String(body.notes).slice(0, 1500)
            : existing.notes;

        db.prepare("UPDATE bookings SET status = ?, notes = ? WHERE id = ?").run(
          nextStatus,
          nextNotes,
          id
        );
        const updated = db
          .prepare("SELECT * FROM bookings WHERE id = ?")
          .get(id);
        return sendJson(res, 200, { ok: true, booking: updated });
      }

      // DELETE /api/admin/bookings/:id
      if (bookingMatch && method === "DELETE") {
        const id = Number(bookingMatch[1]);
        const info = db.prepare("DELETE FROM bookings WHERE id = ?").run(id);
        if (info.changes === 0) {
          return sendJson(res, 404, { error: "Booking not found" });
        }
        return sendJson(res, 200, { ok: true });
      }

      // GET /api/admin/messages
      if (method === "GET" && pathname === "/api/admin/messages") {
        const messages = db
          .prepare("SELECT * FROM contact_messages ORDER BY id DESC")
          .all();
        return sendJson(res, 200, { messages });
      }

      // DELETE /api/admin/messages/:id
      const messageMatch = pathname.match(/^\/api\/admin\/messages\/(\d+)$/);
      if (messageMatch && method === "DELETE") {
        const info = db
          .prepare("DELETE FROM contact_messages WHERE id = ?")
          .run(Number(messageMatch[1]));
        if (info.changes === 0) {
          return sendJson(res, 404, { error: "Message not found" });
        }
        return sendJson(res, 200, { ok: true });
      }

      // GET /api/admin/calls
      if (method === "GET" && pathname === "/api/admin/calls") {
        if (!didwwConfigured()) {
          return sendJson(res, 503, { error: "Call log is not set up on the server." });
        }
        try {
          return sendJson(res, 200, await getCalls());
        } catch (err) {
          console.error("[didww] Failed to load calls:", err.message);
          return sendJson(res, 502, { error: "Could not load calls from DIDWW. Try again in a minute." });
        }
      }

      // GET /api/admin/availability
      if (method === "GET" && pathname === "/api/admin/availability") {
        const rules = db
          .prepare("SELECT * FROM availability_rules ORDER BY day_of_week ASC")
          .all();
        const blockedDates = db
          .prepare("SELECT * FROM blocked_dates ORDER BY date ASC")
          .all();
        return sendJson(res, 200, { rules, blockedDates, timezone: TIMEZONE });
      }

      // PUT /api/admin/availability
      if (method === "PUT" && pathname === "/api/admin/availability") {
        const body = await readJsonBody(req);
        if (Array.isArray(body.rules)) {
          const upsert = db.prepare(
            `INSERT INTO availability_rules (day_of_week, enabled, start_time, end_time, slot_minutes)
             VALUES (?, ?, ?, ?, ?)
             ON CONFLICT(day_of_week) DO UPDATE SET
               enabled = excluded.enabled,
               start_time = excluded.start_time,
               end_time = excluded.end_time,
               slot_minutes = excluded.slot_minutes`
          );
          for (const r of body.rules) {
            const dow = Number(r.day_of_week);
            if (!Number.isInteger(dow) || dow < 0 || dow > 6) continue;
            const enabled = r.enabled ? 1 : 0;
            const start = isValidTimeStr(r.start_time) ? r.start_time : "09:00";
            const end = isValidTimeStr(r.end_time) ? r.end_time : "17:00";
            const mins = Math.max(15, Math.min(240, Number(r.slot_minutes) || 60));
            upsert.run(dow, enabled, start, end, mins);
          }
        }
        if (Array.isArray(body.blockedDates)) {
          db.prepare("DELETE FROM blocked_dates").run();
          const ins = db.prepare(
            "INSERT OR REPLACE INTO blocked_dates (date, reason) VALUES (?, ?)"
          );
          for (const b of body.blockedDates) {
            if (!isValidDateStr(b.date)) continue;
            ins.run(b.date, String(b.reason || "").trim().slice(0, 200));
          }
        }
        const rules = db
          .prepare("SELECT * FROM availability_rules ORDER BY day_of_week ASC")
          .all();
        const blockedDates = db
          .prepare("SELECT * FROM blocked_dates ORDER BY date ASC")
          .all();
        return sendJson(res, 200, { ok: true, rules, blockedDates });
      }
    }

    return sendJson(res, 404, { error: "Not found" });
  } catch (err) {
    if (err && err.message === "BODY_TOO_LARGE") {
      return sendJson(res, 413, { error: "Request body too large" });
    }
    if (err && err.message === "INVALID_JSON") {
      return sendJson(res, 400, { error: "Invalid JSON payload" });
    }
    console.error("API error:", err);
    return sendJson(res, 500, { error: "Internal server error" });
  }
});

server.listen(PORT, HOST, () => {
  console.log(`AccounTrust booking API listening on http://${HOST}:${PORT}`);
});
