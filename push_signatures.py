#!/usr/bin/env python3
"""Install the Nutrics signatures straight into people's Gmail, so nobody copies or pastes.

    python3 push_signatures.py amrit            # one person (always try yourself first)
    python3 push_signatures.py amrit pooja      # a few people
    python3 push_signatures.py hello sales      # the shared inboxes (their own mailboxes)
    python3 push_signatures.py all              # everyone in PEOPLE plus hello@ and sales@
    python3 push_signatures.py amrit --dry-run  # show what would change, write nothing
    python3 push_signatures.py --restore amrit  # put back the signature saved before the last push

Builds each signature with build_signatures.py (same template, same private phone numbers),
backs up the person's current Gmail signature to signature_backups/ (git-ignored), then sets the
new one on their primary address. Gmail on the web picks it up at once; the iPhone Mail app keeps
its own copy and the Gmail phone app uses a separate mobile signature, neither of which this reaches.

No key file. It runs as you: your gcloud login (gcloud auth application-default login) asks Google
to sign a short-lived token for the signature-push service account, which domain-wide delegation
lets act on nutrics.ca Gmail settings. One-time setup, done 2026-12-20:
  Google Cloud project "Company Signature" (company-signature-518403):
    service account signature-push, Gmail API + IAM Service Account Credentials API enabled,
    you hold Service Account Token Creator on that service account.
  admin.google.com -> Security -> API controls -> Domain-wide delegation:
    client 103072551877437686902, scopes gmail.settings.basic and gmail.settings.sharing.
"""

import argparse
import json
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime

import build_signatures as b

SERVICE_ACCOUNT = "signature-push@company-signature-518403.iam.gserviceaccount.com"
SCOPES = "https://www.googleapis.com/auth/gmail.settings.basic https://www.googleapis.com/auth/gmail.settings.sharing"
DOMAIN = "nutrics.ca"
BACKUPS = b.HERE / "signature_backups"


def call(method, url, token, body=None, form=False):
    data, headers = None, {}
    if token:
        headers["Authorization"] = "Bearer " + token
    if body is not None:
        if form:
            data = urllib.parse.urlencode(body).encode()
            headers["Content-Type"] = "application/x-www-form-urlencoded"
        else:
            data = json.dumps(body).encode()
            headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        raise SystemExit(f"{method} {url.split('?')[0]} failed ({e.code}): {e.read().decode(errors='replace')}")


def my_token():
    try:
        out = subprocess.run(["gcloud", "auth", "application-default", "print-access-token"],
                             capture_output=True, text=True, check=True)
    except FileNotFoundError:
        raise SystemExit("gcloud isn't installed: brew install --cask gcloud-cli")
    except subprocess.CalledProcessError as e:
        raise SystemExit("Not signed in to gcloud. Run: gcloud auth application-default login\n" + e.stderr)
    return out.stdout.strip()


def gmail_token(admin_token, mailbox):
    """A one-hour token to act on `mailbox`'s Gmail settings, signed by Google for the service account."""
    now = int(time.time())
    claims = dict(iss=SERVICE_ACCOUNT, sub=mailbox, scope=SCOPES,
                  aud="https://oauth2.googleapis.com/token", iat=now, exp=now + 3600)
    signed = call("POST", f"https://iamcredentials.googleapis.com/v1/projects/-/serviceAccounts/{SERVICE_ACCOUNT}:signJwt",
                  admin_token, {"payload": json.dumps(claims)})["signedJwt"]
    return call("POST", "https://oauth2.googleapis.com/token", None,
                {"grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer", "assertion": signed}, form=True)["access_token"]


def send_as_url(mailbox):
    q = urllib.parse.quote(mailbox)
    return f"https://gmail.googleapis.com/gmail/v1/users/{q}/settings/sendAs/{q}"


def targets():
    """slug -> (mailbox, signature HTML), built exactly as build_signatures.py builds the files."""
    out = {}
    for p in b.PEOPLE:
        out[p["slug"]] = (p.get("mailbox") or f"{p['slug']}@{DOMAIN}",
                          b.signature(p["name"], p["title"], p["phone"], p["email"],
                                      b.RAW + f"{p['slug']}_headshot_brand.png"))
    for box in b.SHARED:  # hello@: its own mailbox
        details = {k: v for k, v in box.items() if k != "slug"}
        out[box["slug"]] = (box["email"], b.signature(**details, photo=b.BADGE))
    out["sales"] = (b.SALES["email"], b.signature(**b.SALES, photo=b.BADGE))  # its own mailbox
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("who", nargs="+", help="people's slugs, hello, sales, or 'all'")
    ap.add_argument("--dry-run", action="store_true", help="back up and compare, but change nothing")
    ap.add_argument("--restore", action="store_true", help="put back each person's latest backup")
    args = ap.parse_args()

    every = targets()
    slugs = list(every) if args.who == ["all"] else args.who
    unknown = [s for s in slugs if s not in every]
    if unknown:
        raise SystemExit(f"Unknown: {', '.join(unknown)}. Choose from: {', '.join(every)} or all")

    admin = my_token()
    BACKUPS.mkdir(exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    for slug in slugs:
        mailbox, built = every[slug]
        token = gmail_token(admin, mailbox)
        current = call("GET", send_as_url(mailbox), token).get("signature", "")

        if args.restore:
            saved = sorted(BACKUPS.glob(f"{slug}-*.html"))
            if not saved:
                print(f"{slug}: no backup to restore")
                continue
            new, what = saved[-1].read_text(), f"restored {saved[-1].name}"
        else:
            new, what = built, "new signature set"

        (BACKUPS / f"{slug}-{stamp}{'-before-restore' if args.restore else ''}.html").write_text(current)
        if current == new:
            print(f"{slug} <{mailbox}>: already up to date")
        elif args.dry_run:
            print(f"{slug} <{mailbox}>: would change ({len(current)} -> {len(new)} chars); backup saved")
        else:
            call("PATCH", send_as_url(mailbox), token, {"signature": new})
            print(f"{slug} <{mailbox}>: {what}; old one saved in signature_backups/")


if __name__ == "__main__":
    main()
