#!/usr/bin/env python3
"""Build the Nutrics email signatures from one template (brand guide: Dec 2026).

    python3 build_signatures.py

Writes, next to this script:
  <person>_signature.html               raw HTML (for Spark and other clients that take HTML)
  <person>_gmail_signature_setup.html   page to send the person: Copy button + Gmail/iPhone steps
  hello_signature.html (+ setup page)   shared inboxes listed in SHARED, e.g. hello@nutrics.ca
  sales_signature.html                  shared sales-inbox signature
  sales_gmail_signature_setup.html      fill-in page for anyone on the sales team

Images load from this repo's raw GitHub URLs, so push new images before sending a page.
Gmail drops border-radius, so headshots are pre-cut circles with the orange ring
(<person>_headshot_brand.png, 128px, made from the untouched <person>_photo.jpg).
Signatures pasted before the Dec 2026 rebrand point at older image names
(<person>_headshot.jpg, <person>_headshot_round.png, white_logo_color_background_Lite.jpg);
those files now hold new-brand images, so old signatures show the new logo and photos.
Their text colours only change when the person re-pastes from a new setup page.

Signatures built with private phone numbers are git-ignored (see .gitignore).
Gmail can't load web fonts either: the name uses Georgia, the closest common serif to
DM Serif Display, so the preview matches what recipients see.
"""

import html
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = "https://raw.githubusercontent.com/amrit-moomie/nutrics-public-files/main/"

NAVY = "#234054"
ORANGE = "#de6f0c"
CREAM = "#f1ebde"
SERIF = "Georgia,'Times New Roman',serif"
SANS = "'Source Sans Pro','Source Sans 3','Segoe UI',Helvetica,Arial,sans-serif"
# Logos are 288x60 canvases shown at 144x30. Already-pasted signatures point at these exact
# names, so replace a file in place (same size) only when every signature using it should change.
LOGO = RAW + "nutrics_logo_wordmark.png"     # icon + wordmark: the company logo on every signature
LOGO_WORD = RAW + "nutrics_wordmark_only.png"  # wordmark without the icon: hello@ only (badge already shows it)
LOGO_FULL = RAW + "nutrics_logo_full.png"    # icon + wordmark, for the setup pages' header
BADGE = RAW + "nutrics_logomark_badge.png"  # secondary logo in the orange ring, for inboxes without a person
# Social icons: navy circles, 72px canvases shown at 18px, on the website line of every signature.
# Links go through short links on our site (nginx in nutrics-website/scripts/deploy.sh), never
# straight to the profiles: a handle change is then a website deploy, not everyone re-pasting.
INSTAGRAM = "https://www.nutrics.ca/instagram"
FACEBOOK = "https://www.nutrics.ca/facebook"
ICON_IG = RAW + "nutrics_ig.png"
ICON_FB = RAW + "nutrics_fb.png"

PEOPLE = [
    # slug, name, title, phone, email. Leave phone/email empty to drop the row.
    # Personal phone numbers never go in this public repo: put them in people.private.json
    # (git-ignored), e.g. {"amrit": {"phone": "..."}}, and the files built from them stay local.
    dict(slug="amrit", name="Amrit Singh", title="Founder, Nutrics", phone="", email=""),
    dict(slug="jugal", name="Jugal Mehta", title="COO, Nutrics", phone="", email=""),
    dict(slug="pooja", name="Pooja Mansukhani", title="Nutrition Lead, Nutrics", phone="", email="pooja@nutrics.ca"),
    dict(slug="bethany", name="Bethany Santos", title="Brand Ambassador, Nutrics", phone="", email="bethany@nutrics.ca"),
]
PRIVATE = HERE / "people.private.json"
if PRIVATE.exists():
    overrides = json.loads(PRIVATE.read_text())
    for person in PEOPLE:
        person.update(overrides.get(person["slug"], {}))
SALES = dict(name="Nutrics Sales Team", title="", phone="", email="sales@nutrics.ca")
# Shared inboxes: the logo badge in the photo spot, fixed details, a setup page with a Copy button.
SHARED = [
    dict(slug="hello", name="Nutrics Team", title="", phone="", email="hello@nutrics.ca", logo=LOGO_WORD),
]


# ── Signature pieces. Tokens ({name} ...) are filled by Python, and by the sales page's JS. ──
SHELL = (
    f'<table role="presentation" cellpadding="0" cellspacing="0" border="0" style="border-collapse:collapse; font-family:{SANS}; max-width:520px;"><tbody><tr>'
    '{photo}'
    f'<td valign="middle" style="padding-right:16px; border-right:2px solid {ORANGE};">'
    '<table role="presentation" cellpadding="0" cellspacing="0" border="0"><tbody>'
    f'<tr><td style="padding-bottom:{{name_gap}};"><span style="font-family:{SERIF}; font-size:19px; font-weight:400; color:{NAVY}; letter-spacing:0.1px;">{{name}}</span></td></tr>'
    '{title}{phone}{email}'
    f'<tr><td style="font-size:13px; line-height:1.5;"><a href="https://www.nutrics.ca" style="color:{ORANGE}; text-decoration:none; font-weight:700; vertical-align:middle;">www.nutrics.ca</a>'
    f'<a href="{INSTAGRAM}" style="text-decoration:none; margin-left:10px;"><img src="{ICON_IG}" alt="Instagram" width="18" height="18" style="display:inline-block; width:18px; height:18px; border:none; vertical-align:middle;"></a>'
    f'<a href="{FACEBOOK}" style="text-decoration:none; margin-left:6px;"><img src="{ICON_FB}" alt="Facebook" width="18" height="18" style="display:inline-block; width:18px; height:18px; border:none; vertical-align:middle;"></a></td></tr>'
    '</tbody></table></td>'
    '<td valign="middle" style="padding-left:16px;"><img src="{logo}" alt="Nutrics" width="144" height="30" style="display:block; width:144px; height:30px; border:none;"></td>'
    '</tr></tbody></table>'
)
PHOTO = '<td valign="middle" style="padding-right:14px;"><img src="{src}" alt="{alt}" width="64" height="64" style="display:block; width:64px; height:64px; border:none;"></td>'
TITLE = f'<tr><td style="padding-bottom:10px;"><span style="font-size:12px; font-weight:700; color:{ORANGE}; letter-spacing:0.6px;">{{title}}</span></td></tr>'
CONTACT = f'<tr><td style="padding-bottom:3px; font-size:13px; color:{NAVY}; line-height:1.5;"><a href="{{href}}" style="color:{NAVY}; text-decoration:none;">{{text}}</a></td></tr>'


def tel(phone):
    digits = "".join(c for c in phone if c.isdigit())
    return "tel:+1" + digits if len(digits) == 10 else "tel:+" + digits


def signature(name, title="", phone="", email="", photo="", logo=LOGO):
    e = html.escape
    return SHELL.format(
        logo=logo,
        photo=PHOTO.format(src=photo, alt=e(name)) if photo else "",
        name=e(name),
        name_gap="2px" if title else "10px",
        title=TITLE.format(title=e(title.upper())) if title else "",
        phone=CONTACT.format(href=tel(phone), text=e(phone.replace("-", "‑"))) if phone else "",
        email=CONTACT.format(href="mailto:" + e(email), text=e(email)) if email else "",
    )


def raw_file(sig):
    return (
        '<div data-spark-custom-html="true">\n\n\n'
        '    <meta charset="UTF-8">\n    <meta name="viewport" content="width=device-width">\n'
        '    <title>Email Signature</title>\n\n\n    ' + sig + '\n\n</div>\n'
    )


# ── Setup page ──────────────────────────────────────────────────────────────────────────
CSS = f"""
  :root {{ --navy:{NAVY}; --orange:{ORANGE}; --cream:{CREAM}; --ink2:#3c4f60; --muted:#5f6b74; --card:#ffffff; --line:#e2d9c6; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; background:var(--cream); color:var(--navy); font-family:'Source Sans 3','Segoe UI',Helvetica,Arial,sans-serif; font-size:17px; line-height:1.55; }}
  main {{ max-width:720px; margin:0 auto; padding:40px 16px 64px; }}
  .brand {{ display:block; width:144px; height:auto; margin-bottom:28px; }}
  h1 {{ font-family:'DM Serif Display',Georgia,serif; font-weight:400; font-size:34px; line-height:1.15; margin:0 0 8px; }}
  h2 {{ font-family:'DM Serif Display',Georgia,serif; font-weight:400; font-size:22px; margin:0 0 14px; }}
  .sub {{ color:var(--muted); margin:0 0 28px; }}
  .card {{ background:var(--card); border:1px solid var(--line); border-radius:12px; padding:24px; margin-bottom:24px; }}
  .label {{ font-size:13px; font-weight:700; letter-spacing:.08em; text-transform:uppercase; color:var(--orange); margin:0 0 14px; }}
  .fields {{ display:grid; grid-template-columns:1fr 1fr; gap:14px 16px; }}
  .fields label {{ display:block; font-size:15px; font-weight:600; color:var(--ink2); }}
  .fields input {{ display:block; width:100%; margin-top:6px; font:inherit; font-weight:400; color:var(--navy); padding:10px 12px; border:1px solid var(--line); border-radius:8px; background:#fff; }}
  .fields input:focus {{ outline:2px solid var(--orange); outline-offset:-1px; }}
  .hint {{ font-weight:400; color:var(--muted); }}
  #signature {{ padding:12px 0; overflow-x:auto; }}
  button {{ font:inherit; font-weight:700; background:var(--navy); color:#fff; border:0; border-radius:8px; padding:12px 22px; cursor:pointer; margin-top:16px; }}
  button:hover {{ background:#1a3244; }}
  #status {{ margin-left:12px; color:#1f6b3a; font-weight:600; }}
  ol {{ padding-left:22px; margin:0; }}
  ol li {{ margin-bottom:12px; }}
  b {{ color:var(--navy); }}
  .tip {{ border-left:3px solid var(--orange); padding:4px 0 4px 14px; color:var(--ink2); margin:0 0 12px; }}
  @media (max-width:560px) {{ .fields {{ grid-template-columns:1fr; }} h1 {{ font-size:28px; }} }}
"""

COPY_JS = """
  const sig = document.getElementById('signature');
  const status = document.getElementById('status');
  document.getElementById('copyBtn').addEventListener('click', async () => {
    try {
      await navigator.clipboard.write([new ClipboardItem({
        'text/html': new Blob([sig.innerHTML], { type: 'text/html' }),
        'text/plain': new Blob([sig.innerText], { type: 'text/plain' })
      })]);
      status.textContent = 'Copied! Now paste it into Gmail.';
    } catch (e) {
      const range = document.createRange();
      range.selectNodeContents(sig);
      const sel = window.getSelection();
      sel.removeAllRanges();
      sel.addRange(range);
      let ok = false;
      try { ok = document.execCommand('copy'); } catch (_) {}
      sel.removeAllRanges();
      status.textContent = ok ? 'Copied! Now paste it into Gmail.' : 'Select the signature and press Cmd/Ctrl + C.';
    }
  });
"""


def steps(first, has_photo):
    shows = "Your photo, name and the Nutrics logo should appear." if has_photo else "Your name and the Nutrics logo should appear."
    pics = "photo, colours and logo" if has_photo else "colours and logo"
    n = first
    return f"""
  <div class="card">
    <p class="label">Step {n} · Paste it into Gmail (on a computer)</p>
    <ol>
      <li>Open <b>Gmail</b> in Chrome and sign in to your <b>nutrics.ca</b> account.</li>
      <li>Click the <b>gear icon</b> (top right), then <b>See all settings</b>.</li>
      <li>Stay on the <b>General</b> tab and scroll down to <b>Signature</b>.</li>
      <li>If you already have a Nutrics signature, click it and delete everything in the box. Otherwise click <b>+ Create new</b>, name it <b>Nutrics</b>, and click <b>Create</b>.</li>
      <li>Click inside the big signature box and press <b>Cmd + V</b> (Mac) or <b>Ctrl + V</b> (Windows). {shows}</li>
      <li>Under <b>Signature defaults</b>, set both <b>For new emails use</b> and <b>On reply/forward use</b> to <b>Nutrics</b>.</li>
      <li>Scroll to the very bottom of the page and click <b>Save Changes</b>.</li>
    </ol>
  </div>

  <div class="card">
    <p class="label">Using the iPhone Mail app too?</p>
    <p class="tip">Do Step {n} on a computer first. Then you can copy the signature from an email on your iPhone.</p>
    <ol>
      <li>On your computer, send any email from Gmail to yourself. Your new signature is added automatically.</li>
      <li>On your iPhone, open that email in the <b>Mail</b> app. Press and hold on your name, then drag the blue handles so the whole signature is selected, up to the logo. Tap <b>Copy</b>.</li>
      <li>Open <b>Settings → Apps → Mail → Signature</b>. On older iPhones it's <b>Settings → Mail → Signature</b>.</li>
      <li>If you have more than one email account, tap <b>Per Account</b> and use the box under your nutrics.ca account.</li>
      <li>Delete what's there, then tap in the box and choose <b>Paste</b>.</li>
      <li>If it pastes as plain text, <b>shake your iPhone straight away</b> and tap <b>Undo</b>. The {pics} come back.</li>
      <li>Go back. The signature saves automatically. Send yourself a test email to check it.</li>
    </ol>
    <p class="sub" style="margin:12px 0 0;">This is for Apple's Mail app. The Gmail app on iPhone only allows a plain-text signature.</p>
  </div>

  <div class="card">
    <h2>If something looks wrong</h2>
    <p class="tip"><b>Only text pasted, no images:</b> use Chrome, and paste with a plain Cmd/Ctrl + V. Don't use "Paste and match style" or "Paste as plain text".</p>
    <p class="tip"><b>Images show as broken boxes:</b> delete the signature, click Copy again on this page and paste again. The images load from the internet, so you need to be online.</p>
    <p class="tip"><b>Extra empty line above the signature:</b> click at the start of the box and press Delete once before saving.</p>
    <p class="tip" style="margin:0;"><b>Gmail phone app:</b> the app doesn't show this signature for emails sent from your phone. That's a Gmail limit. Use the iPhone Mail app steps above if you want it on your phone.</p>
  </div>"""


def page(title, heading, intro, body, script):
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=DM+Serif+Display&family=Source+Sans+3:wght@400;600;700&display=swap" rel="stylesheet">
<style>{CSS}</style>
</head>
<body>
<main>
  <img class="brand" src="{LOGO_FULL}" alt="Nutrics" width="144" height="30">
  <h1>{heading}</h1>
  <p class="sub">{intro}</p>
{body}
</main>
<script>{script}</script>
</body>
</html>
"""


COPY_CARD = """
  <div class="card">
    <p class="label">Step {n} · Copy your signature</p>
    <div id="signature">{sig}</div>
    <button id="copyBtn" type="button">Copy signature</button><span id="status" role="status"></span>
    <p class="sub" style="margin:14px 0 0;">If the button doesn't work, drag your mouse across the whole signature above to select it, then press <b>Cmd + C</b> (Mac) or <b>Ctrl + C</b> (Windows).</p>
  </div>"""


def person_page(sig, has_photo=True):
    body = COPY_CARD.format(n=1, sig=sig) + steps(2, has_photo=has_photo)
    return page("Gmail Signature Setup", "Your Nutrics email signature",
                "Copy it below, then paste it into Gmail. It takes about two minutes.", body, COPY_JS)


def sales_page():
    pieces = dict(shell=SHELL, photo=PHOTO, title=TITLE, contact=CONTACT, badge=BADGE, logo=LOGO)
    defaults = {k: html.escape(v) for k, v in SALES.items()}
    fields = f"""
  <div class="card">
    <p class="label">Step 1 · Your details</p>
    <div class="fields">
      <label>Name<input id="f-name" type="text" value="{defaults['name']}" autocomplete="name"></label>
      <label>Title <span class="hint">(optional)</span><input id="f-title" type="text" value="{defaults['title']}" placeholder="Account Executive"></label>
      <label>Email<input id="f-email" type="email" value="{defaults['email']}" autocomplete="email"></label>
      <label>Phone <span class="hint">(optional)</span><input id="f-phone" type="tel" value="{defaults['phone']}" placeholder="647-000-0000" autocomplete="tel"></label>
    </div>
  </div>"""
    body = fields + COPY_CARD.format(n=2, sig="") + steps(3, has_photo=False)
    script = """
  const T = """ + json.dumps(pieces) + """;
  const field = id => document.getElementById(id).value.trim();
  const esc = s => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  const fill = (tpl, vals) => tpl.replace(/\\{(\\w+)\\}/g, (m, k) => (k in vals ? vals[k] : m));
  function render() {
    const name = field('f-name') || 'Your Name';
    const title = field('f-title');
    const email = field('f-email');
    const phone = field('f-phone');
    const digits = phone.replace(/\\D/g, '');
    const tel = 'tel:' + (digits.length === 10 ? '+1' + digits : '+' + digits);
    document.getElementById('signature').innerHTML = fill(T.shell, {
      logo: T.logo,
      photo: fill(T.photo, { src: T.badge, alt: esc(name) }),
      name: esc(name),
      name_gap: title ? '2px' : '10px',
      title: title ? fill(T.title, { title: esc(title.toUpperCase()) }) : '',
      phone: phone ? fill(T.contact, { href: tel, text: esc(phone) }) : '',
      email: email ? fill(T.contact, { href: 'mailto:' + esc(email), text: esc(email) }) : '',
    });
    document.getElementById('status').textContent = '';
  }
  document.querySelectorAll('.fields input').forEach(el => el.addEventListener('input', render));
  render();
""" + COPY_JS
    return page("Sales Signature Setup", "Nutrics sales email signature",
                "Fill in your details, copy the signature, then paste it into Gmail. It takes about two minutes.",
                body, script)


def main():
    for p in PEOPLE:
        sig = signature(p["name"], p["title"], p["phone"], p["email"], RAW + f"{p['slug']}_headshot_brand.png")
        (HERE / f"{p['slug']}_signature.html").write_text(raw_file(sig))
        (HERE / f"{p['slug']}_gmail_signature_setup.html").write_text(person_page(sig))
        print("wrote", p["slug"])
    for box in SHARED:
        details = {k: v for k, v in box.items() if k != "slug"}
        sig = signature(**details, photo=BADGE)
        (HERE / f"{box['slug']}_signature.html").write_text(raw_file(sig))
        (HERE / f"{box['slug']}_gmail_signature_setup.html").write_text(person_page(sig, has_photo=False))
        print("wrote", box["slug"])
    (HERE / "sales_signature.html").write_text(raw_file(signature(**SALES, photo=BADGE)))
    (HERE / "sales_gmail_signature_setup.html").write_text(sales_page())
    print("wrote sales")


if __name__ == "__main__":
    main()
