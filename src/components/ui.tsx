import Image from "next/image";
import { CalendarCheck, Layers, MapPin, Receipt } from "lucide-react";
import { Link } from "@/i18n/navigation";
import type { Faq } from "@/content/accounting";
import { trustPoints, type TrustPoint } from "@/content/site";
import type { Locale } from "@/content/types";

export function Eyebrow({ children }: { children: React.ReactNode }) {
  return (
    <p className="text-xs font-bold uppercase tracking-[0.18em] text-odoo">
      {children}
    </p>
  );
}

export function PageHero({
  eyebrow,
  title,
  intro,
  note,
  image,
  children,
}: {
  eyebrow: string;
  title: string;
  intro: string;
  note?: string;
  image?: string;
  children?: React.ReactNode;
}) {
  return (
    <section className="relative isolate overflow-hidden bg-slate text-white">
      {image && (
        <>
          <Image
            src={image}
            alt=""
            fill
            priority
            sizes="100vw"
            className="-z-10 object-cover opacity-30"
          />
        </>
      )}
      <div className="mx-auto max-w-6xl px-5 py-14 md:py-24">
        <p className="text-xs font-bold uppercase tracking-[0.18em] text-silver">
          {eyebrow}
        </p>
        <h1 className="mt-3 max-w-3xl text-3xl font-bold leading-tight sm:text-4xl md:text-5xl">
          {title}
        </h1>
        <p className="mt-6 max-w-2xl text-lg text-white/90">{intro}</p>
        {note && <p className="mt-4 max-w-2xl text-base font-semibold text-silver">{note}</p>}
        {children && <div className="mt-8 flex flex-wrap gap-3">{children}</div>}
      </div>
    </section>
  );
}

const trustIcons: Record<TrustPoint["id"], typeof MapPin> = {
  since: CalendarCheck,
  office: MapPin,
  pricing: Receipt,
  oneRoof: Layers,
};

export function TrustBlock({ locale, label }: { locale: Locale; label: string }) {
  return (
    <section aria-label={label} className="border-b border-slate/10 bg-white">
      <ul className="mx-auto grid max-w-6xl grid-cols-2 gap-x-5 gap-y-3 px-5 py-5 lg:grid-cols-4">
        {trustPoints.map((point) => {
          const Icon = trustIcons[point.id];
          return (
            <li key={point.id} className="flex items-center gap-2.5 text-sm font-semibold text-slate">
              <Icon className="h-5 w-5 shrink-0 text-odoo" aria-hidden />
              {point.text[locale]}
            </li>
          );
        })}
      </ul>
    </section>
  );
}

export function Section({
  id,
  tone = "white",
  children,
}: {
  id?: string;
  tone?: "white" | "mist";
  children: React.ReactNode;
}) {
  return (
    <section
      id={id}
      className={tone === "mist" ? "bg-mist" : "bg-white"}
    >
      <div className="mx-auto max-w-6xl px-5 py-12 md:py-20">{children}</div>
    </section>
  );
}

export function SectionTitle({
  title,
  intro,
}: {
  title: string;
  intro?: string;
}) {
  return (
    <div className="max-w-3xl">
      <h2 className="text-2xl font-bold leading-tight text-slate sm:text-3xl md:text-4xl">{title}</h2>
      {intro && <p className="mt-4 text-lg text-neutral-700">{intro}</p>}
    </div>
  );
}

export function Card({
  title,
  text,
  children,
  accent = "slate",
}: {
  title: string;
  text?: string;
  children?: React.ReactNode;
  accent?: "slate" | "odoo";
}) {
  return (
    <div className="flex flex-col rounded-xl border border-slate/15 bg-white p-6 shadow-sm">
      <span
        className={`mb-4 block h-1 w-12 rounded ${
          accent === "odoo" ? "bg-odoo" : "bg-slate"
        }`}
      />
      <h3 className="text-xl font-bold text-slate">{title}</h3>
      {text && <p className="mt-3 text-neutral-700">{text}</p>}
      {children}
    </div>
  );
}

export function ButtonLink({
  href,
  variant = "primary",
  children,
  external = false,
  track,
}: {
  href: string;
  variant?: "primary" | "light" | "outline" | "outlineDark" | "whatsapp";
  children: React.ReactNode;
  external?: boolean;
  track?: string;
}) {
  const styles = {
    primary: "bg-white text-slate hover:bg-mist",
    light: "bg-slate text-white hover:bg-slate-dark",
    outline: "border-2 border-white text-white hover:bg-white hover:text-slate",
    outlineDark: "border-2 border-slate text-slate hover:bg-slate hover:text-white",
    whatsapp: "bg-[#128C7E] text-white hover:bg-[#0d6b61]",
  }[variant];
  const className = `inline-flex min-h-12 items-center justify-center rounded-md px-5 py-3 text-sm font-bold transition ${styles}`;

  if (external || href.startsWith("http") || href.startsWith("mailto:") || href.startsWith("tel:")) {
    return (
      <a href={href} className={className} data-track-location={track}>
        {children}
      </a>
    );
  }
  return (
    <Link href={href} className={className}>
      {children}
    </Link>
  );
}

export function FaqList({ items, locale }: { items: Faq[]; locale: Locale }) {
  return (
    <div className="divide-y divide-slate/15 rounded-xl border border-slate/15 bg-white">
      {items.map((item) => (
        <details key={item.q[locale]} className="group p-6">
          <summary className="flex cursor-pointer list-none items-center justify-between gap-4 text-lg font-bold text-slate">
            {item.q[locale]}
            <span className="text-2xl text-odoo transition group-open:rotate-45" aria-hidden>
              +
            </span>
          </summary>
          <ul className="mt-4 list-disc space-y-2 ps-6 text-neutral-700">
            {item.a[locale].map((line) => (
              <li key={line}>{line}</li>
            ))}
          </ul>
        </details>
      ))}
    </div>
  );
}
