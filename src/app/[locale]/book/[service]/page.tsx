import type { Metadata } from "next";
import { hasLocale } from "next-intl";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { notFound } from "next/navigation";
import { bookingServiceBySlug, bookingServices } from "@/content/booking";
import { site } from "@/content/site";
import type { Locale } from "@/content/types";
import { alternates } from "@/lib/seo";
import { routing } from "@/i18n/routing";
import { Link } from "@/i18n/navigation";
import { BookingWidget } from "@/components/BookingWidget";
import { PageHero, Section } from "@/components/ui";

type Props = { params: Promise<{ locale: string; service: string }> };

export function generateStaticParams() {
  return bookingServices.map((service) => ({ service: service.slug }));
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { locale, service: slug } = await params;
  const service = bookingServiceBySlug(slug);
  if (!service) return {};
  const t = await getTranslations({ locale, namespace: "book" });
  const name = service.name[locale as Locale] ?? service.name.en;
  return {
    title: t("serviceMetaTitle", { service: name }),
    description: t("serviceMetaDescription", { service: name }),
    alternates: alternates(locale, `/book/${service.slug}`),
  };
}

export default async function BookServicePage({ params }: Props) {
  const { locale: raw, service: slug } = await params;
  if (!hasLocale(routing.locales, raw)) notFound();
  const locale = raw as Locale;
  const service = bookingServiceBySlug(slug);
  if (!service) notFound();
  setRequestLocale(locale);

  const t = await getTranslations("book");
  const c = await getTranslations("common");
  const name = service.name[locale];

  return (
    <>
      <PageHero
        eyebrow={t("eyebrow")}
        title={t("serviceTitle", { service: name })}
        intro={
          service.free
            ? t("freeServiceIntro", { min: service.durationMin })
            : t("serviceIntro", { service: name, price: service.price })
        }
      >
        <Link
          href="/book"
          className="inline-flex min-h-12 items-center justify-center rounded-md border-2 border-white px-5 py-3 text-sm font-bold text-white hover:bg-white hover:text-slate"
        >
          {t("allServices")}
        </Link>
        <a
          href={`tel:${site.phoneE164}`}
          data-track-location="book_service_hero"
          className="inline-flex min-h-12 items-center justify-center rounded-md bg-white px-5 py-3 text-sm font-bold text-slate"
        >
          {c("call")}
        </a>
      </PageHero>

      <Section>
        <BookingWidget initialServiceSlug={service.slug} />
      </Section>
    </>
  );
}
