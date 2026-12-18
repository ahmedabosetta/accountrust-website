import type { Metadata } from "next";
import { hasLocale } from "next-intl";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { notFound } from "next/navigation";
import { bookingServices } from "@/content/booking";
import type { Locale } from "@/content/types";
import { alternates } from "@/lib/seo";
import { routing } from "@/i18n/routing";
import { Link } from "@/i18n/navigation";
import { ContactActions } from "@/components/Actions";
import { BookingWidget } from "@/components/BookingWidget";
import { PageHero, Section, SectionTitle } from "@/components/ui";

type Props = { params: Promise<{ locale: string }> };

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale, namespace: "book" });
  return {
    title: t("metaTitle"),
    description: t("metaDescription"),
    alternates: alternates(locale, "/book"),
  };
}

export default async function BookPage({ params }: Props) {
  const { locale: raw } = await params;
  if (!hasLocale(routing.locales, raw)) notFound();
  const locale = raw as Locale;
  setRequestLocale(locale);

  const t = await getTranslations("book");
  const c = await getTranslations("common");

  return (
    <>
      <PageHero eyebrow={t("eyebrow")} title={t("title")} intro={t("intro")}>
        <ContactActions location="book_hero" />
      </PageHero>

      <Section>
        <BookingWidget />
      </Section>

      <Section tone="mist">
        <SectionTitle title={t("servicesTitle")} intro={t("servicesIntro")} />
        <div className="mt-10 grid gap-6 md:grid-cols-2">
          {bookingServices.map((service) => (
            <article
              key={service.id}
              className="flex flex-col rounded-xl border border-slate/15 bg-white p-6 shadow-sm"
            >
              <div className="flex flex-wrap items-start justify-between gap-3">
                <h2 className="text-xl font-bold text-slate">{service.name[locale]}</h2>
                <p className="rounded-md bg-mist px-3 py-1 text-sm font-bold text-slate">
                  {service.free
                    ? `${t("free")} · ${t("durationMin", { min: service.durationMin })}`
                    : service.price === "Consultation"
                      ? service.price
                      : `${c("startingAt")} ${service.price}`}
                </p>
              </div>
              <p className="mt-3 text-neutral-700">{service.blurb[locale]}</p>
              <div className="mt-auto pt-6">
                <Link
                  href={`/book/${service.slug}`}
                  className="inline-flex min-h-12 items-center justify-center rounded-md bg-slate px-5 py-3 text-sm font-bold text-white hover:bg-slate-dark"
                >
                  {c("bookNow")}
                </Link>
              </div>
            </article>
          ))}
        </div>
      </Section>

      <Section>
        <SectionTitle title={t("helpTitle")} intro={t("helpText")} />
        <div className="mt-8 flex flex-wrap gap-3">
          <ContactActions tone="light" location="book_cta" />
        </div>
      </Section>
    </>
  );
}
