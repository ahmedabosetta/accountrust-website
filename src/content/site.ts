import type { Localized } from "./types";

// Facts taken from the existing accountrustsvcs.com site.
export const site = {
  name: "AccounTrust Services Inc.",
  shortName: "AccounTrust",
  url: "https://www.accountrustsvcs.com",
  logo: "/logo.svg",
  phone: "780-652-6097",
  phoneE164: "+17806526097",
  email: "dsaleh@accountrustsvcs.com",
  address: {
    street: "4408 - 97 Street NW",
    city: "Edmonton",
    region: "AB",
    postalCode: "T6E 5R9",
    country: "CA",
  },
  /** Local booking page on this site (not the old Wix domain). */
  bookingPath: "/book",
  whatsappNumber: "17806526097",
  colors: {
    slate: "#3d5565",
    silver: "#afb9bc",
    odoo: "#714b67",
  },
} as const;

// Public files are not prefixed automatically when images are unoptimized.
export function asset(path: string) {
  return `${process.env.NEXT_PUBLIC_BASE_PATH ?? ""}${path}`;
}

export function whatsappHref(message: string) {
  return `https://wa.me/${site.whatsappNumber}?text=${encodeURIComponent(message)}`;
}

export type TrustPoint = {
  id: "since" | "office" | "pricing" | "oneRoof";
  text: Localized<string>;
};

export const trustPoints: TrustPoint[] = [
  {
    id: "since",
    text: { en: "Serving Edmonton since 2015", fr: "Au service d’Edmonton depuis 2015" },
  },
  {
    id: "office",
    text: {
      en: "Edmonton-based office at 4408 97 St NW",
      fr: "Bureau à Edmonton, 4408 97 St NW",
    },
  },
  {
    id: "pricing",
    text: { en: "Fixed monthly pricing", fr: "Tarifs mensuels fixes" },
  },
  {
    id: "oneRoof",
    text: {
      en: "Accounting + Odoo under one roof",
      fr: "Comptabilité et Odoo sous un même toit",
    },
  },
];

export type StockPhoto = {
  src: string;
  altKey:
    | "accounting"
    | "retail"
    | "warehouse"
    | "manufacturing"
    | "construction"
    | "meeting"
    | "professional";
  photographer: string;
  profile: string;
};

// Names and profile links taken from the Unsplash photo pages for these files.
export const stockPhotos: Record<StockPhoto["altKey"], StockPhoto> = {
  accounting: {
    src: "/images/stock/accounting.jpg",
    altKey: "accounting",
    photographer: "Kelly Sikkema",
    profile: "https://unsplash.com/@kellysikkema",
  },
  retail: {
    src: "/images/stock/retail.jpg",
    altKey: "retail",
    photographer: "Clark Street Mercantile",
    profile: "https://unsplash.com/@mercantile",
  },
  warehouse: {
    src: "/images/stock/warehouse.jpg",
    altKey: "warehouse",
    photographer: "Lance Chang",
    profile: "https://unsplash.com/@carmendis",
  },
  manufacturing: {
    src: "/images/stock/manufacturing.jpg",
    altKey: "manufacturing",
    photographer: "Cemrecan Yurtman",
    profile: "https://unsplash.com/@cmrcn_",
  },
  construction: {
    src: "/images/stock/construction.jpg",
    altKey: "construction",
    photographer: "alan boyce",
    profile: "https://unsplash.com/@abcpac",
  },
  meeting: {
    src: "/images/stock/meeting.jpg",
    altKey: "meeting",
    photographer: "Dylan Gillis",
    profile: "https://unsplash.com/@mainermedia",
  },
  professional: {
    src: "/images/stock/professional.jpg",
    altKey: "professional",
    photographer: "Annie Spratt",
    profile: "https://unsplash.com/@anniespratt",
  },
};
