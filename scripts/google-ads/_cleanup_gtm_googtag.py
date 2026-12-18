"""Remove broken googtag (dest_aw already covers AW), publish clean workspace."""
from __future__ import annotations

import sys

from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from _finish_gtm import find_container, list_tags, load_creds, publish


def main() -> None:
    creds = load_creds()
    svc = build("tagmanager", "v2", credentials=creds, cache_discovery=False)
    _pid, wsp = find_container(svc)
    tags = list_tags(svc, wsp)
    deleted = False
    for t in tags:
        print(f"{t.get('tagId')} {t.get('name')} type={t.get('type')}")
        if t.get("type") == "googtag" or t.get("name") == "Google Tag - AW-18628144875":
            print(f"DELETING {t['path']}")
            svc.accounts().containers().workspaces().tags().delete(path=t["path"]).execute()
            deleted = True
            print("deleted")

    tags = list_tags(svc, wsp)
    print("Remaining tags:")
    for t in tags:
        params = {p["key"]: p.get("value") for p in t.get("parameter", [])}
        print(f"  {t.get('tagId')} {t.get('name')} type={t.get('type')} {params}")

    # Always publish after cleanup so live matches workspace (even if only delete)
    if deleted:
        result = publish(svc, wsp)
        cv = result.get("containerVersion") or {}
        print(
            f"PUBLISHED OK name={cv.get('name')} id={cv.get('containerVersionId')}"
        )
    else:
        # Still dump live
        parts = wsp.split("/")
        live = (
            svc.accounts()
            .containers()
            .versions()
            .live(parent=f"accounts/{parts[1]}/containers/{parts[3]}")
            .execute()
        )
        print(
            f"Live version name={live.get('name')} id={live.get('containerVersionId')}"
        )
        for t in live.get("tag", []) or []:
            print(f"  live: {t.get('name')} type={t.get('type')}")


if __name__ == "__main__":
    try:
        main()
    except HttpError as exc:
        print(f"HttpError: {exc}", file=sys.stderr)
        sys.exit(1)
    except Exception as exc:  # noqa: BLE001
        print(f"Failed: {exc}", file=sys.stderr)
        sys.exit(1)
