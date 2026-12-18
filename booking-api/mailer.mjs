import nodemailer from "nodemailer";

const SMTP_HOST = process.env.SMTP_HOST || "";
const SMTP_PORT = Number(process.env.SMTP_PORT || 465);
const SMTP_SECURE =
  process.env.SMTP_SECURE !== undefined
    ? process.env.SMTP_SECURE === "true"
    : SMTP_PORT === 465;
const SMTP_USER = process.env.SMTP_USER || "";
const SMTP_PASS = process.env.SMTP_PASS || "";
const SMTP_FROM =
  process.env.SMTP_FROM || "AccounTrust Website <app@sijiltech.com>";
const NOTIFY_TO =
  process.env.NOTIFY_TO ||
  "dsaleh@accountrustsvcs.com,ahmedabose6a@gmail.com";
const ADMIN_URL = "https://www.accountrustsvcs.com/admin/";

let transporter = null;

function getTransporter() {
  if (!SMTP_HOST || !SMTP_USER || !SMTP_PASS) {
    return null;
  }
  if (!transporter) {
    transporter = nodemailer.createTransport({
      host: SMTP_HOST,
      port: SMTP_PORT,
      secure: SMTP_SECURE,
      auth: {
        user: SMTP_USER,
        pass: SMTP_PASS,
      },
    });
  }
  return transporter;
}

export function escapeHtml(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function renderRows(rows) {
  return rows
    .filter(([, val]) => val !== undefined && val !== null && String(val).trim() !== "")
    .map(
      ([label, val]) => `
        <tr>
          <td style="padding:10px 14px;border-bottom:1px solid #eef2f4;font-size:13px;font-weight:700;color:#3d5565;width:36%;vertical-align:top;">
            ${escapeHtml(label)}
          </td>
          <td style="padding:10px 14px;border-bottom:1px solid #eef2f4;font-size:14px;color:#1d2830;vertical-align:top;white-space:pre-line;">
            ${escapeHtml(val)}
          </td>
        </tr>`
    )
    .join("");
}

function renderEmailShell({ title, subtitle, intro, rows, ctaLabel, ctaUrl, footerNote }) {
  const ctaHtml =
    ctaLabel && ctaUrl
      ? `<div style="margin-top:24px;text-align:left;">
           <a href="${escapeHtml(ctaUrl)}" style="display:inline-block;background-color:#3d5565;color:#ffffff;text-decoration:none;font-size:14px;font-weight:700;padding:12px 22px;border-radius:6px;">
             ${escapeHtml(ctaLabel)}
           </a>
         </div>`
      : "";

  return `<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width,initial-scale=1" />
  <title>${escapeHtml(title)}</title>
</head>
<body style="margin:0;padding:0;background-color:#eef2f4;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif;color:#1d2830;">
  <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="background-color:#eef2f4;padding:28px 14px;">
    <tr>
      <td align="center">
        <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="max-width:600px;background-color:#ffffff;border-radius:12px;overflow:hidden;border:1px solid #d9e2e7;">
          <tr>
            <td style="background-color:#3d5565;padding:24px 28px;color:#ffffff;">
              <div style="font-size:12px;letter-spacing:0.08em;text-transform:uppercase;opacity:0.85;font-weight:700;">
                AccounTrust Services Inc.
              </div>
              <h1 style="margin:6px 0 0 0;font-size:22px;line-height:1.3;font-weight:700;color:#ffffff;">
                ${escapeHtml(title)}
              </h1>
              ${
                subtitle
                  ? `<p style="margin:6px 0 0 0;font-size:13px;color:#dbe4e9;">${escapeHtml(subtitle)}</p>`
                  : ""
              }
            </td>
          </tr>
          <tr>
            <td style="padding:26px 28px;">
              ${
                intro
                  ? `<p style="margin:0 0 20px 0;font-size:15px;line-height:1.6;color:#1d2830;">${escapeHtml(intro)}</p>`
                  : ""
              }
              <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="border-collapse:collapse;border:1px solid #eef2f4;border-radius:8px;overflow:hidden;">
                ${renderRows(rows)}
              </table>
              ${ctaHtml}
            </td>
          </tr>
          <tr>
            <td style="background-color:#f7f9fa;padding:16px 28px;border-top:1px solid #eef2f4;font-size:12px;line-height:1.5;color:#5a6b75;">
              ${escapeHtml(
                footerNote ||
                  "AccounTrust Services Inc. · Edmonton, Alberta · 780-652-6097 · www.accountrustsvcs.com"
              )}
            </td>
          </tr>
        </table>
      </td>
    </tr>
  </table>
</body>
</html>`;
}

export async function verifySmtp() {
  const tx = getTransporter();
  if (!tx) {
    throw new Error("SMTP is not configured (missing SMTP_HOST, SMTP_USER, or SMTP_PASS).");
  }
  await tx.verify();
  console.log("SMTP verification succeeded:", SMTP_HOST, SMTP_PORT, SMTP_USER);
}

export async function sendBookingEmails(booking) {
  const tx = getTransporter();
  if (!tx) {
    console.warn("[mailer] SMTP not configured; skipping booking emails for", booking.ref_code);
    return;
  }

  const staffRows = [
    ["Reference Code", booking.ref_code],
    ["Service", booking.service_name],
    ["Date", booking.date],
    ["Time (Edmonton)", `${booking.time_slot} (${booking.duration_min} min)`],
    ["Client Name", booking.client_name],
    ["Client Email", booking.client_email],
    ["Phone", booking.client_phone || "—"],
    ["Locale", booking.locale],
    ["Notes", booking.notes || "—"],
  ];

  const staffText = [
    `New Appointment Booking (${booking.ref_code})`,
    "",
    ...staffRows.map(([k, v]) => `${k}: ${v}`),
    "",
    `Manage in Admin Portal: ${ADMIN_URL}`,
  ].join("\n");

  const staffHtml = renderEmailShell({
    title: `New Appointment: ${booking.service_name}`,
    subtitle: `Reference ${booking.ref_code} · ${booking.date} at ${booking.time_slot}`,
    intro: "A new appointment has been booked on the AccounTrust website.",
    rows: staffRows,
    ctaLabel: "Open Admin Portal",
    ctaUrl: ADMIN_URL,
  });

  try {
    const info = await tx.sendMail({
      from: SMTP_FROM,
      to: NOTIFY_TO,
      replyTo: booking.client_email,
      subject: `[AccounTrust] New Booking ${booking.ref_code} — ${booking.service_name} (${booking.date} ${booking.time_slot})`,
      text: staffText,
      html: staffHtml,
    });
    console.log(`[mailer] Staff booking email sent (${booking.ref_code}): ${info.messageId}`);
  } catch (err) {
    console.error(`[mailer] Failed to send staff booking email (${booking.ref_code}):`, err);
  }

  // Client confirmation email (EN or FR based on locale)
  if (booking.client_email) {
    const isFr = booking.locale === "fr";
    const clientRows = isFr
      ? [
          ["Code de référence", booking.ref_code],
          ["Service", booking.service_name],
          ["Date", booking.date],
          ["Heure (Edmonton)", `${booking.time_slot} (${booking.duration_min} min)`],
          ["Notes", booking.notes || "—"],
        ]
      : [
          ["Reference Code", booking.ref_code],
          ["Service", booking.service_name],
          ["Date", booking.date],
          ["Time (Edmonton)", `${booking.time_slot} (${booking.duration_min} min)`],
          ["Notes", booking.notes || "—"],
        ];

    const clientTitle = isFr ? "Confirmation de rendez-vous" : "Appointment Confirmation";
    const clientIntro = isFr
      ? `Bonjour ${booking.client_name}, merci d’avoir réservé avec AccounTrust Services. Voici les détails de votre rendez-vous.`
      : `Hello ${booking.client_name}, thank you for booking with AccounTrust Services. Here are your appointment details.`;
    const clientFooter = isFr
      ? "Besoin de modifier ou d’annuler? Appelez-nous au 780-652-6097 ou répondez à dsaleh@accountrustsvcs.com."
      : "Need to reschedule or cancel? Call us at 780-652-6097 or email dsaleh@accountrustsvcs.com.";

    const clientText = [
      clientTitle,
      "",
      clientIntro,
      "",
      ...clientRows.map(([k, v]) => `${k}: ${v}`),
      "",
      clientFooter,
    ].join("\n");

    const clientHtml = renderEmailShell({
      title: clientTitle,
      subtitle: `${booking.ref_code} · ${booking.date} · ${booking.time_slot}`,
      intro: clientIntro,
      rows: clientRows,
      footerNote: clientFooter,
    });

    try {
      const info = await tx.sendMail({
        from: SMTP_FROM,
        to: booking.client_email,
        replyTo: "dsaleh@accountrustsvcs.com",
        subject: isFr
          ? `Confirmation de rendez-vous AccounTrust (${booking.ref_code})`
          : `AccounTrust Appointment Confirmation (${booking.ref_code})`,
        text: clientText,
        html: clientHtml,
      });
      console.log(`[mailer] Client confirmation email sent (${booking.ref_code}): ${info.messageId}`);
    } catch (err) {
      console.error(`[mailer] Failed to send client confirmation email (${booking.ref_code}):`, err);
    }
  }
}

export async function sendContactEmail(msg) {
  const tx = getTransporter();
  if (!tx) {
    console.warn("[mailer] SMTP not configured; skipping contact email.");
    return { sent: false };
  }

  const rows = [
    ["Name", msg.name],
    ["Email", msg.email],
    ["Phone", msg.phone || "—"],
    ["Topic / Service", msg.topic || "General"],
    ["Locale", msg.locale || "en"],
    ["Message", msg.message],
  ];

  const text = [
    "New Contact Form Message — AccounTrust Website",
    "",
    ...rows.map(([k, v]) => `${k}: ${v}`),
    "",
    `Admin Portal: ${ADMIN_URL}`,
  ].join("\n");

  const html = renderEmailShell({
    title: "New Website Contact Message",
    subtitle: `From ${msg.name} (${msg.email})`,
    intro: "Someone submitted the contact form on the AccounTrust website.",
    rows,
    ctaLabel: "Open Admin Portal",
    ctaUrl: ADMIN_URL,
  });

  const info = await tx.sendMail({
    from: SMTP_FROM,
    to: NOTIFY_TO,
    replyTo: msg.email,
    subject: `[AccounTrust Contact] ${msg.topic || "Enquiry"} — ${msg.name}`,
    text,
    html,
  });
  console.log(`[mailer] Staff contact email sent (id=${msg.id}): ${info.messageId}`);
  return { sent: true, messageId: info.messageId };
}
