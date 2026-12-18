import { Fragment } from "react";
import { getTranslations } from "next-intl/server";
import { Link } from "@/i18n/navigation";
import { site, stockPhotos, whatsappHref } from "@/content/site";

const creditPhotos = Object.values(stockPhotos);

export async function Footer() {
  const t = await getTranslations("footer");
  const c = await getTranslations("common");

  return (
    <footer className="bg-slate-dark text-white">
      <div className="mx-auto grid max-w-6xl gap-10 px-5 py-14 md:grid-cols-4">
        <div>
          <p className="text-lg font-bold">{site.name}</p>
          <p className="mt-2 text-sm text-white/80">{c("footerTagline")}</p>
        </div>

        <div>
          <h2 className="text-sm font-bold uppercase tracking-wide text-silver">
            {t("servicesTitle")}
          </h2>
          <ul className="mt-3 space-y-1 text-sm">
            <li><Link href="/odoo" className="inline-flex min-h-11 items-center hover:underline">{t("odooLink")}</Link></li>
            <li><Link href="/accounting" className="inline-flex min-h-11 items-center hover:underline">{t("accountingLink")}</Link></li>
            <li><Link href="/industries" className="inline-flex min-h-11 items-center hover:underline">{t("industriesLink")}</Link></li>
          </ul>
        </div>

        <div>
          <h2 className="text-sm font-bold uppercase tracking-wide text-silver">
            {t("companyTitle")}
          </h2>
          <ul className="mt-3 space-y-1 text-sm">
            <li><Link href="/about" className="inline-flex min-h-11 items-center hover:underline">{t("aboutLink")}</Link></li>
            <li><Link href="/resources" className="inline-flex min-h-11 items-center hover:underline">{t("resourcesLink")}</Link></li>
            <li><Link href="/faq" className="inline-flex min-h-11 items-center hover:underline">{t("faqLink")}</Link></li>
            <li><Link href="/contact" className="inline-flex min-h-11 items-center hover:underline">{t("contactLink")}</Link></li>
            <li><Link href={site.bookingPath} className="inline-flex min-h-11 items-center hover:underline">{t("bookLink")}</Link></li>
          </ul>
        </div>

        <div>
          <h2 className="text-sm font-bold uppercase tracking-wide text-silver">
            {t("contactTitle")}
          </h2>
          <ul className="mt-3 space-y-1 text-sm">
            <li>
              <a href={`tel:${site.phoneE164}`} data-track-location="footer" className="hover:underline">
                {site.phone}
              </a>
            </li>
            <li>
              <a href={whatsappHref(c("whatsappMessage"))} data-track-location="footer" className="hover:underline">
                {c("whatsapp")}
              </a>
            </li>
            <li>
              <a href={`mailto:${site.email}`} className="hover:underline break-all">
                {site.email}
              </a>
            </li>
            <li className="text-white/80">
              {`${site.address.street}, ${site.address.city}, ${site.address.region} ${site.address.postalCode}`}
            </li>
          </ul>
        </div>
      </div>
      <div className="border-t border-white/10">
        <div className="mx-auto max-w-6xl space-y-2 px-5 py-5 text-xs text-white/70">
          <p>
            {`© ${site.name} ${c("rights")}`}
          </p>
          <p>
            <span>{`${t("photoCredits")}: `}</span>
            {creditPhotos.map((photo, index) => (
              <Fragment key={photo.src}>
                {index > 0 ? <span>, </span> : null}
                <a
                  href={photo.profile}
                  className="underline"
                  target="_blank"
                  rel="noopener noreferrer"
                >
                  {photo.photographer}
                </a>
              </Fragment>
            ))}
            <span>{` ${c("photoOn")} `}</span>
            <a
              href="https://unsplash.com"
              className="underline"
              target="_blank"
              rel="noopener noreferrer"
            >
              Unsplash
            </a>
            <span>.</span>
          </p>
        </div>
      </div>
    </footer>
  );
}
