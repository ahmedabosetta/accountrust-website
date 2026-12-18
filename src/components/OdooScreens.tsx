import Image from "next/image";
import { getTranslations } from "next-intl/server";
import { asset } from "@/content/site";

const screens = [
  {
    src: "/images/odoo/accounting.jpg",
    label: "accounting",
    source: "https://www.odoo.com/app/accounting",
  },
  {
    src: "/images/odoo/crm.jpg",
    label: "crm",
    source: "https://www.odoo.com/app/crm",
  },
  {
    src: "/images/odoo/inventory.jpg",
    label: "inventory",
    source: "https://www.odoo.com/app/inventory",
  },
  {
    src: "/images/odoo/manufacturing.jpg",
    label: "manufacturing",
    source: "https://www.odoo.com/app/manufacturing",
  },
] as const;

export async function OdooScreens() {
  const t = await getTranslations("odooShots");

  return (
    <div>
      <div className="grid gap-4 sm:grid-cols-2">
        {screens.map((screen) => (
          <figure key={screen.src} className="min-w-0 overflow-hidden rounded-xl border border-slate/15 bg-white shadow-sm">
            <div className="relative aspect-[16/10] bg-white">
              <Image
                src={asset(screen.src)}
                alt={t(screen.label)}
                fill
                sizes="(min-width: 640px) 36rem, 100vw"
                className="object-cover object-left-top"
              />
            </div>
            <figcaption className="px-3 py-2 text-xs text-neutral-600">
              <a href={screen.source} className="font-bold text-slate underline" target="_blank" rel="noopener noreferrer">
                {t(screen.label)}
              </a>
            </figcaption>
          </figure>
        ))}
      </div>
      <p className="mt-3 text-xs text-neutral-600">
        <a href="https://www.odoo.com" className="underline" target="_blank" rel="noopener noreferrer">
          {t("credit")}
        </a>
      </p>
    </div>
  );
}
