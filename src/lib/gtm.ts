export const GTM_ID = "GTM-THSDDCQN";

declare global {
  interface Window {
    dataLayer?: Record<string, unknown>[];
  }
}

/** Push a custom event to the GTM dataLayer (browser-only). */
export function pushDataLayer(payload: Record<string, unknown>) {
  if (typeof window === "undefined") return;
  window.dataLayer = window.dataLayer || [];
  window.dataLayer.push(payload);
}

export type ContactClickKind = "phone" | "whatsapp";

export function contactClickKind(href: string): ContactClickKind | null {
  if (href.startsWith("tel:")) return "phone";
  if (/^https?:\/\/(api\.)?wa\.me\//.test(href) || href.includes("api.whatsapp.com/")) {
    return "whatsapp";
  }
  return null;
}

/** Push `phone_click` / `whatsapp_click` with where on the site it happened. */
export function trackContactClick(kind: ContactClickKind, location: string, label = "") {
  pushDataLayer({
    event: kind === "phone" ? "phone_click" : "whatsapp_click",
    click_location: location,
    click_label: label,
    page_path: typeof window === "undefined" ? "" : window.location.pathname,
  });
}
