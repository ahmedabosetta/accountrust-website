"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { useLocale, useTranslations } from "next-intl";
import { Calendar, CheckCircle2, Clock, Loader2 } from "lucide-react";
import { bookingServices } from "@/content/booking";
import type { Locale } from "@/content/types";
import { pushDataLayer } from "@/lib/gtm";

/** Parse a numeric CAD value from display prices like "$175" or "$49.99"; skip "/hr" / non-numeric. */
function priceToValue(price: string): number | undefined {
  if (!price.includes("$") || price.includes("/")) return undefined;
  const n = Number(price.replace(/[^0-9.]/g, ""));
  return Number.isFinite(n) && n > 0 ? n : undefined;
}

function getNextWeekdayDateString(): string {
  const now = new Date();
  const d = new Date(now.getFullYear(), now.getMonth(), now.getDate());
  // If today is Saturday (6) or Sunday (0), advance to Monday
  while (d.getDay() === 0 || d.getDay() === 6) {
    d.setDate(d.getDate() + 1);
  }
  const y = d.getFullYear();
  const m = String(d.getMonth() + 1).padStart(2, "0");
  const day = String(d.getDate()).padStart(2, "0");
  return `${y}-${m}-${day}`;
}

function getTodayDateString(): string {
  const now = new Date();
  const y = now.getFullYear();
  const m = String(now.getMonth() + 1).padStart(2, "0");
  const day = String(now.getDate()).padStart(2, "0");
  return `${y}-${m}-${day}`;
}

function formatSlotLabel(slot: string, locale: Locale): string {
  const [hStr, mStr] = slot.split(":");
  const h = Number(hStr);
  const m = Number(mStr);
  if (locale === "fr") {
    return `${String(h).padStart(2, "0")} h ${String(m).padStart(2, "0")}`;
  }
  const suffix = h >= 12 ? "PM" : "AM";
  const h12 = h % 12 === 0 ? 12 : h % 12;
  return `${h12}:${String(m).padStart(2, "0")} ${suffix}`;
}

/** Record that a visitor picked a time: dataLayer event plus a line in the API log. */
function trackSlotPicked(serviceSlug: string) {
  pushDataLayer({ event: "booking_slot_selected", service: serviceSlug });
  fetch("/api/booking-events", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      serviceSlug,
      page: window.location.pathname,
      fromAd:
        /[?&](gclid|gbraid|wbraid)=/.test(window.location.search) ||
        document.cookie.includes("_gcl_aw="),
    }),
    keepalive: true,
  }).catch(() => {});
}

type BookingConfirmation = {
  refCode: string;
  serviceName: string;
  date: string;
  timeSlot: string;
  clientName: string;
  clientEmail: string;
};

export function BookingWidget({
  initialServiceSlug,
}: {
  initialServiceSlug?: string;
}) {
  const t = useTranslations("book");
  const locale = (useLocale() === "fr" ? "fr" : "en") as Locale;

  const [serviceSlug, setServiceSlug] = useState<string>(
    initialServiceSlug || bookingServices[0].slug
  );
  const [date, setDate] = useState<string>(() => getNextWeekdayDateString());
  const [slots, setSlots] = useState<string[]>([]);
  const [blocked, setBlocked] = useState(false);
  const [blockedReason, setBlockedReason] = useState("");
  const [loadingSlots, setLoadingSlots] = useState(false);
  const [selectedSlot, setSelectedSlot] = useState<string>("");

  const [clientName, setClientName] = useState("");
  const [clientEmail, setClientEmail] = useState("");
  const [clientPhone, setClientPhone] = useState("");
  const [notes, setNotes] = useState("");

  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [confirmation, setConfirmation] = useState<BookingConfirmation | null>(null);

  const slotTracked = useRef(false);

  const today = useMemo(() => getTodayDateString(), []);
  const selectedService = useMemo(
    () => bookingServices.find((s) => s.slug === serviceSlug) || bookingServices[0],
    [serviceSlug]
  );

  useEffect(() => {
    if (!date) return;
    let cancelled = false;
    setLoadingSlots(true);
    setSelectedSlot("");
    setError(null);

    fetch(
      `/api/availability?date=${encodeURIComponent(date)}&service=${encodeURIComponent(serviceSlug)}`
    )
      .then((res) => res.json())
      .then((data) => {
        if (cancelled) return;
        setBlocked(Boolean(data.blocked));
        setBlockedReason(data.reason || "");
        setSlots(Array.isArray(data.slots) ? data.slots : []);
      })
      .catch(() => {
        if (cancelled) return;
        setSlots([]);
        setError(t("errorGeneric"));
      })
      .finally(() => {
        if (!cancelled) setLoadingSlots(false);
      });

    return () => {
      cancelled = true;
    };
  }, [date, serviceSlug, t]);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!selectedSlot) {
      setError(t("selectSlotPrompt"));
      return;
    }
    setSubmitting(true);
    setError(null);

    try {
      const res = await fetch("/api/bookings", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          serviceSlug,
          date,
          timeSlot: selectedSlot,
          clientName,
          clientEmail,
          clientPhone,
          notes,
          locale,
        }),
      });
      const data = await res.json();
      if (!res.ok || !data.ok) {
        setError(data.error || t("errorGeneric"));
        return;
      }
      const value = priceToValue(selectedService.price);
      pushDataLayer({
        event: "appointment_booked",
        service: serviceSlug,
        ...(value !== undefined ? { value, currency: "CAD" } : {}),
      });
      setConfirmation({
        refCode: data.refCode,
        serviceName: selectedService.name[locale],
        date,
        timeSlot: selectedSlot,
        clientName,
        clientEmail,
      });
    } catch {
      setError(t("errorGeneric"));
    } finally {
      setSubmitting(false);
    }
  }

  function resetBooking() {
    setConfirmation(null);
    setSelectedSlot("");
    setNotes("");
    setError(null);
    // Refresh slots for current date
    const currentDate = date;
    setDate("");
    window.setTimeout(() => setDate(currentDate), 0);
  }

  if (confirmation) {
    return (
      <div className="rounded-2xl border border-emerald-200 bg-emerald-50/70 p-6 md:p-8 shadow-sm">
        <div className="flex items-start gap-3">
          <CheckCircle2 className="mt-0.5 h-7 w-7 shrink-0 text-emerald-700" />
          <div>
            <h2 className="text-2xl font-bold text-slate">{t("confirmedTitle")}</h2>
            <p className="mt-2 text-neutral-700">{t("confirmedText")}</p>
          </div>
        </div>

        <dl className="mt-6 grid gap-4 rounded-xl border border-slate/15 bg-white p-5 sm:grid-cols-2">
          <div>
            <dt className="text-xs font-bold uppercase tracking-wider text-neutral-500">
              {t("refCodeLabel")}
            </dt>
            <dd className="mt-1 font-mono text-xl font-bold text-slate">
              {confirmation.refCode}
            </dd>
          </div>
          <div>
            <dt className="text-xs font-bold uppercase tracking-wider text-neutral-500">
              {t("serviceLabel")}
            </dt>
            <dd className="mt-1 font-semibold text-ink">{confirmation.serviceName}</dd>
          </div>
          <div>
            <dt className="text-xs font-bold uppercase tracking-wider text-neutral-500">
              {t("dateLabel")}
            </dt>
            <dd className="mt-1 font-semibold text-ink">{confirmation.date}</dd>
          </div>
          <div>
            <dt className="text-xs font-bold uppercase tracking-wider text-neutral-500">
              {t("timeLabel")}
            </dt>
            <dd className="mt-1 font-semibold text-ink">
              {formatSlotLabel(confirmation.timeSlot, locale)} (America/Edmonton)
            </dd>
          </div>
        </dl>

        <div className="mt-6">
          <button
            type="button"
            onClick={resetBooking}
            className="inline-flex min-h-12 items-center justify-center rounded-md bg-slate px-5 py-3 text-sm font-bold text-white hover:bg-slate-dark"
          >
            {t("bookAnother")}
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="rounded-2xl border border-slate/15 bg-white p-6 md:p-8 shadow-sm">
      <div className="border-b border-slate/10 pb-5">
        <h2 className="text-2xl font-bold text-slate">{t("widgetTitle")}</h2>
        <p className="mt-1 text-sm text-neutral-600">{t("widgetSubtitle")}</p>
      </div>

      <form onSubmit={handleSubmit} className="mt-6 grid gap-8">
        {/* Step 1: Service */}
        <div>
          <label
            htmlFor="booking-service"
            className="block text-sm font-bold text-slate"
          >
            {t("stepService")}
          </label>
          <select
            id="booking-service"
            value={serviceSlug}
            onChange={(e) => setServiceSlug(e.target.value)}
            className="mt-2 min-h-12 w-full rounded-md border border-slate/25 bg-white px-3 text-ink focus:border-slate"
          >
            {bookingServices.map((s) => (
              <option key={s.slug} value={s.slug}>
                {s.name[locale]} — {t("durationMin", { min: s.durationMin })}
                {s.free ? ` · ${t("free")}` : ""}
              </option>
            ))}
          </select>
        </div>

        {/* Step 2: Date */}
        <div>
          <label
            htmlFor="booking-date"
            className="flex items-center gap-2 text-sm font-bold text-slate"
          >
            <Calendar className="h-4 w-4" />
            {t("stepDate")}
          </label>
          <input
            id="booking-date"
            type="date"
            min={today}
            required
            value={date}
            onChange={(e) => setDate(e.target.value)}
            className="mt-2 min-h-12 w-full max-w-xs rounded-md border border-slate/25 bg-white px-3 text-ink focus:border-slate"
          />
        </div>

        {/* Step 3: Time slots */}
        <div>
          <p className="flex items-center gap-2 text-sm font-bold text-slate">
            <Clock className="h-4 w-4" />
            {t("stepTime")}
          </p>

          {loadingSlots ? (
            <div className="mt-3 flex items-center gap-2 text-sm text-neutral-600">
              <Loader2 className="h-4 w-4 animate-spin" />
              {t("loadingSlots")}
            </div>
          ) : blocked ? (
            <p className="mt-3 rounded-md bg-amber-50 px-4 py-3 text-sm text-amber-900">
              {t("dateBlocked")}
              {blockedReason ? ` (${blockedReason})` : ""}
            </p>
          ) : slots.length === 0 ? (
            <p className="mt-3 rounded-md bg-mist px-4 py-3 text-sm text-neutral-700">
              {t("noSlots")}
            </p>
          ) : (
            <div className="mt-3 grid grid-cols-2 gap-2.5 sm:grid-cols-4">
              {slots.map((slot) => {
                const active = selectedSlot === slot;
                return (
                  <button
                    key={slot}
                    type="button"
                    onClick={() => {
                      setSelectedSlot(slot);
                      setError(null);
                      if (!slotTracked.current) {
                        slotTracked.current = true;
                        trackSlotPicked(serviceSlug);
                      }
                    }}
                    className={`min-h-11 rounded-md border px-3 py-2 text-sm font-bold transition ${
                      active
                        ? "border-slate bg-slate text-white shadow-sm"
                        : "border-slate/25 bg-white text-slate hover:border-slate hover:bg-mist"
                    }`}
                  >
                    {formatSlotLabel(slot, locale)}
                  </button>
                );
              })}
            </div>
          )}
        </div>

        {/* Step 4: Details */}
        <div className="grid gap-4 border-t border-slate/10 pt-6">
          <p className="text-sm font-bold text-slate">{t("stepDetails")}</p>
          <div className="grid gap-4 sm:grid-cols-2">
            <label className="grid gap-1 text-sm">
              <span className="font-semibold text-ink">{t("name")} *</span>
              <input
                required
                type="text"
                value={clientName}
                onChange={(e) => setClientName(e.target.value)}
                className="min-h-12 rounded-md border border-slate/25 px-3"
              />
            </label>
            <label className="grid gap-1 text-sm">
              <span className="font-semibold text-ink">{t("email")} *</span>
              <input
                required
                type="email"
                value={clientEmail}
                onChange={(e) => setClientEmail(e.target.value)}
                className="min-h-12 rounded-md border border-slate/25 px-3"
              />
            </label>
          </div>
          <label className="grid gap-1 text-sm">
            <span className="font-semibold text-ink">{t("phone")}</span>
            <input
              type="tel"
              value={clientPhone}
              onChange={(e) => setClientPhone(e.target.value)}
              className="min-h-12 rounded-md border border-slate/25 px-3"
            />
          </label>
          <label className="grid gap-1 text-sm">
            <span className="font-semibold text-ink">{t("notes")}</span>
            <textarea
              rows={3}
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              placeholder={t("notesPlaceholder")}
              className="rounded-md border border-slate/25 px-3 py-2"
            />
          </label>
        </div>

        {error ? (
          <p className="rounded-md border border-red-200 bg-red-50 px-4 py-3 text-sm font-medium text-red-800">
            {error}
          </p>
        ) : null}

        <div>
          <button
            type="submit"
            disabled={submitting || !selectedSlot}
            className="inline-flex min-h-12 items-center justify-center rounded-md bg-slate px-6 py-3 text-sm font-bold text-white hover:bg-slate-dark disabled:cursor-not-allowed disabled:opacity-50"
          >
            {submitting ? t("submitting") : t("submitBooking")}
          </button>
        </div>
      </form>
    </div>
  );
}
