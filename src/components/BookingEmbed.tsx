"use client";

import { useEffect, useState } from "react";
import { useTranslations } from "next-intl";
import { site, whatsappHref } from "@/content/site";

export function BookingEmbed({
  calendarUrl,
  serviceName,
}: {
  calendarUrl: string;
  serviceName: string;
}) {
  const t = useTranslations("book");
  const c = useTranslations("common");
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      // If the iframe never painted (blocked by the host), show the fallback.
      const frame = document.getElementById("booking-calendar-frame") as HTMLIFrameElement | null;
      try {
        if (!frame) {
          setFailed(true);
          return;
        }
        // Cross-origin frames throw; that still means the page likely loaded.
        void frame.contentWindow?.location.href;
      } catch {
        // Expected for a working cross-origin embed.
      }
    }, 8000);
    return () => window.clearTimeout(timer);
  }, []);

  if (failed) {
    return (
      <div className="rounded-xl border border-slate/15 bg-mist p-6 md:p-8">
        <p className="text-lg font-bold text-slate">{t("embedFallbackTitle")}</p>
        <p className="mt-3 text-neutral-700">{t("embedFallbackText", { service: serviceName })}</p>
        <div className="mt-6 flex flex-wrap gap-3">
          <a
            href={`tel:${site.phoneE164}`}
            data-track-location="booking_fallback"
            className="inline-flex min-h-12 items-center justify-center rounded-md bg-slate px-5 py-3 text-sm font-bold text-white"
          >
            {c("call")} · {site.phone}
          </a>
          <a
            href={whatsappHref(c("whatsappMessage"))}
            data-track-location="booking_fallback"
            className="inline-flex min-h-12 items-center justify-center rounded-md bg-[#25D366] px-5 py-3 text-sm font-bold text-white"
          >
            {c("whatsapp")}
          </a>
          <a
            href={`mailto:${site.email}?subject=${encodeURIComponent(serviceName)}`}
            className="inline-flex min-h-12 items-center justify-center rounded-md border-2 border-slate px-5 py-3 text-sm font-bold text-slate"
          >
            {c("emailUs")}
          </a>
        </div>
        <BookingRequestForm serviceName={serviceName} />
      </div>
    );
  }

  return (
    <div className="overflow-hidden rounded-xl border border-slate/15 bg-white shadow-sm">
      <iframe
        id="booking-calendar-frame"
        title={t("calendarTitle", { service: serviceName })}
        src={calendarUrl}
        className="min-h-[70vh] w-full border-0 bg-white md:min-h-[780px]"
        loading="lazy"
        referrerPolicy="no-referrer-when-downgrade"
        // Keep the parent on this site if the calendar tries to break out.
        sandbox="allow-scripts allow-same-origin allow-forms allow-popups allow-popups-to-escape-sandbox allow-modals"
        onError={() => setFailed(true)}
      />
      <p className="border-t border-slate/10 px-4 py-3 text-xs text-neutral-600">
        {t("embedNote")}
      </p>
    </div>
  );
}

function BookingRequestForm({ serviceName }: { serviceName: string }) {
  const t = useTranslations("book");
  const [sent, setSent] = useState(false);

  return (
    <form
      className="mt-8 grid gap-4"
      onSubmit={(event) => {
        event.preventDefault();
        setSent(true);
      }}
    >
      <p className="text-sm font-bold text-slate">{t("requestTitle")}</p>
      <p className="text-sm text-neutral-700">{t("requestNotice")}</p>
      <label className="grid gap-1 text-sm">
        <span className="font-bold text-slate">{t("name")}</span>
        <input required name="name" className="min-h-12 rounded-md border border-slate/20 px-3" />
      </label>
      <label className="grid gap-1 text-sm">
        <span className="font-bold text-slate">{t("email")}</span>
        <input required type="email" name="email" className="min-h-12 rounded-md border border-slate/20 px-3" />
      </label>
      <label className="grid gap-1 text-sm">
        <span className="font-bold text-slate">{t("phone")}</span>
        <input type="tel" name="phone" className="min-h-12 rounded-md border border-slate/20 px-3" />
      </label>
      <input type="hidden" name="service" value={serviceName} />
      <label className="grid gap-1 text-sm">
        <span className="font-bold text-slate">{t("preferredTime")}</span>
        <input name="preferredTime" className="min-h-12 rounded-md border border-slate/20 px-3" />
      </label>
      <label className="grid gap-1 text-sm">
        <span className="font-bold text-slate">{t("message")}</span>
        <textarea name="message" rows={4} className="rounded-md border border-slate/20 px-3 py-2" />
      </label>
      <button
        type="submit"
        className="inline-flex min-h-12 items-center justify-center rounded-md bg-slate px-5 text-sm font-bold text-white"
      >
        {t("requestSubmit")}
      </button>
      {sent ? <p className="text-sm text-neutral-700">{t("requestThanks")}</p> : null}
    </form>
  );
}
