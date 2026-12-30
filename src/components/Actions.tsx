import { getTranslations } from "next-intl/server";
import { INTRO_CALL_SLUG } from "@/content/booking";
import { site, whatsappHref } from "@/content/site";
import { ButtonLink } from "./ui";
import { WhatsAppIcon } from "./WhatsAppIcon";

export async function ContactActions({
  tone = "dark",
  location = "page_actions",
}: {
  tone?: "dark" | "light";
  location?: string;
}) {
  const t = await getTranslations("common");
  const message = t("whatsappMessage");

  return (
    <>
      <ButtonLink
        href={`tel:${site.phoneE164}`}
        variant={tone === "dark" ? "primary" : "light"}
        track={location}
      >
        {t("call")}
      </ButtonLink>
      <ButtonLink href={whatsappHref(message)} variant="whatsapp" track={location}>
        {t("whatsapp")}
      </ButtonLink>
      <ButtonLink
        href={site.bookingPath}
        variant={tone === "dark" ? "outline" : "outlineDark"}
      >
        {t("bookConsultation")}
      </ButtonLink>
    </>
  );
}

/** Hero CTAs. Lead with the free intro call, or with phone and WhatsApp when `callFirst`. */
export async function IntroCallActions({
  location,
  callFirst = false,
}: {
  location: string;
  callFirst?: boolean;
}) {
  const t = await getTranslations("common");

  if (callFirst) {
    return (
      <>
        <ButtonLink href={`tel:${site.phoneE164}`} variant="primary" track={location}>
          {t("callNumber", { phone: site.phone })}
        </ButtonLink>
        <ButtonLink href={whatsappHref(t("whatsappMessage"))} variant="whatsapp" track={location}>
          {t("whatsapp")}
        </ButtonLink>
        <ButtonLink href={`/book/${INTRO_CALL_SLUG}`} variant="outline">
          {t("bookFreeCall")}
        </ButtonLink>
      </>
    );
  }

  return (
    <>
      <ButtonLink href={`/book/${INTRO_CALL_SLUG}`} variant="primary">
        {t("bookFreeCall")}
      </ButtonLink>
      <ButtonLink href={`tel:${site.phoneE164}`} variant="outline" track={location}>
        {t("callNumber", { phone: site.phone })}
      </ButtonLink>
      <ButtonLink href={whatsappHref(t("whatsappMessage"))} variant="whatsapp" track={location}>
        {t("whatsapp")}
      </ButtonLink>
    </>
  );
}

export async function StickyBar() {
  const t = await getTranslations("common");

  return (
    <div className="fixed inset-x-0 bottom-0 z-40 border-t border-slate/15 bg-white p-3 shadow-[0_-4px_16px_rgba(29,40,48,0.08)] xl:hidden">
      <div className="mx-auto flex max-w-6xl items-center gap-2">
        <a
          href={`tel:${site.phoneE164}`}
          data-track-location="sticky_bar"
          className="flex min-h-14 flex-1 items-center justify-center rounded-md bg-slate px-3 text-sm font-bold text-white"
        >
          {t("call")}
        </a>
        <a
          href={whatsappHref(t("whatsappMessage"))}
          aria-label={t("whatsapp")}
          data-track-location="sticky_bar"
          className="flex h-14 w-14 shrink-0 items-center justify-center rounded-full bg-[#25D366] text-white shadow-md"
        >
          <WhatsAppIcon className="h-8 w-8" />
        </a>
      </div>
    </div>
  );
}

export async function WhatsAppFloat() {
  const t = await getTranslations("common");

  return (
    <a
      href={whatsappHref(t("whatsappMessage"))}
      aria-label={t("whatsapp")}
      data-track-location="floating_whatsapp"
      className="fixed end-5 bottom-6 z-50 hidden h-14 w-14 items-center justify-center rounded-full bg-[#25D366] text-white shadow-lg xl:flex"
    >
      <WhatsAppIcon />
    </a>
  );
}
