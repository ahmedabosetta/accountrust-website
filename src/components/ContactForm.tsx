"use client";

import { useState } from "react";
import { useLocale, useTranslations } from "next-intl";
import { pushDataLayer } from "@/lib/gtm";

type Status = "idle" | "missing" | "submitting" | "sent" | "error";

export function ContactForm() {
  const t = useTranslations("contact");
  const locale = useLocale() === "fr" ? "fr" : "en";
  const [status, setStatus] = useState<Status>("idle");
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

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

    setStatus("submitting");
    setErrorMsg(null);

    try {
      const res = await fetch("/api/contact", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name, email, phone, topic, message, locale }),
      });
      const json = await res.json().catch(() => ({}));
      if (!res.ok || !json.ok) {
        setStatus("error");
        setErrorMsg(json.error || t("formError"));
        return;
      }
      pushDataLayer({ event: "contact_form_submit", form: "contact" });
      setStatus("sent");
      form.reset();
    } catch {
      setStatus("error");
      setErrorMsg(t("formError"));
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
