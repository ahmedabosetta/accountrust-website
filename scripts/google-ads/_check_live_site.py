"""Fetch live AccounTrust pages and check GTM snippet presence."""
from __future__ import annotations

import ssl
import urllib.request

URLS = [
    "https://www.accountrustsvcs.com/en/",
    "https://www.accountrustsvcs.com/en/contact/",
    "https://www.accountrustsvcs.com/en/book/",
]
KEYS = [
    "GTM-THSDDCQN",
    "GTM-NKKTVPJ8",
    "googletagmanager",
    "dataLayer",
    "AW-18628144875",
]


def main() -> None:
    ctx = ssl.create_default_context()
    # Local Python CA store may be stale; still report cert errors but retry insecure
    for url in URLS:
        req = urllib.request.Request(url, headers={"User-Agent": "AccounTrustAudit/1.0"})
        try:
            with urllib.request.urlopen(req, timeout=30, context=ctx) as r:
                html = r.read().decode("utf-8", "replace")
                status = r.status
                cert_note = "ssl=ok"
        except Exception as exc:  # noqa: BLE001
            insecure = ssl._create_unverified_context()
            try:
                with urllib.request.urlopen(req, timeout=30, context=insecure) as r:
                    html = r.read().decode("utf-8", "replace")
                    status = r.status
                    cert_note = f"ssl=FAILED({exc})"
            except Exception as exc2:  # noqa: BLE001
                print(f"{url} FETCH FAILED: {exc2}")
                continue
        print(f"{url} status={status} len={len(html)} {cert_note}")
        for k in KEYS:
            print(f"  {k} -> {html.count(k)}")


if __name__ == "__main__":
    main()
