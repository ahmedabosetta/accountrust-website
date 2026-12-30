"use client";

import { useEffect, useRef, useState } from "react";
import { useLocale, useTranslations } from "next-intl";
import { pushDataLayer } from "@/lib/gtm";

const TURNSTILE_SITE_KEY = process.env.NEXT_PUBLIC_TURNSTILE_SITE_KEY || "";

declare global {
  interface Window {
    turnstile?: {
      render: (
        el: HTMLElement,
        opts: {
          sitekey: string;
          theme?: "light" | "dark" | "auto";
          callback?: (token: string) => void;
          "expired-callback"?: () => void;
          "error-callback"?: () => void;
        }
      ) => string;
      reset: (widgetId?: string) => void;
      remove: (widgetId?: string) => void;
    };
  }
}

type Status = "idle" | "missing" | "submitting" | "sent" | "error";

export function ContactForm() {
  const t = useTranslations("contact");
  const locale = useLocale() === "fr" ? "fr" : "en";
  const [status, setStatus] = useState<Status>("idle");
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [turnstileToken, setTurnstileToken] = useState<string>("");
  const startedAt = useRef(Date.now());
  const turnstileRef = useRef<HTMLDivElement | null>(null);
  const widgetIdRef = useRef<string | null>(null);

  useEffect(() => {
    if (!TURNSTILE_SITE_KEY) return;
    let cancelled = false;

    const mount = () => {
      if (cancelled || !turnstileRef.current || !window.turnstile || widgetIdRef.current) return;
      widgetIdRef.current = window.turnstile.render(turnstileRef.current, {
        sitekey: TURNSTILE_SITE_KEY,
        theme: "light",
        callback: (token) => setTurnstileToken(token),
        "expired-callback": () => setTurnstileToken(""),
        "error-callback": () => setTurnstileToken(""),
      });
    };

    if (window.turnstile) {
      mount();
    } else {
      let s = document.querySelector<HTMLScriptElement>(
        'script[src*="challenges.cloudflare.com/turnstile"]'
      );
      if (!s) {
        s = document.createElement("script");
        s.src = "https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit";
        s.async = true;
        s.defer = true;
        document.head.appendChild(s);
      }
      s.addEventListener("load", mount);
    }

    return () => {
      cancelled = true;
      if (widgetIdRef.current && window.turnstile) {
        try {
          window.turnstile.remove(widgetIdRef.current);
        } catch {
          // ignore
        }
        widgetIdRef.current = null;
      }
    };
  }, []);

  // A token works once, so every attempt that reached the server needs a new one.
  function resetTurnstile() {
    setTurnstileToken("");
    if (widgetIdRef.current && window.turnstile) {
      window.turnstile.reset(widgetIdRef.current);
    }
  }

  async function onSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const data = new FormData(form);
    const name = String(data.get("name") ?? "").trim();
    const email = String(data.get("email") ?? "").trim();
    const phone = String(data.get("phone") ?? "").trim();
    const topic = String(data.get("topic") ?? "").trim();
    const message = String(data.get("message") ?? "").trim();

    if (!name || !email || !message) {
      setStatus("missing");
      setErrorMsg(null);
      return;
    }

    const token = turnstileToken || String(data.get("cf-turnstile-response") ?? "");
    if (TURNSTILE_SITE_KEY && !token) {
      setStatus("error");
      setErrorMsg(t("formVerify"));
      return;
    }

    setStatus("submitting");
    setErrorMsg(null);

    try {
      const res = await fetch("/api/contact", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name,
          email,
          phone,
          topic,
          message,
          locale,
          website: String(data.get("website") ?? ""),
          elapsedMs: Date.now() - startedAt.current,
          turnstileToken: token,
        }),
      });
      const json = await res.json().catch(() => ({}));
      if (!res.ok || !json.ok) {
        setStatus("error");
        setErrorMsg(json.code === "turnstile" ? t("formVerify") : json.error || t("formError"));
        resetTurnstile();
        return;
      }
      pushDataLayer({ event: "contact_form_submit", form: "contact" });
      setStatus("sent");
      form.reset();
      resetTurnstile();
    } catch {
      setStatus("error");
      setErrorMsg(t("formError"));
      resetTurnstile();
    }
  }

  return (
    <form onSubmit={onSubmit} noValidate className="rounded-xl bg-white p-8 shadow-sm">
      <h2 className="text-3xl font-bold text-slate md:text-4xl">{t("formTitle")}</h2>
      <p className="mt-4 text-lg text-neutral-700">{t("formIntro")}</p>

      <div className="mt-8 grid gap-5 md:grid-cols-2">
        <label className="block text-sm font-bold text-slate">
          {t("formName")}
          <input
            name="name"
            type="text"
            required
            autoComplete="name"
            className="mt-2 w-full rounded-md border border-slate/25 px-3 py-3 font-normal text-ink"
          />
        </label>
        <label className="block text-sm font-bold text-slate">
          {t("formEmail")}
          <input
            name="email"
            type="email"
            required
            autoComplete="email"
            className="mt-2 w-full rounded-md border border-slate/25 px-3 py-3 font-normal text-ink"
          />
        </label>
        <label className="block text-sm font-bold text-slate">
          {t("formPhone")}
          <input
            name="phone"
            type="tel"
            autoComplete="tel"
            className="mt-2 w-full rounded-md border border-slate/25 px-3 py-3 font-normal text-ink"
          />
        </label>
        <label className="block text-sm font-bold text-slate">
          {t("formTopic")}
          <select
            name="topic"
            className="mt-2 w-full rounded-md border border-slate/25 bg-white px-3 py-3 font-normal text-ink"
            defaultValue="accounting"
          >
            <option value="accounting">{t("formTopicAccounting")}</option>
            <option value="odoo">{t("formTopicOdoo")}</option>
            <option value="other">{t("formTopicOther")}</option>
          </select>
        </label>
        <label className="block text-sm font-bold text-slate md:col-span-2">
          {t("formMessage")}
          <textarea
            name="message"
            required
            rows={5}
            className="mt-2 w-full rounded-md border border-slate/25 px-3 py-3 font-normal text-ink"
          />
        </label>
      </div>

      {/* Honeypot: hidden from people, filled in by bots. */}
      <input
        name="website"
        type="text"
        tabIndex={-1}
        autoComplete="off"
        aria-hidden="true"
        className="absolute -left-[9999px] h-px w-px opacity-0"
      />

      {TURNSTILE_SITE_KEY ? <div ref={turnstileRef} className="mt-5" /> : null}

      <button
        type="submit"
        disabled={status === "submitting"}
        className="mt-6 inline-flex items-center justify-center rounded-md bg-slate px-5 py-3 text-sm font-bold text-white transition hover:bg-slate-dark disabled:cursor-not-allowed disabled:opacity-60"
      >
        {status === "submitting" ? t("formSending") : t("formSubmit")}
      </button>

      {status === "missing" && (
        <p role="status" className="mt-4 rounded-md bg-amber-50 px-4 py-3 text-sm font-semibold text-amber-900">
          {t("formRequired")}
        </p>
      )}
      {status === "sent" && (
        <p role="status" className="mt-4 rounded-md border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm font-semibold text-emerald-900">
          {t("formSuccess")}
        </p>
      )}
      {status === "error" && (
        <p role="alert" className="mt-4 rounded-md border border-red-200 bg-red-50 px-4 py-3 text-sm font-semibold text-red-800">
          {errorMsg || t("formError")}
        </p>
      )}
    </form>
  );
}
