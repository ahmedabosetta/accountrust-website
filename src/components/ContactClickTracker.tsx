"use client";

import { useEffect } from "react";
import { contactClickKind, trackContactClick } from "@/lib/gtm";

/** Tracks every tel: / wa.me link; links name their spot with data-track-location. */
export function ContactClickTracker() {
  useEffect(() => {
    const onClick = (event: MouseEvent) => {
      const target = event.target instanceof Element ? event.target : null;
      const link = target?.closest("a[href]");
      if (!(link instanceof HTMLAnchorElement)) return;
      const kind = contactClickKind(link.href);
      if (!kind) return;
      const label = (link.textContent || link.getAttribute("aria-label") || "").trim();
      trackContactClick(kind, link.dataset.trackLocation || "other", label);
    };
    document.addEventListener("click", onClick, { capture: true });
    return () => document.removeEventListener("click", onClick, { capture: true });
  }, []);

  return null;
}
