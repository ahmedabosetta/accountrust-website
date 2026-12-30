"use client";

import { useCallback, useEffect, useState } from "react";
import {
  Calendar,
  Clock,
  LogOut,
  Mail,
  Phone,
  PhoneIncoming,
  PhoneOutgoing,
  Trash2,
  Plus,
  Save,
  RefreshCw,
} from "lucide-react";

type Booking = {
  id: number;
  ref_code: string;
  service_slug: string;
  service_name: string;
  date: string;
  time_slot: string;
  duration_min: number;
  client_name: string;
  client_email: string;
  client_phone: string;
  notes: string;
  status: "pending" | "confirmed" | "cancelled" | "completed";
  locale: string;
  created_at: string;
};

type ContactMessage = {
  id: number;
  name: string;
  email: string;
  phone: string;
  topic: string;
  message: string;
  locale: string;
  created_at: string;
};

type PhoneCall = {
  id: string;
  direction: "incoming" | "outgoing";
  start: string;
  startLocal: string;
  number: string;
  country: string;
  result: "answered" | "missed" | "fault" | "no_answer";
  seconds: number;
};

const CALL_PERIODS = [
  { days: 7, label: "7 days" },
  { days: 30, label: "30 days" },
  { days: 0, label: "All" },
];

const CALL_DIRECTIONS = [
  { value: "all", label: "All calls" },
  { value: "incoming", label: "Incoming" },
  { value: "outgoing", label: "Outgoing" },
] as const;

type CallDirection = (typeof CALL_DIRECTIONS)[number]["value"];

const CALL_RESULTS = {
  answered: { label: "Answered", className: "bg-emerald-100 text-emerald-900" },
  missed: { label: "Missed", className: "bg-amber-100 text-amber-900" },
  fault: { label: "Line fault", className: "bg-red-100 text-red-800" },
  no_answer: { label: "No answer", className: "bg-neutral-200 text-neutral-800" },
};

function callDetail(call: PhoneCall): string {
  const who = call.direction === "incoming" ? "They called you" : "You called them";
  if (call.result === "answered") return `${who}, talked for ${call.seconds} seconds`;
  if (call.result === "missed") return `${who}, hung up after ${call.seconds} seconds`;
  if (call.result === "no_answer") return `${who}, not answered after ${call.seconds} seconds`;
  return `${who}, but the phone system rejected the call`;
}

type AvailabilityRule = {
  day_of_week: number;
  enabled: number;
  start_time: string;
  end_time: string;
  slot_minutes: number;
};

type BlockedDate = {
  date: string;
  reason: string;
};

const DAY_NAMES = [
  "Sunday",
  "Monday",
  "Tuesday",
  "Wednesday",
  "Thursday",
  "Friday",
  "Saturday",
];

const STATUS_BADGE: Record<Booking["status"], string> = {
  pending: "bg-amber-100 text-amber-900",
  confirmed: "bg-emerald-100 text-emerald-900",
  completed: "bg-slate/15 text-slate",
  cancelled: "bg-red-100 text-red-900",
};

function CallsPanel({
  calls,
  fetchedAt,
  error,
  loading,
  days,
  onDaysChange,
  onRefresh,
}: {
  calls: PhoneCall[] | null;
  fetchedAt: string;
  error: string | null;
  loading: boolean;
  days: number;
  onDaysChange: (days: number) => void;
  onRefresh: () => void;
}) {
  const [direction, setDirection] = useState<CallDirection>("all");
  const since = days && fetchedAt ? Date.parse(fetchedAt) - days * 24 * 60 * 60 * 1000 : 0;
  const inPeriod = (calls || []).filter((c) => Date.parse(c.start) >= since);
  const shown = inPeriod.filter((c) => direction === "all" || c.direction === direction);
  const count = (dir: PhoneCall["direction"], result: PhoneCall["result"]) =>
    inPeriod.filter((c) => c.direction === dir && c.result === result).length;

  return (
    <section className="mt-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2">
          {CALL_DIRECTIONS.map((d) => (
            <button
              key={d.value}
              type="button"
              onClick={() => setDirection(d.value)}
              className={`rounded-md px-3 py-1.5 text-xs font-bold ${
                direction === d.value ? "bg-slate text-white" : "bg-white text-slate border border-slate/15"
              }`}
            >
              {d.label}
            </button>
          ))}
          <span aria-hidden className="mx-1 h-5 w-px bg-slate/20" />
          {CALL_PERIODS.map((p) => (
            <button
              key={p.days}
              type="button"
              onClick={() => onDaysChange(p.days)}
              className={`rounded-md px-3 py-1.5 text-xs font-bold ${
                days === p.days ? "bg-slate text-white" : "bg-white text-slate border border-slate/15"
              }`}
            >
              {p.label}
            </button>
          ))}
        </div>
        <button
          type="button"
          onClick={onRefresh}
          disabled={loading}
          className="inline-flex items-center gap-1.5 rounded-md border border-slate/20 bg-white px-3 py-1.5 text-xs font-bold text-slate hover:bg-mist disabled:opacity-60"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
          Refresh
        </button>
      </div>

      <p className="mt-3 text-xs text-neutral-600">
        Calls to and from 780-652-6097, from DIDWW, newest first, in Edmonton time. DIDWW keeps about three
        months and does not say whether a caller came from an ad.
      </p>

      {error ? (
        <p role="alert" className="mt-4 rounded-md border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800">
          {error}
        </p>
      ) : null}

      {calls ? (
        <>
          <div className="mt-4 grid gap-3 sm:grid-cols-2">
            <div className="rounded-xl border border-sky-200 bg-sky-50 px-5 py-4">
              <p className="flex items-center gap-2 text-sm font-bold text-sky-900">
                <PhoneIncoming className="h-4 w-4" aria-hidden />
                Incoming: people calling you
              </p>
              <p className="mt-1 text-sm text-ink">
                {count("incoming", "answered")} answered · {count("incoming", "missed")} missed ·{" "}
                {count("incoming", "fault")} line faults
              </p>
            </div>
            <div className="rounded-xl border border-violet-200 bg-violet-50 px-5 py-4">
              <p className="flex items-center gap-2 text-sm font-bold text-violet-900">
                <PhoneOutgoing className="h-4 w-4" aria-hidden />
                Outgoing: you calling people
              </p>
              <p className="mt-1 text-sm text-ink">
                {count("outgoing", "answered")} answered · {count("outgoing", "no_answer")} not answered
              </p>
            </div>
          </div>
          <div className="mt-3 grid gap-3">
            {shown.length === 0 ? (
              <p className="rounded-xl border border-slate/15 bg-white p-8 text-center text-sm text-neutral-600">
                No calls in this period.
              </p>
            ) : (
              shown.map((c) => (
                <article
                  key={c.id}
                  className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate/15 bg-white p-5 shadow-sm"
                >
                  <div>
                    <div className="flex flex-wrap items-center gap-2 font-semibold text-ink">
                      <span
                        className={`inline-flex items-center gap-1 rounded-md px-2 py-0.5 text-xs font-bold ${
                          c.direction === "incoming"
                            ? "bg-sky-100 text-sky-900"
                            : "bg-violet-100 text-violet-900"
                        }`}
                      >
                        {c.direction === "incoming" ? (
                          <PhoneIncoming className="h-3.5 w-3.5" aria-hidden />
                        ) : (
                          <PhoneOutgoing className="h-3.5 w-3.5" aria-hidden />
                        )}
                        {c.direction === "incoming" ? "Incoming" : "Outgoing"}
                      </span>
                      {c.number.startsWith("+") ? (
                        <a href={`tel:${c.number}`} className="hover:underline">
                          {c.number}
                        </a>
                      ) : (
                        c.number
                      )}
                    </div>
                    <div className="mt-1 text-xs text-neutral-600">
                      {c.country ? `${c.country} · ` : ""}
                      {callDetail(c)}
                    </div>
                  </div>
                  <div className="flex items-center gap-3">
                    <span className="text-xs text-neutral-500">{c.startLocal}</span>
                    <span
                      className={`rounded-full px-2.5 py-1 text-xs font-bold ${CALL_RESULTS[c.result].className}`}
                    >
                      {CALL_RESULTS[c.result].label}
                    </span>
                  </div>
                </article>
              ))
            )}
          </div>
        </>
      ) : loading ? (
        <p className="mt-4 rounded-xl border border-slate/15 bg-white p-8 text-center text-sm text-neutral-600">
          Loading calls from DIDWW. This takes a few seconds.
        </p>
      ) : null}
    </section>
  );
}

export default function AdminPage() {
  const [checkingAuth, setCheckingAuth] = useState(true);
  const [username, setUsername] = useState<string | null>(null);

  // Login form state
  const [loginUser, setLoginUser] = useState("admin");
  const [loginPass, setLoginPass] = useState("");
  const [loginError, setLoginError] = useState<string | null>(null);
  const [loggingIn, setLoggingIn] = useState(false);

  // Dashboard state
  const [tab, setTab] = useState<"bookings" | "messages" | "calls" | "availability">("bookings");
  const [bookings, setBookings] = useState<Booking[]>([]);
  const [messages, setMessages] = useState<ContactMessage[]>([]);
  const [loadingMessages, setLoadingMessages] = useState(false);
  const [calls, setCalls] = useState<PhoneCall[] | null>(null);
  const [callsFetchedAt, setCallsFetchedAt] = useState("");
  const [callsError, setCallsError] = useState<string | null>(null);
  const [loadingCalls, setLoadingCalls] = useState(false);
  const [callDays, setCallDays] = useState(30);
  const [statusFilter, setStatusFilter] = useState<string>("all");
  const [loadingBookings, setLoadingBookings] = useState(false);

  // Availability state
  const [rules, setRules] = useState<AvailabilityRule[]>([]);
  const [blockedDates, setBlockedDates] = useState<BlockedDate[]>([]);
  const [newBlockedDate, setNewBlockedDate] = useState("");
  const [newBlockedReason, setNewBlockedReason] = useState("");
  const [savingAvail, setSavingAvail] = useState(false);
  const [availMsg, setAvailMsg] = useState<string | null>(null);

  const loadBookings = useCallback(async () => {
    setLoadingBookings(true);
    try {
      const res = await fetch("/api/admin/bookings");
      if (res.ok) {
        const data = await res.json();
        setBookings(data.bookings || []);
      }
    } finally {
      setLoadingBookings(false);
    }
  }, []);

  const loadMessages = useCallback(async () => {
    setLoadingMessages(true);
    try {
      const res = await fetch("/api/admin/messages");
      if (res.ok) {
        const data = await res.json();
        setMessages(data.messages || []);
      }
    } finally {
      setLoadingMessages(false);
    }
  }, []);

  // Loaded when the tab is opened, because DIDWW needs a few seconds to prepare the log.
  const loadCalls = useCallback(async () => {
    setLoadingCalls(true);
    setCallsError(null);
    try {
      const res = await fetch("/api/admin/calls");
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        setCallsError(data.error || "Could not load calls.");
        return;
      }
      setCalls(data.calls || []);
      setCallsFetchedAt(data.fetchedAt || "");
    } catch {
      setCallsError("Unable to reach server.");
    } finally {
      setLoadingCalls(false);
    }
  }, []);

  const loadAvailability = useCallback(async () => {
    const res = await fetch("/api/admin/availability");
    if (res.ok) {
      const data = await res.json();
      setRules(data.rules || []);
      setBlockedDates(data.blockedDates || []);
    }
  }, []);

  useEffect(() => {
    fetch("/api/admin/me")
      .then((res) => (res.ok ? res.json() : null))
      .then((data) => {
        if (data?.authenticated) {
          setUsername(data.username);
        }
      })
      .finally(() => setCheckingAuth(false));
  }, []);

  useEffect(() => {
    if (username) {
      loadBookings();
      loadMessages();
      loadAvailability();
    }
  }, [username, loadBookings, loadMessages, loadAvailability]);

  async function handleLogin(e: React.FormEvent) {
    e.preventDefault();
    setLoggingIn(true);
    setLoginError(null);
    try {
      const res = await fetch("/api/admin/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username: loginUser, password: loginPass }),
      });
      const data = await res.json();
      if (!res.ok || !data.ok) {
        setLoginError(data.error || "Login failed");
        return;
      }
      setUsername(data.username);
      setLoginPass("");
    } catch {
      setLoginError("Unable to reach server.");
    } finally {
      setLoggingIn(false);
    }
  }

  async function handleLogout() {
    await fetch("/api/admin/logout", { method: "POST" });
    setUsername(null);
    setBookings([]);
    setCalls(null);
  }

  async function handleStatusChange(id: number, status: Booking["status"]) {
    const res = await fetch(`/api/admin/bookings/${id}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ status }),
    });
    if (res.ok) {
      const data = await res.json();
      setBookings((prev) => prev.map((b) => (b.id === id ? data.booking : b)));
    }
  }

  async function handleDeleteBooking(id: number) {
    if (!window.confirm("Delete this booking permanently?")) return;
    const res = await fetch(`/api/admin/bookings/${id}`, { method: "DELETE" });
    if (res.ok) {
      setBookings((prev) => prev.filter((b) => b.id !== id));
    }
  }

  async function handleDeleteMessage(id: number) {
    if (!window.confirm("Delete this message permanently?")) return;
    const res = await fetch(`/api/admin/messages/${id}`, { method: "DELETE" });
    if (res.ok) {
      setMessages((prev) => prev.filter((m) => m.id !== id));
    }
  }

  function updateRule(dow: number, patch: Partial<AvailabilityRule>) {
    setRules((prev) =>
      prev.map((r) => (r.day_of_week === dow ? { ...r, ...patch } : r))
    );
  }

  function addBlockedDate() {
    if (!newBlockedDate) return;
    if (blockedDates.some((b) => b.date === newBlockedDate)) return;
    setBlockedDates((prev) =>
      [...prev, { date: newBlockedDate, reason: newBlockedReason.trim() }].sort(
        (a, b) => a.date.localeCompare(b.date)
      )
    );
    setNewBlockedDate("");
    setNewBlockedReason("");
  }

  function removeBlockedDate(date: string) {
    setBlockedDates((prev) => prev.filter((b) => b.date !== date));
  }

  async function saveAvailability() {
    setSavingAvail(true);
    setAvailMsg(null);
    try {
      const res = await fetch("/api/admin/availability", {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ rules, blockedDates }),
      });
      if (res.ok) {
        setAvailMsg("Availability saved.");
      } else {
        setAvailMsg("Failed to save availability.");
      }
    } finally {
      setSavingAvail(false);
    }
  }

  if (checkingAuth) {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <p className="text-sm font-semibold text-slate">Loading…</p>
      </div>
    );
  }

  if (!username) {
    return (
      <div className="flex min-h-screen items-center justify-center p-4">
        <form
          onSubmit={handleLogin}
          className="w-full max-w-sm rounded-2xl border border-slate/15 bg-white p-8 shadow-sm"
        >
          <h1 className="text-2xl font-bold text-slate">AccounTrust Admin</h1>
          <p className="mt-1 text-sm text-neutral-600">
            Sign in to manage appointments and availability.
          </p>

          <div className="mt-6 grid gap-4">
            <label className="grid gap-1 text-sm">
              <span className="font-semibold text-ink">Username</span>
              <input
                required
                type="text"
                autoComplete="username"
                value={loginUser}
                onChange={(e) => setLoginUser(e.target.value)}
                className="min-h-11 rounded-md border border-slate/25 px-3"
              />
            </label>
            <label className="grid gap-1 text-sm">
              <span className="font-semibold text-ink">Password</span>
              <input
                required
                type="password"
                autoComplete="current-password"
                value={loginPass}
                onChange={(e) => setLoginPass(e.target.value)}
                className="min-h-11 rounded-md border border-slate/25 px-3"
              />
            </label>
          </div>

          {loginError ? (
            <p className="mt-4 rounded-md bg-red-50 px-3 py-2 text-sm text-red-800">
              {loginError}
            </p>
          ) : null}

          <button
            type="submit"
            disabled={loggingIn}
            className="mt-6 inline-flex min-h-11 w-full items-center justify-center rounded-md bg-slate px-4 text-sm font-bold text-white hover:bg-slate-dark disabled:opacity-50"
          >
            {loggingIn ? "Signing in…" : "Sign in"}
          </button>
        </form>
      </div>
    );
  }

  const filteredBookings =
    statusFilter === "all"
      ? bookings
      : bookings.filter((b) => b.status === statusFilter);

  return (
    <div className="min-h-screen">
      <header className="border-b border-slate/15 bg-white">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-4 px-4 py-4">
          <div>
            <h1 className="text-xl font-bold text-slate">AccounTrust Booking Admin</h1>
            <p className="text-xs text-neutral-500">Signed in as {username}</p>
          </div>
          <div className="flex items-center gap-3">
            <a
              href="/en/book/"
              className="rounded-md border border-slate/25 px-3 py-2 text-xs font-bold text-slate hover:bg-mist"
            >
              View Booking Page
            </a>
            <button
              type="button"
              onClick={handleLogout}
              className="inline-flex items-center gap-1.5 rounded-md bg-slate px-3 py-2 text-xs font-bold text-white hover:bg-slate-dark"
            >
              <LogOut className="h-3.5 w-3.5" />
              Logout
            </button>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-6xl px-4 py-8">
        {/* Tabs */}
        <div className="flex flex-wrap gap-2 border-b border-slate/15 pb-4">
          <button
            type="button"
            onClick={() => setTab("bookings")}
            className={`inline-flex items-center gap-2 rounded-md px-4 py-2 text-sm font-bold ${
              tab === "bookings"
                ? "bg-slate text-white"
                : "bg-white text-slate hover:bg-white/80"
            }`}
          >
            <Calendar className="h-4 w-4" />
            Bookings ({bookings.length})
          </button>
          <button
            type="button"
            onClick={() => setTab("messages")}
            className={`inline-flex items-center gap-2 rounded-md px-4 py-2 text-sm font-bold ${
              tab === "messages"
                ? "bg-slate text-white"
                : "bg-white text-slate hover:bg-white/80"
            }`}
          >
            <Mail className="h-4 w-4" />
            Contact Messages ({messages.length})
          </button>
          <button
            type="button"
            onClick={() => {
              setTab("calls");
              if (!calls && !loadingCalls) loadCalls();
            }}
            className={`inline-flex items-center gap-2 rounded-md px-4 py-2 text-sm font-bold ${
              tab === "calls"
                ? "bg-slate text-white"
                : "bg-white text-slate hover:bg-white/80"
            }`}
          >
            <Phone className="h-4 w-4" />
            Calls
          </button>
          <button
            type="button"
            onClick={() => setTab("availability")}
            className={`inline-flex items-center gap-2 rounded-md px-4 py-2 text-sm font-bold ${
              tab === "availability"
                ? "bg-slate text-white"
                : "bg-white text-slate hover:bg-white/80"
            }`}
          >
            <Clock className="h-4 w-4" />
            Availability & Blocked Dates
          </button>
        </div>

        {tab === "bookings" ? (
          <section className="mt-6">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex flex-wrap gap-2">
                {["all", "pending", "confirmed", "completed", "cancelled"].map((st) => (
                  <button
                    key={st}
                    type="button"
                    onClick={() => setStatusFilter(st)}
                    className={`rounded-md px-3 py-1.5 text-xs font-bold capitalize ${
                      statusFilter === st
                        ? "bg-slate text-white"
                        : "bg-white text-slate border border-slate/15"
                    }`}
                  >
                    {st}
                  </button>
                ))}
              </div>
              <button
                type="button"
                onClick={loadBookings}
                className="inline-flex items-center gap-1.5 rounded-md border border-slate/20 bg-white px-3 py-1.5 text-xs font-bold text-slate hover:bg-mist"
              >
                <RefreshCw className={`h-3.5 w-3.5 ${loadingBookings ? "animate-spin" : ""}`} />
                Refresh
              </button>
            </div>

            <div className="mt-4 overflow-x-auto rounded-xl border border-slate/15 bg-white shadow-sm">
              {filteredBookings.length === 0 ? (
                <p className="p-8 text-center text-sm text-neutral-600">
                  No bookings found.
                </p>
              ) : (
                <table className="w-full text-left text-sm">
                  <thead className="border-b border-slate/10 bg-mist/60 text-xs uppercase text-neutral-600">
                    <tr>
                      <th className="px-4 py-3">Ref</th>
                      <th className="px-4 py-3">Date & Time</th>
                      <th className="px-4 py-3">Service</th>
                      <th className="px-4 py-3">Client</th>
                      <th className="px-4 py-3">Status</th>
                      <th className="px-4 py-3 text-right">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate/10">
                    {filteredBookings.map((b) => (
                      <tr key={b.id} className="align-top">
                        <td className="px-4 py-3 font-mono text-xs font-bold text-slate">
                          {b.ref_code}
                        </td>
                        <td className="px-4 py-3 whitespace-nowrap">
                          <div className="font-semibold text-ink">{b.date}</div>
                          <div className="text-xs text-neutral-600">{b.time_slot}</div>
                        </td>
                        <td className="px-4 py-3">
                          <div className="font-semibold text-ink">{b.service_name}</div>
                          {b.notes ? (
                            <p className="mt-1 max-w-xs text-xs text-neutral-600">{b.notes}</p>
                          ) : null}
                        </td>
                        <td className="px-4 py-3">
                          <div className="font-semibold text-ink">{b.client_name}</div>
                          <div className="text-xs text-neutral-600">{b.client_email}</div>
                          {b.client_phone ? (
                            <div className="text-xs text-neutral-600">{b.client_phone}</div>
                          ) : null}
                        </td>
                        <td className="px-4 py-3">
                          <select
                            value={b.status}
                            onChange={(e) =>
                              handleStatusChange(b.id, e.target.value as Booking["status"])
                            }
                            className={`rounded-md px-2.5 py-1 text-xs font-bold ${STATUS_BADGE[b.status]}`}
                          >
                            <option value="pending">Pending</option>
                            <option value="confirmed">Confirmed</option>
                            <option value="completed">Completed</option>
                            <option value="cancelled">Cancelled</option>
                          </select>
                        </td>
                        <td className="px-4 py-3 text-right">
                          <button
                            type="button"
                            onClick={() => handleDeleteBooking(b.id)}
                            title="Delete booking"
                            className="inline-flex items-center gap-1 rounded-md px-2.5 py-1.5 text-xs font-bold text-red-700 hover:bg-red-50"
                          >
                            <Trash2 className="h-3.5 w-3.5" />
                            Delete
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </div>
          </section>
        ) : tab === "calls" ? (
          <CallsPanel
            calls={calls}
            fetchedAt={callsFetchedAt}
            error={callsError}
            loading={loadingCalls}
            days={callDays}
            onDaysChange={setCallDays}
            onRefresh={loadCalls}
          />
        ) : tab === "messages" ? (
          <section className="mt-6">
            <div className="flex items-center justify-between gap-3">
              <p className="text-xs text-neutral-600">
                Messages sent from the website contact form, newest first.
              </p>
              <button
                type="button"
                onClick={loadMessages}
                className="inline-flex items-center gap-1.5 rounded-md border border-slate/20 bg-white px-3 py-1.5 text-xs font-bold text-slate hover:bg-mist"
              >
                <RefreshCw className={`h-3.5 w-3.5 ${loadingMessages ? "animate-spin" : ""}`} />
                Refresh
              </button>
            </div>

            <div className="mt-4 grid gap-3">
              {messages.length === 0 ? (
                <p className="rounded-xl border border-slate/15 bg-white p-8 text-center text-sm text-neutral-600">
                  No messages yet.
                </p>
              ) : (
                messages.map((m) => (
                  <article
                    key={m.id}
                    className="rounded-xl border border-slate/15 bg-white p-5 shadow-sm"
                  >
                    <div className="flex flex-wrap items-start justify-between gap-3">
                      <div>
                        <div className="font-semibold text-ink">{m.name}</div>
                        <div className="text-xs text-neutral-600">
                          <a href={`mailto:${m.email}`} className="hover:underline">
                            {m.email}
                          </a>
                          {m.phone ? <> · {m.phone}</> : null}
                          {m.topic ? <> · {m.topic}</> : null}
                        </div>
                      </div>
                      <div className="flex items-center gap-3">
                        <span className="text-xs text-neutral-500">
                          {new Date(m.created_at).toLocaleString()}
                        </span>
                        <button
                          type="button"
                          onClick={() => handleDeleteMessage(m.id)}
                          title="Delete message"
                          className="inline-flex items-center gap-1 rounded-md px-2.5 py-1.5 text-xs font-bold text-red-700 hover:bg-red-50"
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                          Delete
                        </button>
                      </div>
                    </div>
                    <p className="mt-3 whitespace-pre-wrap text-sm text-neutral-800">
                      {m.message}
                    </p>
                  </article>
                ))
              )}
            </div>
          </section>
        ) : (
          <section className="mt-6 grid gap-6 lg:grid-cols-2">
            {/* Weekly Hours */}
            <div className="rounded-xl border border-slate/15 bg-white p-6 shadow-sm">
              <h2 className="text-lg font-bold text-slate">Weekly Working Hours</h2>
              <p className="mt-1 text-xs text-neutral-600">
                Timezone: America/Edmonton
              </p>

              <div className="mt-4 grid gap-3">
                {rules.map((r) => (
                  <div
                    key={r.day_of_week}
                    className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-slate/10 p-3"
                  >
                    <label className="flex items-center gap-2 text-sm font-semibold text-ink w-28">
                      <input
                        type="checkbox"
                        checked={Boolean(r.enabled)}
                        onChange={(e) =>
                          updateRule(r.day_of_week, { enabled: e.target.checked ? 1 : 0 })
                        }
                      />
                      {DAY_NAMES[r.day_of_week]}
                    </label>
                    <div className="flex items-center gap-2 text-xs">
                      <input
                        type="time"
                        disabled={!r.enabled}
                        value={r.start_time}
                        onChange={(e) =>
                          updateRule(r.day_of_week, { start_time: e.target.value })
                        }
                        className="rounded border border-slate/20 px-2 py-1 disabled:opacity-40"
                      />
                      <span>to</span>
                      <input
                        type="time"
                        disabled={!r.enabled}
                        value={r.end_time}
                        onChange={(e) =>
                          updateRule(r.day_of_week, { end_time: e.target.value })
                        }
                        className="rounded border border-slate/20 px-2 py-1 disabled:opacity-40"
                      />
                      <select
                        disabled={!r.enabled}
                        value={r.slot_minutes}
                        onChange={(e) =>
                          updateRule(r.day_of_week, { slot_minutes: Number(e.target.value) })
                        }
                        className="rounded border border-slate/20 px-2 py-1 disabled:opacity-40"
                      >
                        <option value={30}>30m</option>
                        <option value={45}>45m</option>
                        <option value={60}>60m</option>
                        <option value={90}>90m</option>
                      </select>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* Blocked Dates */}
            <div className="rounded-xl border border-slate/15 bg-white p-6 shadow-sm">
              <h2 className="text-lg font-bold text-slate">Blocked Dates</h2>
              <p className="mt-1 text-xs text-neutral-600">
                Holidays or days when the office is closed.
              </p>

              <div className="mt-4 flex flex-wrap gap-2">
                <input
                  type="date"
                  value={newBlockedDate}
                  onChange={(e) => setNewBlockedDate(e.target.value)}
                  className="rounded-md border border-slate/25 px-3 py-2 text-sm"
                />
                <input
                  type="text"
                  placeholder="Reason (optional)"
                  value={newBlockedReason}
                  onChange={(e) => setNewBlockedReason(e.target.value)}
                  className="flex-1 rounded-md border border-slate/25 px-3 py-2 text-sm"
                />
                <button
                  type="button"
                  onClick={addBlockedDate}
                  className="inline-flex items-center gap-1 rounded-md bg-slate px-3 py-2 text-xs font-bold text-white hover:bg-slate-dark"
                >
                  <Plus className="h-4 w-4" />
                  Add
                </button>
              </div>

              <ul className="mt-4 divide-y divide-slate/10">
                {blockedDates.length === 0 ? (
                  <li className="py-4 text-xs text-neutral-500">No blocked dates.</li>
                ) : (
                  blockedDates.map((b) => (
                    <li
                      key={b.date}
                      className="flex items-center justify-between py-2.5 text-sm"
                    >
                      <div>
                        <span className="font-semibold text-ink">{b.date}</span>
                        {b.reason ? (
                          <span className="ml-2 text-xs text-neutral-600">— {b.reason}</span>
                        ) : null}
                      </div>
                      <button
                        type="button"
                        onClick={() => removeBlockedDate(b.date)}
                        className="text-xs font-bold text-red-700 hover:underline"
                      >
                        Remove
                      </button>
                    </li>
                  ))
                )}
              </ul>
            </div>

            <div className="lg:col-span-2 flex items-center gap-4">
              <button
                type="button"
                disabled={savingAvail}
                onClick={saveAvailability}
                className="inline-flex items-center gap-2 rounded-md bg-slate px-5 py-2.5 text-sm font-bold text-white hover:bg-slate-dark disabled:opacity-50"
              >
                <Save className="h-4 w-4" />
                {savingAvail ? "Saving…" : "Save Availability"}
              </button>
              {availMsg ? (
                <span className="text-sm font-semibold text-emerald-700">{availMsg}</span>
              ) : null}
            </div>
          </section>
        )}
      </main>
    </div>
  );
}
