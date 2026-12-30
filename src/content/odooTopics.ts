import type { Faq } from "./accounting";
import type { OdooService } from "./odoo";
import type { Localized } from "./types";

// Focused Odoo landing pages, one per ad group. Same no-partner-claims rule as odoo.ts.

export type OdooTopic = {
  slug: "accounting" | "development" | "implementation";
  navLabel: Localized<string>;
  metaTitle: Localized<string>;
  metaDescription: Localized<string>;
  eyebrow: Localized<string>;
  title: Localized<string>;
  intro: Localized<string>;
  servicesTitle: Localized<string>;
  services: OdooService[];
  faqs: Faq[];
  ctaTitle: Localized<string>;
};

export const odooTopics: OdooTopic[] = [
  {
    slug: "accounting",
    navLabel: { en: "Odoo accounting", fr: "Comptabilité Odoo" },
    metaTitle: {
      en: "Odoo Accounting Setup for Canada | AccounTrust Services",
      fr: "Configuration de la comptabilité Odoo au Canada | AccounTrust Services",
    },
    metaDescription: {
      en: "Odoo accounting set up by accountants: Canadian chart of accounts, GST/HST, payroll, bank feeds and ongoing bookkeeping in Odoo.",
      fr: "Comptabilité Odoo configurée par des comptables : plan comptable canadien, TPS/TVH, paie, flux bancaires et tenue de livres continue dans Odoo.",
    },
    eyebrow: { en: "Odoo accounting for Canada", fr: "Comptabilité Odoo pour le Canada" },
    title: {
      en: "Odoo accounting, set up by accountants.",
      fr: "La comptabilité Odoo, configurée par des comptables.",
    },
    intro: {
      en: "We configure Odoo accounting for Canadian businesses: chart of accounts, GST/HST, payroll and bank feeds. Then we can keep your books in Odoo every month.",
      fr: "Nous configurons la comptabilité Odoo pour les entreprises canadiennes : plan comptable, TPS/TVH, paie et flux bancaires. Nous pouvons ensuite tenir vos livres dans Odoo chaque mois.",
    },
    servicesTitle: { en: "What we set up in Odoo accounting", fr: "Ce que nous configurons dans la comptabilité Odoo" },
    services: [
      {
        id: "coa",
        title: { en: "Canadian chart of accounts", fr: "Plan comptable canadien" },
        text: {
          en: "A chart of accounts that matches how your accountant reports, with fiscal year, journals and opening balances set correctly.",
          fr: "Un plan comptable conforme à la façon dont votre comptable produit ses rapports, avec l’exercice, les journaux et les soldes d’ouverture bien configurés.",
        },
      },
      {
        id: "gst",
        title: { en: "GST/HST and provincial tax", fr: "TPS/TVH et taxes provinciales" },
        text: {
          en: "Tax rates, fiscal positions and reports set up so GST/HST returns come straight from Odoo.",
          fr: "Taux de taxe, positions fiscales et rapports configurés pour que les déclarations de TPS/TVH sortent directement d’Odoo.",
        },
      },
      {
        id: "payroll",
        title: { en: "Odoo payroll for Canada", fr: "Paie Odoo pour le Canada" },
        text: {
          en: "Payroll structure, deductions and remittances planned for Canadian requirements, or connected to your current payroll provider.",
          fr: "Structure de paie, retenues et versements planifiés selon les exigences canadiennes, ou reliés à votre fournisseur de paie actuel.",
        },
      },
      {
        id: "bank",
        title: { en: "Bank feeds and reconciliation", fr: "Flux bancaires et rapprochement" },
        text: {
          en: "Bank and card feeds connected, with reconciliation rules so month-end takes hours, not days.",
          fr: "Flux bancaires et de cartes reliés, avec des règles de rapprochement pour que la fin de mois prenne des heures, pas des jours.",
        },
      },
      {
        id: "migration",
        title: { en: "Move your books from QuickBooks, Sage or Xero", fr: "Transfert depuis QuickBooks, Sage ou Xero" },
        text: {
          en: "We move customers, vendors, open invoices and balances, then reconcile totals against your old system before go-live.",
          fr: "Nous transférons clients, fournisseurs, factures ouvertes et soldes, puis réconcilions les totaux avec votre ancien système avant la mise en service.",
        },
      },
      {
        id: "bookkeeping",
        title: { en: "Monthly bookkeeping in Odoo", fr: "Tenue de livres mensuelle dans Odoo" },
        text: {
          en: "After setup, our bookkeepers can work directly in your Odoo: reconciliations, month-end, year-end and filings.",
          fr: "Après la configuration, nos teneurs de livres peuvent travailler directement dans votre Odoo : rapprochements, fin de mois, fin d’exercice et déclarations.",
        },
      },
    ],
    faqs: [
      {
        q: { en: "Does Odoo handle Canadian GST/HST?", fr: "Odoo gère-t-il la TPS/TVH canadienne?" },
        a: {
          en: ["Yes. Odoo has Canadian tax support, and we configure the rates, fiscal positions and reports for your provinces so returns can be prepared from Odoo."],
          fr: ["Oui. Odoo prend en charge la fiscalité canadienne, et nous configurons les taux, les positions fiscales et les rapports selon vos provinces pour préparer les déclarations à partir d’Odoo."],
        },
      },
      {
        q: { en: "Can you keep our books in Odoo after setup?", fr: "Pouvez-vous tenir nos livres dans Odoo après la configuration?" },
        a: {
          en: ["Yes. We are an accounting firm, so we can handle monthly bookkeeping, reconciliations, year-end and filings inside your Odoo."],
          fr: ["Oui. Nous sommes un cabinet comptable : nous pouvons assurer la tenue de livres mensuelle, les rapprochements, la fin d’exercice et les déclarations dans votre Odoo."],
        },
      },
      {
        q: { en: "We already use Odoo but the books are wrong. Can you fix it?", fr: "Nous utilisons déjà Odoo, mais les livres sont erronés. Pouvez-vous corriger?" },
        a: {
          en: ["Yes. We review the chart of accounts, taxes and reconciliations, correct the setup and clean up past entries."],
          fr: ["Oui. Nous examinons le plan comptable, les taxes et les rapprochements, corrigeons la configuration et nettoyons les écritures passées."],
        },
      },
    ],
    ctaTitle: { en: "Book a free 15-minute Odoo accounting call", fr: "Réservez un appel gratuit de 15 minutes sur la comptabilité Odoo" },
  },
  {
    slug: "development",
    navLabel: { en: "Odoo development", fr: "Développement Odoo" },
    metaTitle: {
      en: "Custom Odoo Development and Integrations | AccounTrust Services",
      fr: "Développement Odoo sur mesure et intégrations | AccounTrust Services",
    },
    metaDescription: {
      en: "In-house Odoo developers for custom modules, API integrations, e-commerce connectors, version upgrades and migrations, for businesses across Canada.",
      fr: "Développeurs Odoo internes pour modules sur mesure, intégrations API, connecteurs de commerce électronique, mises à niveau et migrations, partout au Canada.",
    },
    eyebrow: { en: "Odoo development", fr: "Développement Odoo" },
    title: {
      en: "Custom Odoo development by an in-house team.",
      fr: "Développement Odoo sur mesure par une équipe interne.",
    },
    intro: {
      en: "Our developers build custom modules, integrations and upgrades. Our accountants make sure what gets built still produces correct books.",
      fr: "Nos développeurs créent des modules sur mesure, des intégrations et des mises à niveau. Nos comptables s’assurent que ce qui est construit produit toujours des livres exacts.",
    },
    servicesTitle: { en: "What our Odoo developers build", fr: "Ce que nos développeurs Odoo réalisent" },
    services: [
      {
        id: "modules",
        title: { en: "Custom Odoo modules", fr: "Modules Odoo sur mesure" },
        text: {
          en: "New modules, fields, workflows, approvals and reports when standard Odoo does not fit how you work.",
          fr: "Nouveaux modules, champs, flux de travail, approbations et rapports lorsque Odoo standard ne correspond pas à votre façon de travailler.",
        },
      },
      {
        id: "api",
        title: { en: "API integrations", fr: "Intégrations API" },
        text: {
          en: "Connect Odoo to your bank, payment processor, CRM, shipping or any system with an API, so data moves without retyping.",
          fr: "Reliez Odoo à votre banque, à votre processeur de paiement, à votre CRM, à l’expédition ou à tout système doté d’une API, sans ressaisie.",
        },
      },
      {
        id: "ecommerce",
        title: { en: "E-commerce integration", fr: "Intégration du commerce électronique" },
        text: {
          en: "Shopify, WooCommerce and marketplace orders, stock and payouts synced with Odoo inventory and accounting.",
          fr: "Commandes, stocks et versements Shopify, WooCommerce et places de marché synchronisés avec l’inventaire et la comptabilité Odoo.",
        },
      },
      {
        id: "upgrade",
        title: { en: "Version upgrades", fr: "Mises à niveau de version" },
        text: {
          en: "Move to a newer Odoo version with custom code ported, data checked and balances reconciled after the upgrade.",
          fr: "Passez à une version plus récente d’Odoo avec le code sur mesure adapté, les données vérifiées et les soldes réconciliés après la mise à niveau.",
        },
      },
      {
        id: "migration",
        title: { en: "Data migration", fr: "Migration de données" },
        text: {
          en: "Scripts to move data from QuickBooks, Sage, Xero, spreadsheets or other ERPs into Odoo, tested before go-live.",
          fr: "Scripts pour transférer les données de QuickBooks, Sage, Xero, de tableurs ou d’autres ERP vers Odoo, testés avant la mise en service.",
        },
      },
      {
        id: "support",
        title: { en: "Ongoing development support", fr: "Soutien au développement continu" },
        text: {
          en: "Fixes, small changes and new features after go-live from the same team that built them.",
          fr: "Corrections, petits changements et nouvelles fonctionnalités après la mise en service par l’équipe qui les a créés.",
        },
      },
    ],
    faqs: [
      {
        q: { en: "Do you have your own Odoo developers?", fr: "Avez-vous vos propres développeurs Odoo?" },
        a: {
          en: ["Yes. Development is done by our in-house team, working alongside our accountants on the same project."],
          fr: ["Oui. Le développement est réalisé par notre équipe interne, qui travaille avec nos comptables sur le même projet."],
        },
      },
      {
        q: { en: "Can you take over a project another developer started?", fr: "Pouvez-vous reprendre un projet commencé par un autre développeur?" },
        a: {
          en: ["Yes. We review the existing code and setup, tell you what is worth keeping, and continue from there."],
          fr: ["Oui. Nous examinons le code et la configuration existants, vous indiquons ce qui vaut la peine d’être conservé, puis poursuivons."],
        },
      },
      {
        q: { en: "How is custom development priced?", fr: "Comment le développement sur mesure est-il facturé?" },
        a: {
          en: ["We scope the work first and agree on a price or budget before development starts. The free 15-minute call is the first step."],
          fr: ["Nous définissons d’abord la portée du travail et convenons d’un prix ou d’un budget avant le début du développement. L’appel gratuit de 15 minutes est la première étape."],
        },
      },
    ],
    ctaTitle: { en: "Book a free 15-minute call about your Odoo build", fr: "Réservez un appel gratuit de 15 minutes sur votre projet Odoo" },
  },
  {
    slug: "implementation",
    navLabel: { en: "Odoo implementation", fr: "Mise en œuvre d’Odoo" },
    metaTitle: {
      en: "Odoo Implementation and Consulting in Canada | AccounTrust Services",
      fr: "Mise en œuvre et conseil Odoo au Canada | AccounTrust Services",
    },
    metaDescription: {
      en: "Full-cycle Odoo implementation for Canadian businesses: analysis, setup, customization, migration, training and support, delivered remotely across Canada.",
      fr: "Mise en œuvre complète d’Odoo pour les entreprises canadiennes : analyse, configuration, personnalisation, migration, formation et soutien, à distance partout au Canada.",
    },
    eyebrow: { en: "Odoo implementation in Canada", fr: "Mise en œuvre d’Odoo au Canada" },
    title: {
      en: "Full-cycle Odoo implementation, from first call to go-live.",
      fr: "Mise en œuvre complète d’Odoo, du premier appel à la mise en service.",
    },
    intro: {
      en: "Odoo consultants, developers and accountants on one team. We plan, configure, customize and migrate, then train your staff and support you after go-live, anywhere in Canada.",
      fr: "Consultants Odoo, développeurs et comptables dans une seule équipe. Nous planifions, configurons, personnalisons et migrons, puis formons votre personnel et vous soutenons après la mise en service, partout au Canada.",
    },
    servicesTitle: { en: "The full Odoo cycle", fr: "Le cycle Odoo complet" },
    services: [
      {
        id: "analysis",
        title: { en: "Business analysis", fr: "Analyse des besoins" },
        text: {
          en: "We map sales, purchasing, inventory, projects and accounting, and agree on a realistic first phase.",
          fr: "Nous cartographions les ventes, les achats, l’inventaire, les projets et la comptabilité, et convenons d’une première phase réaliste.",
        },
      },
      {
        id: "configure",
        title: { en: "Configuration", fr: "Configuration" },
        text: {
          en: "Odoo apps configured around your workflows, with Canadian tax and reporting set up from the start.",
          fr: "Applications Odoo configurées selon vos flux de travail, avec la fiscalité et les rapports canadiens dès le départ.",
        },
      },
      {
        id: "customize",
        title: { en: "Customization and integrations", fr: "Personnalisation et intégrations" },
        text: {
          en: "Our in-house developers add custom modules and connect Odoo to the tools you already use.",
          fr: "Nos développeurs internes ajoutent des modules sur mesure et relient Odoo aux outils que vous utilisez déjà.",
        },
      },
      {
        id: "migrate",
        title: { en: "Data migration", fr: "Migration des données" },
        text: {
          en: "Data moved from QuickBooks, Sage, Xero or spreadsheets, then reconciled before go-live.",
          fr: "Données transférées depuis QuickBooks, Sage, Xero ou des tableurs, puis réconciliées avant la mise en service.",
        },
      },
      {
        id: "train",
        title: { en: "Training and go-live", fr: "Formation et mise en service" },
        text: {
          en: "Training for each team, a planned go-live date and hands-on help in the first weeks.",
          fr: "Formation de chaque équipe, une date de mise en service planifiée et de l’aide concrète durant les premières semaines.",
        },
      },
      {
        id: "support",
        title: { en: "Odoo support", fr: "Soutien Odoo" },
        text: {
          en: "Ongoing support, fixes and improvements, plus bookkeeping in Odoo if you want it.",
          fr: "Soutien continu, corrections et améliorations, ainsi que la tenue de livres dans Odoo si vous le souhaitez.",
        },
      },
    ],
    faqs: [
      {
        q: { en: "Do you work with businesses outside Alberta?", fr: "Travaillez-vous avec des entreprises hors de l’Alberta?" },
        a: {
          en: ["Yes. Our office is in Edmonton, and Odoo projects are delivered remotely for businesses across Canada."],
          fr: ["Oui. Notre bureau est à Edmonton, et les projets Odoo sont réalisés à distance pour des entreprises partout au Canada."],
        },
      },
      {
        q: { en: "How long does an Odoo implementation take?", fr: "Combien de temps dure une mise en œuvre d’Odoo?" },
        a: {
          en: ["It depends on scope. We agree on phases and milestones at the start, so you know the timeline before work begins."],
          fr: ["Cela dépend de la portée. Nous convenons des phases et des jalons au départ, afin que vous connaissiez l’échéancier avant le début des travaux."],
        },
      },
      {
        q: { en: "Can you rescue a stalled Odoo project?", fr: "Pouvez-vous sauver un projet Odoo au point mort?" },
        a: {
          en: ["Yes. We review what is in place, fix the foundations and get the project back on track."],
          fr: ["Oui. Nous examinons ce qui est en place, corrigeons les fondations et remettons le projet sur la bonne voie."],
        },
      },
    ],
    ctaTitle: { en: "Book a free 15-minute Odoo project call", fr: "Réservez un appel gratuit de 15 minutes sur votre projet Odoo" },
  },
];

export function odooTopicBySlug(slug: string) {
  return odooTopics.find((t) => t.slug === slug);
}
