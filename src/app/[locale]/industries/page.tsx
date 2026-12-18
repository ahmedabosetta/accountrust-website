import type { Metadata } from "next";
import { hasLocale } from "next-intl";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { notFound } from "next/navigation";
import { industries } from "@/content/odoo";
import { stockPhotos, type StockPhoto as StockPhotoData } from "@/content/site";
import type { Locale } from "@/content/types";
import { alternates } from "@/lib/seo";
import { routing } from "@/i18n/routing";
import { ContactActions } from "@/components/Actions";
import { StockPhoto } from "@/components/StockPhoto";
import { PageHero, Section, SectionTitle } from "@/components/ui";

type Props = { params: Promise<{ locale: string }> };

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale, namespace: "industries" });
  return {
    title: t("metaTitle"),
    description: t("metaDescription"),
    alternates: alternates(locale, "/industries"),
  };
}

export default async function IndustriesPage({ params }: Props) {
  const { locale: raw } = await params;
  if (!hasLocale(routing.locales, raw)) notFound();
  const locale = raw as Locale;
  setRequestLocale(locale);

  const t = await getTranslations("industries");
  const photos: Partial<Record<string, StockPhotoData>> = {
    retail: stockPhotos.retail,
    distribution: stockPhotos.warehouse,
    manufacturing: stockPhotos.manufacturing,
    services: stockPhotos.professional,
    construction: stockPhotos.construction,
  };

  return (
    <>
      <PageHero eyebrow={t("eyebrow")} title={t("title")} intro={t("intro")}>
        <ContactActions location="industries_hero" />
      </PageHero>

      <Section>
        <div className="grid gap-8 sm:grid-cols-2">
          {industries.map((item) => {
            const photo = photos[item.id];
            return (
              <article
                key={item.id}
                className="flex min-w-0 flex-col overflow-hidden rounded-xl border border-slate/15 bg-white shadow-sm"
              >
                {photo ? (
                  <div className="shrink-0 border-b border-slate/10 p-3 pb-0">
                    <StockPhoto
                      photo={photo}
                      className="aspect-[16/10]"
                      sizes="(min-width: 640px) 40vw, 100vw"
                    />
                  </div>
                ) : null}
                <div className="flex flex-1 flex-col p-6">
                  <span className="mb-4 block h-1 w-12 rounded bg-odoo" />
                  <h3 className="text-xl font-bold text-slate">{item.title[locale]}</h3>
                  <p className="mt-3 text-neutral-700">{item.text[locale]}</p>
                </div>
              </article>
            );
          })}
        </div>
      </Section>

      <Section tone="mist">
        <div className="rounded-2xl bg-white px-6 py-10 shadow-sm sm:px-8 md:px-12 md:py-12">
          <SectionTitle title={t("ctaTitle")} intro={t("ctaText")} />
          <div className="mt-8 flex flex-wrap gap-3">
            <ContactActions tone="light" location="industries_cta" />
          </div>
        </div>
      </Section>
    </>
  );
}
