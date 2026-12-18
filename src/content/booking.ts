import type { Localized } from "./types";

export type BookingService = {
  id: "intro" | "corporate" | "partnership" | "personal" | "bookkeeping" | "odoo";
  /** Path under /book/... on this site */
  slug: string;
  name: Localized<string>;
  price: string;
  free?: boolean;
  durationMin: number;
  blurb: Localized<string>;
};

export const INTRO_CALL_SLUG = "free-intro-call";

export const bookingServices: BookingService[] = [
  {
    id: "intro",
    slug: INTRO_CALL_SLUG,
    name: { en: "Free 15-min intro call", fr: "Appel découverte gratuit de 15 min" },
    price: "Free",
    free: true,
    durationMin: 15,
    blurb: {
      en: "A short call about your books, taxes or Odoo. We tell you what you need and what it costs.",
      fr: "Un court appel sur vos livres, vos impôts ou Odoo. Nous vous disons ce qu’il vous faut et ce que cela coûte.",
    },
  },
  {
    id: "corporate",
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
    id: "partnership",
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
    id: "personal",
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
    id: "bookkeeping",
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
    id: "odoo",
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

export function bookingServiceById(id: string) {
  return bookingServices.find((s) => s.id === id);
}

export function bookingServiceBySlug(slug: string) {
  return bookingServices.find((s) => s.slug === slug);
}

/** Map accounting service cards to the matching book route. */
export function bookPathForAccountingId(id: string) {
  const match = bookingServices.find((s) => s.id === id);
  return match ? `/book/${match.slug}` : "/book";
}
