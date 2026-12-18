import type { Metadata } from "next";
import { Raleway } from "next/font/google";
import { notFound } from "next/navigation";
import { hasLocale, NextIntlClientProvider } from "next-intl";
import { setRequestLocale } from "next-intl/server";
import { StickyBar, WhatsAppFloat } from "@/components/Actions";
import { ContactClickTracker } from "@/components/ContactClickTracker";
import { Footer } from "@/components/Footer";
import {
  GoogleTagManager,
  GoogleTagManagerNoscript,
} from "@/components/GoogleTagManager";
import { Header } from "@/components/Header";
import { routing } from "@/i18n/routing";
import { asset } from "@/content/site";
import type { Locale } from "@/content/types";
import { businessJsonLd, jsonLdString } from "@/lib/seo";
import "../globals.css";

const raleway = Raleway({
  subsets: ["latin", "latin-ext"],
  variable: "--font-raleway",
  display: "swap",
});

export function generateStaticParams() {
  return routing.locales.map((locale) => ({ locale }));
}

export const metadata: Metadata = {
  metadataBase: new URL("https://www.accountrustsvcs.com"),
  icons: { icon: asset("/logo.svg") },
};

export default async function LocaleLayout({
  children,
  params,
}: {
  children: React.ReactNode;
  params: Promise<{ locale: string }>;
}) {
  const { locale } = await params;
  if (!hasLocale(routing.locales, locale)) {
    notFound();
  }
  setRequestLocale(locale);

  return (
    <html lang={locale} className={`${raleway.variable} h-full antialiased`}>
      <head>
        <GoogleTagManager />
      </head>
      <body className="flex min-h-full flex-col pb-24 xl:pb-0">
        <GoogleTagManagerNoscript />
        <script
          type="application/ld+json"
          dangerouslySetInnerHTML={{
            __html: jsonLdString(businessJsonLd(locale as Locale)),
          }}
        />
        <NextIntlClientProvider>
          <Header />
          <main className="flex-1">{children}</main>
          <Footer />
          <StickyBar />
          <WhatsAppFloat />
          <ContactClickTracker />
        </NextIntlClientProvider>
      </body>
    </html>
  );
}
