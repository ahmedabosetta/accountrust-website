import type { Metadata } from "next";
import { hasLocale } from "next-intl";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { notFound } from "next/navigation";
import type { Locale } from "@/content/types";
import { alternates } from "@/lib/seo";
import { routing } from "@/i18n/routing";
import { ContactActions } from "@/components/Actions";
import { PageHero, Section, SectionTitle } from "@/components/ui";

type Props = { params: Promise<{ locale: string }> };

const forms = [
  {
    id: "t2125",
    href: "https://www.canada.ca/en/revenue-agency/services/forms-publications/forms/t2125.html",
  },
  {
    id: "t776",
    href: "https://www.canada.ca/en/revenue-agency/services/forms-publications/forms/t776.html",
  },
  {
    id: "t2200",
    href: "https://www.canada.ca/en/revenue-agency/services/forms-publications/forms/t2200.html",
  },
] as const;

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale, namespace: "resources" });
  return {
    title: t("metaTitle"),
    description: t("metaDescription"),
    alternates: alternates(locale, "/resources"),
  };
}

export default async function ResourcesPage({ params }: Props) {
  const { locale: raw } = await params;
  if (!hasLocale(routing.locales, raw)) notFound();
  const locale = raw as Locale;
  setRequestLocale(locale);

  const t = await getTranslations("resources");

  return (
    <>
      <PageHero eyebrow={t("eyebrow")} title={t("title")} intro={t("intro")}>
        <ContactActions location="resources_hero" />
      </PageHero>

      <Section>
        <SectionTitle title={t("formsTitle")} intro={t("formsIntro")} />
        <ul className="mt-10 divide-y divide-slate/15 rounded-xl border border-slate/15 bg-white">
          {forms.map((form) => (
            <li key={form.id} className="p-5 sm:p-6">
              <a
                href={form.href}
                target="_blank"
                rel="noopener noreferrer"
                className="text-lg font-bold text-slate underline hover:text-odoo"
              >
                {t(`form_${form.id}`)}
              </a>
              <p className="mt-2 text-neutral-700">{t(`form_${form.id}_note`)}</p>
            </li>
          ))}
        </ul>
      </Section>

      <Section tone="mist">
        <SectionTitle title={t("ctaTitle")} intro={t("ctaText")} />
        <div className="mt-8 flex flex-wrap gap-3">
          <ContactActions tone="light" location="resources_cta" />
        </div>
      </Section>
    </>
  );
}
