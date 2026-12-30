import type { Metadata } from "next";
import { hasLocale } from "next-intl";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { notFound } from "next/navigation";
import { INTRO_CALL_SLUG } from "@/content/booking";
import { odooMethod, odooWhy } from "@/content/odoo";
import { odooTopicBySlug, odooTopics } from "@/content/odooTopics";
import type { Locale } from "@/content/types";
import { routing } from "@/i18n/routing";
import { Link } from "@/i18n/navigation";
import { alternates, faqJsonLd, jsonLdString } from "@/lib/seo";
import { ContactActions, IntroCallActions } from "@/components/Actions";
import { BookingWidget } from "@/components/BookingWidget";
import { Card, FaqList, PageHero, Section, SectionTitle, TrustBlock } from "@/components/ui";

type Props = { params: Promise<{ locale: string; topic: string }> };

export function generateStaticParams() {
  return odooTopics.map((topic) => ({ topic: topic.slug }));
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { locale, topic: slug } = await params;
  const topic = odooTopicBySlug(slug);
  if (!topic) return {};
  const l = locale as Locale;
  return {
    title: { absolute: topic.metaTitle[l] },
    description: topic.metaDescription[l],
    alternates: alternates(locale, `/odoo/${topic.slug}`),
  };
}

export default async function OdooTopicPage({ params }: Props) {
  const { locale: raw, topic: slug } = await params;
  if (!hasLocale(routing.locales, raw)) notFound();
  const topic = odooTopicBySlug(slug);
  if (!topic) notFound();
  const locale = raw as Locale;
  setRequestLocale(locale);

  const t = await getTranslations("odoo");
  const c = await getTranslations("common");
  const others = odooTopics.filter((o) => o.slug !== topic.slug);

  return (
    <>
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: jsonLdString(faqJsonLd(topic.faqs, locale)) }}
      />
      <PageHero eyebrow={topic.eyebrow[locale]} title={topic.title[locale]} intro={topic.intro[locale]}>
        <IntroCallActions location={`odoo_${topic.slug}_hero`} callFirst />
      </PageHero>
      <TrustBlock locale={locale} label={c("trustLabel")} />

      <Section>
        <SectionTitle title={topic.servicesTitle[locale]} />
        <div className="mt-10 grid gap-6 md:grid-cols-2 lg:grid-cols-3">
          {topic.services.map((s) => (
            <Card key={s.id} title={s.title[locale]} text={s.text[locale]} accent="odoo" />
          ))}
        </div>
      </Section>

      <Section tone="mist">
        <SectionTitle title={t("whyTitle")} />
        <div className="mt-10 grid gap-6 md:grid-cols-3">
          {odooWhy.map((item) => (
            <Card key={item.id} title={item.title[locale]} text={item.text[locale]} />
          ))}
        </div>
      </Section>

      <Section>
        <SectionTitle title={t("methodTitle")} />
        <ol className="mt-10 grid gap-6 md:grid-cols-4">
          {odooMethod.map((step, i) => (
            <li key={step.id} className="rounded-xl border border-slate/15 p-6">
              <span className="text-sm font-bold text-odoo">0{i + 1}</span>
              <h3 className="mt-2 text-xl font-bold text-slate">{step.title[locale]}</h3>
              <p className="mt-3 text-neutral-700">{step.text[locale]}</p>
            </li>
          ))}
        </ol>
      </Section>

      <Section id="book" tone="mist">
        <SectionTitle title={topic.ctaTitle[locale]} />
        <div className="mt-10">
          <BookingWidget initialServiceSlug={INTRO_CALL_SLUG} />
        </div>
      </Section>

      <Section>
        <SectionTitle title={t("faqTitle")} />
        <div className="mt-10">
          <FaqList items={topic.faqs} locale={locale} />
        </div>
        <ul className="mt-10 flex flex-wrap gap-3">
          {others.map((o) => (
            <li key={o.slug}>
              <Link
                href={`/odoo/${o.slug}`}
                className="inline-flex min-h-12 items-center rounded-md border-2 border-slate px-5 py-3 text-sm font-bold text-slate hover:bg-slate hover:text-white"
              >
                {o.navLabel[locale]}
              </Link>
            </li>
          ))}
        </ul>
      </Section>

      <Section>
        <div className="rounded-2xl bg-odoo px-8 py-12 text-white md:px-12">
          <h2 className="text-3xl font-bold md:text-4xl">{t("ctaTitle")}</h2>
          <p className="mt-4 max-w-2xl text-lg text-white/90">{t("ctaText")}</p>
          <div className="mt-8 flex flex-wrap gap-3">
            <ContactActions location={`odoo_${topic.slug}_cta`} />
          </div>
        </div>
      </Section>
    </>
  );
}
