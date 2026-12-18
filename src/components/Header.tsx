"use client";

import { useEffect, useState } from "react";
import { createPortal } from "react-dom";
import Image from "next/image";
import { useTranslations } from "next-intl";
import { Phone } from "lucide-react";
import { Link, usePathname } from "@/i18n/navigation";
import { asset, site, whatsappHref } from "@/content/site";
import { LanguageSwitcher } from "./LanguageSwitcher";
import { WhatsAppIcon } from "./WhatsAppIcon";

const pages = [
  { href: "/odoo", key: "odoo" },
  { href: "/accounting", key: "accounting" },
  { href: "/industries", key: "industries" },
  { href: "/about", key: "about" },
  { href: "/resources", key: "resources" },
  { href: "/faq", key: "faq" },
  { href: "/contact", key: "contact" },
] as const;

export function Header() {
  const t = useTranslations("nav");
  const c = useTranslations("common");
  const pathname = usePathname();
  const [open, setOpen] = useState(false);

  useEffect(() => {
    setOpen(false);
  }, [pathname]);

  useEffect(() => {
    if (!open) return;
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") setOpen(false);
    };
    document.addEventListener("keydown", onKey);
    const previous = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => {
      document.removeEventListener("keydown", onKey);
      document.body.style.overflow = previous;
    };
  }, [open]);

  const close = () => setOpen(false);

  return (
    <header className="sticky top-0 z-[70] border-b border-slate/15 bg-white/95 backdrop-blur">
      <div className="mx-auto flex h-16 max-w-6xl items-center justify-between gap-4 px-4 xl:h-[4.5rem] xl:px-5">
        <Link href="/" className="flex shrink-0 items-center" aria-label={site.name} onClick={close}>
          <Image src={asset(site.logo)} alt="" width={64} height={56} priority className="h-12 w-auto" />
        </Link>

        <nav aria-label={t("menu")} className="hidden min-w-0 items-center gap-x-4 text-sm font-semibold text-slate xl:flex">
          {pages.map((page) => (
            <Link key={page.href} href={page.href} className="whitespace-nowrap hover:text-odoo">
              {t(page.key)}
            </Link>
          ))}
        </nav>

        <div className="hidden shrink-0 items-center gap-3 xl:flex">
          <a href={`tel:${site.phoneE164}`} data-track-location="header" className="whitespace-nowrap text-sm font-bold text-slate hover:text-odoo">
            {site.phone}
          </a>
          <LanguageSwitcher />
          <Link
            href={site.bookingPath}
            className="whitespace-nowrap rounded-md bg-slate px-4 py-2 text-sm font-bold text-white hover:bg-slate-dark"
          >
            {c("bookConsultation")}
          </Link>
        </div>

        <div className="flex items-center gap-2 xl:hidden">
          <a
            href={`tel:${site.phoneE164}`}
            data-track-location="header_mobile"
            aria-label={`${c("call")} ${site.phone}`}
            className="inline-flex h-12 items-center gap-1.5 rounded-md px-1.5 text-sm font-bold whitespace-nowrap text-slate hover:text-odoo"
          >
            <Phone className="h-5 w-5 shrink-0" aria-hidden />
            <span className="hidden min-[375px]:inline">{site.phone}</span>
          </a>
          <LanguageSwitcher />
          <button
            type="button"
            className="inline-flex h-12 w-12 items-center justify-center rounded-md border border-slate/20 text-slate"
            aria-expanded={open}
            aria-controls="site-menu"
            aria-label={open ? t("close") : t("menu")}
            onClick={() => setOpen((value) => !value)}
          >
            {open ? <CloseIcon /> : <MenuIcon />}
          </button>
        </div>
      </div>

      {open &&
        createPortal(
        <div id="site-menu" className="fixed inset-0 z-[60] overflow-y-auto bg-white pt-16 xl:hidden">
          <nav aria-label={t("menu")} className="mx-auto flex max-w-6xl flex-col px-4 pb-8 pt-2">
            {pages.map((page) => (
              <Link
                key={page.href}
                href={page.href}
                onClick={close}
                className="border-b border-slate/10 py-4 text-lg font-bold text-slate"
              >
                {t(page.key)}
              </Link>
            ))}
            <div className="mt-6 grid gap-3">
              <a
                href={`tel:${site.phoneE164}`}
                data-track-location="mobile_menu"
                onClick={close}
                className="flex min-h-12 items-center justify-center rounded-md bg-slate px-4 text-base font-bold text-white"
              >
                {c("call")} · {site.phone}
              </a>
              <a
                href={whatsappHref(c("whatsappMessage"))}
                data-track-location="mobile_menu"
                onClick={close}
                className="flex min-h-12 items-center justify-center gap-2 rounded-md bg-[#25D366] px-4 text-base font-bold text-white"
              >
                <WhatsAppIcon className="h-6 w-6" />
                {c("whatsapp")}
              </a>
              <Link
                href={site.bookingPath}
                onClick={close}
                className="flex min-h-12 items-center justify-center rounded-md border-2 border-slate px-4 text-base font-bold text-slate"
              >
                {c("bookConsultation")}
              </Link>
            </div>
          </nav>
        </div>,
        document.body,
      )}
    </header>
  );
}

function MenuIcon() {
  return (
    <svg viewBox="0 0 24 24" className="h-6 w-6" aria-hidden="true">
      <path fill="currentColor" d="M4 7h16v2H4V7zm0 5h16v2H4v-2zm0 5h16v2H4v-2z" />
    </svg>
  );
}

function CloseIcon() {
  return (
    <svg viewBox="0 0 24 24" className="h-6 w-6" aria-hidden="true">
      <path fill="currentColor" d="M6.4 5 12 10.6 17.6 5 19 6.4 13.4 12 19 17.6 17.6 19 12 13.4 6.4 19 5 17.6 10.6 12 5 6.4 6.4 5z" />
    </svg>
  );
}
