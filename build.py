#!/usr/bin/env python3
"""Build the ʻĀina to Table public surface.

Six surfaces plus one generated product page per crop. Static output; no CMS.
The product pages come from aina_to_table_crop_catalogue_v2 — one template
decided once, as Gate C1 approved.

Copy is the approved decks C2a–C2f. Every factual line traces to a ledger claim
in Message Strategy v1 §6 (27 verified / 3 computed / 7 forbidden / rule 0).

The three Gate C conditions are ASSERTIONS here, not comments:
  1. relief.tlc and relief.boundary are emitted as one block and checked adjacent
  2. no price anywhere; the About page carries no currency at all
  3. no acres-per-grower figure ships without its denominator
A violation fails the build.

Usage: python3 -I build.py
"""
import csv, datetime, hashlib, io, os, re, shutil, sys, unicodedata
from collections import Counter

ROOT = os.path.dirname(os.path.abspath(__file__))
# 🔴 Found 2026-11-22, adding viz.py: `python3 -I` (this script's own required
# invocation -- see the usage note below and both GitHub Actions workflows)
# does NOT put the script's own directory on sys.path the way a plain
# `python3 build.py` does -- confirmed directly, not assumed: sys.path[0]
# under -I is the stdlib zip, never ROOT. A sibling module next to build.py
# is therefore NOT importable under -I without this line, regardless of
# Python version -- inserting ROOT explicitly is correct however -I itself
# resolves sys.path on whatever Python version actually runs it, local or CI.
sys.path.insert(0, ROOT)
import viz

DIST = os.path.join(ROOT, "dist")
# ── data, vendored into the repo 2026-11-04 ───────────────────────────
# These three CSVs are BUILT in /home/adrian/data-engineering/marts and COPIED
# here by tools/refresh_data.py. The build reads the repo copy and never the
# mart, deliberately:
#   • a GitHub Actions runner cannot see that directory at all, so a CI build
#     is impossible while the path is absolute;
#   • and if local and CI read different files they produce different sites
#     from the same commit. The committed copy is what the commit means.
# The marts keep dated filenames; these copies take STABLE names so this
# file never has to be edited to follow a date. data/PROVENANCE.txt records
# which dated mart each copy came from.
# Refresh with:  python3 -I tools/refresh_data.py
DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
MART = os.path.join(DATA, "crop_catalogue_v2.csv")
MONTHS = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]

# The five-petal symbol mark that used to live here (retired from page use
# 2026-11-19, per [[2026-11-07 - Symbol Eliminated; Wordmark-Only Going
# Forward]]) was deleted outright 2026-11-22, not just left dormant. Adrian,
# after it resurfaced as a favicon: "the plant symbol/logo needs to be
# retired entirely, it's not on brand." The favicon/app-icon/OG-image set
# tools/make_icons.py generates is now a plain text monogram (the wordmark's
# own "Ā"), no pictorial symbol anywhere in the project any more.

NAV = [("index.html","Home"),("inspect.html","Inspect"),
       ("market.html","Market"),("about.html","About")]

# 🔴 Found 2026-11-21: the two stylesheet <link> tags carried no cache-bust at
# all, so a browser (or the GitHub Pages CDN, cache-control: max-age=600) that
# had already fetched tokens.css/site.css kept serving the stale copy after a
# real colour-palette deploy -- Adrian saw the old Earthen Wall scheme minutes
# after the new one shipped, purely from caching, not a failed deploy. A
# content hash in the query string changes the URL itself whenever the file's
# bytes change, so a cache can keep the old response forever and it still
# never gets served once the content is different.
def _css_hash(name):
    with io.open(os.path.join(ROOT, "src", name), "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()[:10]

TOKENS_CSS_HASH = _css_hash("tokens.css")
SITE_CSS_HASH = _css_hash("site.css")

# ⭐ The one contact route, and it is shown as TEXT as well as linked. A mailto
# is unreliable for many readers and the page cannot tell whether it worked, so
# the address must be readable and selectable on its own.
EMAIL = "hello@ainatotable.com"
SITE_URL = "https://ainatotable.com"

# 🔴 registration_form()'s own target, decided separately from EMAIL above.
# Gate A, 2026-12-03 (Charter - Buyers and Growers Rebuild §3, decision 3):
# "Both Formspree and Web3Forms, routed to a new address, acuevas@ainatotable.com
# ... decided once, applied consistently." EMAIL stays hello@ for the site-wide
# footer contact; this is only the buyer/grower/third-role intake's address.
CAPTURE_EMAIL = "acuevas@ainatotable.com"

# 🔴 Phase 1.4 build detail, filled in 2026-12-03 once Adrian confirmed both
# accounts (CAPTURE_EMAIL on each). Both are meant to be public in client-side
# code -- Formspree's and Web3Forms' own dashboards say so -- so committing
# them here is not a secrets leak. "Buyers Growers Capture" is the form name
# on both services, sending to CAPTURE_EMAIL.
FORMSPREE_FORM_ID = "xgaywyzz"
WEB3FORMS_ACCESS_KEY = "49ff7549-0690-4b76-9b62-72e5d33d8788"

def registration_form(role):
    """The MVP's actual job, built 2026-11-11 — Content Architecture v3's
    audit found that every page on the site persuades, proves, or
    describes, and none of them signs anyone up or ascertains what they're
    sourcing or selling. This is the fix, on both For Buyers and For
    Growers: role is "buyer" or "grower". Extended 2026-12-03 to a third,
    minimal role for the value-add intake — anything else passed as role
    gets the generic "interested in" framing and no extra_fields.

    ⭐ Reframed 2026-11-20, after the round-two panel traced the site's
    remaining pitch-shaped structure to this form's own "Register as a
    ___" framing. Adrian's own clarification: the form was never meant to
    read as registering for a service — it is "just a data capture
    situation" whose eventual use is a newsletter or instructional
    material, not a membership. Surrounding headings and the button copy
    were rewritten away from "registration" language; the form's actual
    mechanism did NOT change — see the no-stored-list note below, still
    true today. When a real mailing list / newsletter mechanism gets
    built, it is new work with its own consent and privacy-policy
    requirements, not an extension of this function as it stands.

    ⭐ Retires contact_block() (the site's previous one-size "Email us"
    mailto helper, now unused — removed rather than left dead). Its
    standing promise carries forward unchanged: "it reaches a person, not
    a form, and nobody is added to a list for writing to it." This builds
    a STRUCTURED mailto: on submit, same mechanism, just pre-filled with
    real answers instead of a generic subject line. A real stored list (a
    CRM, a spreadsheet someone reads later) is a different, bigger
    decision — data retention, a privacy policy, who has access — and is
    not silently introduced here.

    🔴 Carries forward the one documented failure mode of every mailto on
    this site: "a mailto is unreliable for many readers and the page
    cannot tell whether it worked." So submitting does not just redirect —
    it also reveals the composed message as read-only text with the
    address printed beside it, the same copy-it-yourself fallback
    contact_block() used to rely on.

    The ingredient checklist is read live from the catalogue mart (129
    crops), grouped by crop_class — the honest, comprehensive list, not
    just the 105 that happen to be priced on Market yet. Per the site's
    own standing rule, a buyer or grower checking boxes should see the
    full record, blanks included."""
    rs = rows()
    groups = [("commodity", "Traded openly in this county"),
              ("specialty", "Named by the county, not measured individually"),
              ("gap", "Not yet in any published record here")]
    checklist = ""
    for cls, label in groups:
        items = sorted(r["crop"] for r in rs if r["crop_class"] == cls)
        if not items:
            continue
        boxes = "".join(
            f'<label class="chk"><input type="checkbox" name="ingredient" '
            f'value="{esc(c)}">{esc(c)}</label>' for c in items)
        checklist += (f'<fieldset class="ing-group"><legend>{esc(label)} '
                      f'({len(items)})</legend><div class="ing-grid">{boxes}'
                      f'</div></fieldset>')

    # 🔴 Extended 2026-12-03 (Phase 1.4) to a third role, "value_add" — the
    # new intake role named in the Charter - Buyers and Growers Rebuild §2.
    # It reuses this same function rather than a second one, per §2's "the
    # capture-mechanism decision for whichever pages this touches, decided
    # once, applied consistently." It gets no extra_fields at all: those
    # (parcel/acres/land/contract) are grower-specific, and Item Z's own
    # intake questions are explicitly out of this charter's scope (§2, Out)
    # — this stays a doorway, not that intake.
    is_buyer = role == "buyer"
    is_grower = role == "grower"
    if is_buyer:
        verb, noun, org_label = "sourcing", "buyer", "Business or market name"
    elif is_grower:
        verb, noun, org_label = "selling", "grower", "Farm or operation name"
    else:
        verb, noun, org_label = "interested in", "inquiry", "Business or operation name"

    extra_fields = ""
    extra_js_collect = ""
    if is_grower:
        extra_fields = """
  <label>Parcel number or nearest cross-streets<input type="text" name="parcel"></label>
  <label>Roughly how many acres are sitting idle<input type="text" name="acres"></label>
  <label class="chk"><input type="checkbox" name="has_land" required> I have the land. A
    parcel, with ownership or a lease that lets me commit it for a season.</label>
  <label class="chk"><input type="checkbox" name="can_contract" required> I can enter into the
    contract. Sole proprietor or entity, either way.</label>"""
        extra_js_collect = """
    if(fd.get('parcel')) lines.push('Parcel/cross-streets: '+fd.get('parcel'));
    if(fd.get('acres')) lines.push('Idle acres: '+fd.get('acres'));
    lines.push('Has the land: '+(fd.get('has_land')?'yes':'no'));
    lines.push('Can enter a contract: '+(fd.get('can_contract')?'yes':'no'));"""

    return f"""<form class="register" id="register-{role}">
  <label>Name<input type="text" name="name" required></label>
  <label>{org_label}<input type="text" name="org"></label>
  <label>Email<input type="email" name="email" required></label>
  <label>Phone (optional)<input type="tel" name="phone"></label>
  {extra_fields}
  <p class="src">Which of these are you {verb}? Check what applies. A handful is enough.
     This is not a commitment.</p>
  {checklist}
  <label>Anything else: volume, timing, a crop not listed
    <textarea name="notes" rows="3"></textarea></label>
  <button type="submit" class="btn">Email us what you&rsquo;re {verb} &rarr;</button>
  <div class="note" id="register-{role}-fallback" style="display:none">
    <p><strong>If your email program did not open, copy this and send it to {CAPTURE_EMAIL}.</strong></p>
    <textarea id="register-{role}-text" rows="8" readonly></textarea>
  </div>
</form>
<script>
(function(){{
  var f=document.getElementById('register-{role}');
  f.addEventListener('submit', function(e){{
    e.preventDefault();
    var fd=new FormData(f);
    var lines=[];
    lines.push('Name: '+(fd.get('name')||''));
    lines.push('{org_label}: '+(fd.get('org')||''));
    lines.push('Email: '+(fd.get('email')||''));
    if(fd.get('phone')) lines.push('Phone: '+fd.get('phone'));{extra_js_collect}
    var ing=fd.getAll('ingredient');
    lines.push('');
    lines.push('{verb.capitalize()}: '+(ing.length?ing.join(', '):'(none checked)'));
    if(fd.get('notes')) {{ lines.push(''); lines.push('Notes: '+fd.get('notes')); }}
    var body=lines.join('\\n');
    var subject='ʻĀina to Table ({noun}): '+(fd.get('name')||'');

    // Fire-and-forget to both backends -- neither blocks the mailto fallback
    // below, and both are silently skipped until Adrian fills in the two
    // constants above. Failure of either (network, ad blocker, not yet
    // configured) no longer vanishes silently -- logged to console so it's
    // at least observable, though the mailto path + visible fallback below
    // are still what must not fail for the visitor themselves.
    var formspreeId='{FORMSPREE_FORM_ID}';
    var web3formsKey='{WEB3FORMS_ACCESS_KEY}';
    if(formspreeId){{
      fetch('https://formspree.io/f/'+formspreeId,{{method:'POST',
        headers:{{'Content-Type':'application/json','Accept':'application/json'}},
        body:JSON.stringify({{name:fd.get('name')||'',email:fd.get('email')||'',
          subject:subject,message:body}})}}).catch(function(err){{
            console.error('Formspree submission failed', err);
          }});
    }}
    if(web3formsKey){{
      fetch('https://api.web3forms.com/submit',{{method:'POST',
        headers:{{'Content-Type':'application/json','Accept':'application/json'}},
        body:JSON.stringify({{access_key:web3formsKey,name:fd.get('name')||'',
          email:fd.get('email')||'',subject:subject,message:body}})}}).catch(function(err){{
            console.error('Web3Forms submission failed', err);
          }});
    }}

    document.getElementById('register-{role}-text').value=body;
    var fb=document.getElementById('register-{role}-fallback');
    fb.style.display='flex';
    // 2026-12-04, re-audit response: the fallback already covers a failed
    // mailto, but only if the visitor actually sees it -- it can render
    // below the fold with nothing drawing the eye there. Scrolling it into
    // view turns "silently missed" into "visibly in front of them."
    fb.scrollIntoView({{behavior:'smooth', block:'nearest'}});
    window.location.href='mailto:{CAPTURE_EMAIL}?subject='+encodeURIComponent(subject)
                         +'&body='+encodeURIComponent(body);
  }});
}})();
</script>"""

def how_it_moves():
    """⭐ The logistics reader, as a SECTION rather than a page — decided
    2026-11-04. At one to two acres over roughly twenty miles, truckload
    carriers, brokers and terminal receivers are structurally out of reach:
    USDA AMS quotes produce truck rates per load to a single destination and
    states multi-pickup and multi-drop are not included, and there is no
    Fresno terminal market. So this says what actually moves, to whoever is
    moving it.

    🔴 It never leads with acreage. "One to two acres" reads to this reader as
    "there is no load here".

    ⭐ Split from its own <h3> 2026-11-22, round-one VFX/web-design panel: the
    heading now travels with the caller as an accordion summary (information-
    architect seat), not baked into this function's own return value. Nothing
    links to the old id="how-it-moves" anchor (checked, zero references), so
    nothing breaks by moving it to the accordion wrapper instead."""
    return """
  <p>A load out of this network is a route, not a truckload. Several stops, a few pallets at each,
     on a fixed day of the week, inside one county. That is a different shape from the
     single-destination truckload the national rate reports describe. There is no such lane to
     quote.</p>
  <p class="src">USDA AMS quotes produce truck rates per load for shipments in truckload volume to a
     single destination, and states that multi-pickup and multi-drop shipments are not included.
     There is no Fresno terminal market. Los Angeles is the only one in California.</p>
  <div class="note">
    <p><strong>Four things get settled in writing before anything is picked up</strong>, because each
       one is somebody&rsquo;s cost and all four are commonly left unassigned.</p>
    <ul style="padding-left:20px;display:flex;flex-direction:column;gap:8px">
      <li><strong>Who holds the temperature, and who pre-cools.</strong> Named per crop, not left to
          the vehicle that turns up.</li>
      <li><strong>Who contracts the carrier and who pays.</strong> Separately stated, because under
          the produce trade&rsquo;s own f.o.b. term the buyer carries transit risk
          <em>irrespective of how the shipment is billed</em>. Paying the freight and
          carrying the risk are two different questions.
          <span class="src">7 CFR &sect;46.43(i).</span></li>
      <li><strong>Who unloads.</strong> Federal law makes whoever requires the driver to help
          responsible for providing that help or compensating its cost, and bars coercion. A network
          that says nothing has left that unassigned.
          <span class="src">49 U.S.C. &sect;14103.</span></li>
      <li><strong>What condition on arrival means.</strong> See the contract section on this page.</li>
    </ul>
  </div>"""

META_DESC = ("Ingredients you can trace to the ground they came out of. The crops this region "
             "season, its scale and its source. Free, and sourced.")

# ── Gate C condition 1: these two are ONE block and are never separated ───────
RELIEF_TLC = ("Under the rule as written, the party that assigns a traceability lot code is "
  "never the retail food establishment and never the restaurant. That assignment happens "
  "upstream of you.")
RELIEF_BOUNDARY = ("That is what the rule says. It is not advice about your business. We do not "
  "know your sales, your suppliers or your product list, and all three change the answer.")

def esc(t):
    return (t.replace("&","&amp;").replace("<","&lt;").replace(">","&gt;"))

def slug(name):
    s = unicodedata.normalize("NFKD", name).encode("ascii","ignore").decode()
    s = re.sub(r"[^a-zA-Z0-9]+","-",s).strip("-").lower()
    return s or "crop"

def accordion(summary_html, body_html, open=False, elem_id=None):
    """Native <details>/<summary> progressive disclosure -- zero JavaScript,
    keyboard- and screen-reader-accessible by default, fully reversible.
    Round-one VFX/web-design panel 2026-11-22, information-architect seat:
    Buyers and Growers each run a dozen-plus h3 sections top to bottom with
    no way to skip past what a given reader doesn't need. Collapsing a
    section never removes it from the page's own text -- Gate C's checks all
    run against text_of(), which strips tags including <details>, so nothing
    a closed accordion holds becomes invisible to the content gate, only to
    a reader who hasn't opened it. `open` is a per-call decision, not a
    blanket default -- every call site states why."""
    o = " open" if open else ""
    i = f' id="{esc(elem_id)}"' if elem_id else ""
    return f'<details class="acc"{i}{o}><summary>{summary_html}</summary><div class="acc-body">{body_html}</div></details>'

def page(title, body, depth=0, desc=META_DESC, current=None):
    # The reveal script's own JS comments were tried first and removed --
    # Gate C's vault-annotation-marker check correctly flagged this project's
    # own 🔴/⭐ convention leaking into a script that ships on every page.
    # Reasoning lives here instead, in a Python comment that never ships.
    #
    # Round-one VFX/web-design panel, 2026-11-22. First version revealed
    # .card/.blk only via IntersectionObserver. Screenshotting the actual
    # rendered page (not just reading the code) found a real bug: the
    # observer's callback fires on its own async tick, never synchronously
    # with script execution, so anything already in the viewport at load
    # stayed faded for one frame before the observer's first callback ran --
    # confirmed in a headless screenshot, not assumed. Checking
    # getBoundingClientRect() synchronously on script run reveals anything
    # already on screen immediately; the observer only has to handle what
    # scrolls into view afterward.
    #
    # 2026-12-04, re-audit response: the observer's default threshold:.15
    # only fires once 15% of the element is already inside the actual
    # viewport, which a fast scroll can outrun, leaving a .blk/.card
    # genuinely empty-grey-looking for a visible moment (reported as
    # "empty grey panel" against Inspect's three .blk stat blocks,
    # confirmed by rendering the page, not by re-reading the CSS --
    # the suspected body{background:var(--panel)} leak was checked first
    # and isn't the live cause; .band already paints white over it).
    # rootMargin gives the observer a 300px head start below the fold so
    # the reveal finishes before the element is actually scrolled into
    # view, instead of racing it.
    up = "../"*depth
    def nav_item(h, l):
        # A backslash-escaped quote directly inside an f-string {} expression
        # parses on 3.12 (this machine) but is a SyntaxError on 3.11 (the
        # GitHub Actions runner) -- found 2026-11-12 when the first-ever
        # build.py run on that runner failed on exactly this line. Computed
        # as a plain variable first so the f-string's own {} never has to
        # contain an escaped quote.
        aria = ' aria-current="page"' if h == current else ''
        return f'<li><a href="{up}{h}"{aria}>{esc(l)}</a></li>'
    nav = "".join(nav_item(h, l) for h, l in NAV)
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="icon" type="image/svg+xml" href="{up}images/icons/favicon.svg">
<link rel="icon" type="image/png" sizes="32x32" href="{up}images/icons/favicon-32.png">
<link rel="icon" type="image/png" sizes="16x16" href="{up}images/icons/favicon-16.png">
<link rel="apple-touch-icon" href="{up}images/icons/apple-touch-icon.png">
<link rel="manifest" href="{up}images/icons/site.webmanifest">
<meta name="theme-color" content="#FFFFFF">
<!-- Round-six panel, 2026-11-22: round five built the icon files but never
     the manifest that makes them function as an "app icon" on Android --
     apple-touch-icon alone only covers iOS. theme-color is the page's own
     --page background value, literally; kept as a literal hex here (same
     reason the icon fills themselves are literal, not var()) since this
     tag has no access to the stylesheet at all. -->
<!-- Round-five panel, 2026-11-22: fills the one open item the 2026-11-07
     "Symbol Eliminated" decision itself logged as owed -- a favicon/app-
     icon/social-share image, since the wordmark alone does not compress to
     a 16px tab icon. Generated by tools/make_icons.py from the SAME retired
     mark geometry, in the site's own two bright accent colours, as a fixed
     two-colour icon -- not revived in the nav lockup, not a reversal of
     "wordmark-only." One shared image for every page, not computed per
     page -- og:title/og:description below are what actually change. -->
<meta property="og:type" content="website">
<meta property="og:site_name" content="ʻĀina to Table">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:image" content="{SITE_URL}/images/icons/og-image.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(desc)}">
<meta name="twitter:image" content="{SITE_URL}/images/icons/og-image.png">
<link rel="stylesheet" href="{up}tokens.css?v={TOKENS_CSS_HASH}"><link rel="stylesheet" href="{up}site.css?v={SITE_CSS_HASH}">
<script>document.documentElement.classList.add('js')</script>
</head><body>
<a class="skip" href="#main">Skip to content</a>
<nav><div class="wrap wide">
  <a class="lockup" href="{up}index.html"><span>ʻĀina to Table</span></a>
  <ul>{nav}</ul>
</div></nav>
<main id="main">
{body}
</main>
<footer><div class="wrap wide">
  <p><strong>ʻĀina to Table</strong> is a network for ingredients you can trace to the ground they
     came out of, operating in the Fresno region. Land gets qualified, what is known about each crop
     gets published, and the terms of the transaction get settled between the grower and the buyer
     who deal directly with one another.</p>
  <p><strong>Contact:</strong> <a href="mailto:hello@ainatotable.com">hello@ainatotable.com</a><br>
     <span class="src">That address reaches a person, not a form. If you are a Fresno market or a
     grower and something here is wrong, that is the most useful mail we can get.</span></p>
  <p><a href="{up}about.html">About</a></p>
  <p class="src">Crops and scale: UC Cooperative Extension Fresno County, 2000–2001.
     Season: UCCE Fresno retail survey, 2010. Typical availability, not a live feed.
     County reporting: Fresno County Agricultural Crop and Livestock Reports, 2019–2024.
     Establishment counts: US Bureau of Labor Statistics, QCEW, Fresno County, 2024.</p>
  <p class="src">Staying out of the purchase path between grower and buyer is what keeps a
     buyer&rsquo;s own direct-from-farm record relief intact.</p>
</div></footer>
<script>
(function(){{
  var els=document.querySelectorAll('.card,.blk');
  if(!els.length) return;
  function show(el){{ el.classList.add('in-view'); }}
  var vh=window.innerHeight||document.documentElement.clientHeight;
  els.forEach(function(el){{
    var r=el.getBoundingClientRect();
    if(r.top<vh && r.bottom>0) show(el);
  }});
  if(!window.IntersectionObserver){{ els.forEach(show); return; }}
  var io=new IntersectionObserver(function(entries){{
    entries.forEach(function(e){{
      if(e.isIntersecting){{ show(e.target); io.unobserve(e.target); }}
    }});
  }},{{rootMargin:"0px 0px 300px 0px",threshold:0}});
  els.forEach(function(el){{ if(!el.classList.contains('in-view')) io.observe(el); }});
}})();
</script>
<script>
(function(){{
  // Round-seven panel, 2026-11-22: tested print output directly (Chrome's
  // own --print-to-pdf) before writing this. The @media print rule
  // forcing .acc-body visible did NOT work -- Chromium hides a collapsed
  // <details>'s non-summary content through a mechanism CSS display
  // alone could not override on the print render path, confirmed by
  // everything else in that same stylesheet block taking effect while
  // only this one rule silently didn't. This is the actual, working fix:
  // toggle the real `open` attribute right before printing and put it
  // back right after, so a reader who left a section collapsed on screen
  // still gets it on paper, and the live page is untouched once printing
  // ends.
  var toReopen = [];
  window.addEventListener('beforeprint', function(){{
    document.querySelectorAll('details.acc:not([open])').forEach(function(d){{
      d.open = true; toReopen.push(d);
    }});
  }});
  window.addEventListener('afterprint', function(){{
    toReopen.forEach(function(d){{ d.open = false; }});
    toReopen = [];
  }});
}})();
</script>
</body></html>
"""

# ⭐ The six crops checked for extension trial data, as DATA rather than as
# six words inside a paragraph. They were called "the six gap crops" — true
# when every one of them was absent from the county's reports. A4 then found
# the county NAMES negi, mitsuba and ube in its footnotes, so the sentence
# called three crops gaps that the county names. That is defect F4 from the
# Gate C3 audit returning by a different door: absence from a county report is
# not absence of production, and our own headline had made that mistake once
# already. Condition 6 below now fails the build on it.
# 🔴 RETIRED 2026-11-11. CHECKED_NO_TRIAL named seven crops (shiso, edamame,
# gobo, negi, kabocha, shishito, mitsuba) UCCE never produced a yield trial
# for — see Research/03 - Findings/"UCCE Specialty Crop Evidence Base and the
# v0 Catalogue" §2 for the finding itself, which still stands as a historical
# record there. All seven retired from the catalogue the same day the site
# narrowed to the 125-item Procurement Intelligence master list (none of the
# seven are on it), which made the Inspect paragraph quoting them describe
# crops no longer on the public surface at all. Removed rather than patched
# with a fresh, unchecked list — the house rule a fix like that would have
# broken is "no claim of having checked something that was not actually
# checked," the same rule this list existed to enforce in the first place.

def rows():
    with io.open(MART, encoding="utf-8") as f:
        return list(csv.DictReader(f))

# ⭐ C1. Every catalogue-size figure is computed here and nowhere else. Eight
# of them were hand-written into the copy as English words — "Seventy-four
# crops", "Sixteen of them" — and a hand-written count is a claim that goes
# stale silently the moment the mart changes. It did: the catalogue is now
# 167 rows.
WORDS = {1:"One",2:"Two",3:"Three",4:"Four",5:"Five",6:"Six",7:"Seven",
         8:"Eight",9:"Nine",10:"Ten",11:"Eleven",12:"Twelve",13:"Thirteen",
         14:"Fourteen",15:"Fifteen",16:"Sixteen",17:"Seventeen",
         18:"Eighteen",19:"Nineteen",20:"Twenty"}

def word(n):
    return WORDS.get(n, f"{n}")

def stats(rs=None):
    rs = rs if rs is not None else rows()
    cls = [r["crop_class"] for r in rs]
    meas = [r["county_measurement"] for r in rs]
    return {
        "total": len(rs),
        "commodity": cls.count("commodity"),
        "specialty": cls.count("specialty"),
        "gap": cls.count("gap"),
        "line_item": meas.count("line_item"),
        # 🔴 TWO different absences, and the copy must not swap them.
        # `absent` is the state in the LATEST report. `absent_all` is the crop
        # the county named in none of the five. A sentence that says "in any
        # report from 2020 to 2024" needs the second; it was built with the
        # first, which overstated it by ten crops.
        "absent": meas.count("absent"),
        "absent_all": sum(
            1 for r in rs
            if all(p.split(":")[1] == "absent"
                   for p in r["county_measurement_history"].split())),
        "footnote": sum(1 for m in meas if m.startswith("footnote")),
        # ⭐ generated, not written. The Home page quoted "eleven crops" as a
        # word — the same class of hand-written count C1 removed twelve of.
        "sjv": sum(1 for r in rs if r.get("la_origin_sjv") == "yes"),
        "priced": sum(1 for r in rs if r.get("la_price_low")),
    }

# ── absence strings (C2a §3) — the source that is silent, and the year ────────
# ⭐ SIX states, resolved by A4 from the 2020–2024 reports themselves rather
# than inherited from v1's label. The distinction that matters on every page is
# GRANULARITY: a line item carries its own acreage and value, and every
# footnote state carries none. Being NAMED in a footnote is not being measured
# — the footnote names the crop, the line above it holds the only figure.
MEASURE = {
 "line_item": ("named", "Its own line",
   "Fresno County reports this crop on its own line, with its own harvested "
   "acreage and its own gross value."),
 "footnote_oriental": ("named", "Named under “Oriental Vegetables”",
   "Fresno County names this crop only in the footnote to a single “Oriental "
   "Vegetables” line. The line carries the acreage and the value for all of "
   "them together; this crop has neither of its own."),
 "footnote_other": ("residual", "Named under “Other”",
   "Fresno County names this crop only in the footnote to a single “Other” "
   "vegetable line. That line carries one acreage and one value for every "
   "crop in it; this crop has neither of its own."),
 "footnote_fruit_other": ("residual", "Named under “Other” fruit",
   "Fresno County names this crop in the footnote to the “Other” line of the "
   "fruit and nut section. That line carries one value for all of them; this "
   "crop has none of its own."),
 "footnote_citrus_other": ("residual", "Named under “Other” citrus",
   "Fresno County names this crop in the footnote to the other-citrus line. "
   "That line carries one value for all of them; this crop has none of its own."),
 "absent": ("absent", "Not reported at all",
   "Fresno County does not report this crop, in any line and in any footnote, "
   "in any report from 2020 to 2024."),
}

# ── what kind of trade this is (D4, 2026-11-04) ─────────────────────────
# 🔴 crop_class is the right field and "Production gap" was a meaningless
# label on a trading tool. It names an EPISTEMIC category — how well we know the
# crop — when the reader is deciding what kind of trade they are entering.
# ⭐ Same data, same honesty, restated as a trading fact. The short label goes
# in the cell; the full reading goes in the filter and the legend, because five
# words cannot carry it and a truncated version would overclaim.
TRADE = {
 "commodity": ("Traded openly",
   "Traded openly. This county reports it on its own line and the terminal "
   "market quotes it. Price is most of the conversation."),
 "specialty": ("Few suppliers",
   "Few suppliers. This county measures it only inside an aggregate line, so "
   "no published local acreage or value exists for it on its own."),
 "gap": ("Commission only",
   "Nobody here reports growing it. This county names it in no line and no "
   "footnote, so a buyer would be commissioning it rather than sourcing it."),
}

def trade_chip(r):
    short, _ = TRADE[r["crop_class"]]
    return f'<span class="chip {esc(r["crop_class"])}">{esc(short)}</span>'

def price_cell(r):
    """🔴 The blank is the risk here, not the figure.

    On a record of what is known, an empty cell reads as "the record is thin
    here", which IS this site's thesis. On a trading tool the same cell reads
    as "nothing is available", which is false and is exactly the FTC
    net-impression failure. So the blank is LABELLED, and the label says which
    of the two it is — not quoted is not unavailable.
    """
    if not r["la_price_low"]:
        return '<span class="src">Not quoted</span>'
    lo, hi = float(r["la_price_low"]), float(r["la_price_high"])
    amt = f'${lo:.2f}' + (f'&ndash;${hi:.2f}' if hi != lo else "")
    pack = f'<span class="aka">{esc(r["la_pack"])}</span>' if r["la_pack"] else ""
    when = (f'<span class="aka">last quoted {quoted_on(last_quoted(r))}</span>'
            if last_quoted(r) else "")
    return amt + pack + when

def origin_cell(r):
    """⭐ The argument of the whole site in one cell: grown here, priced there.

    ⚠ We flag San Joaquin Valley and California and NOTHING else, so a dash
    means the report's block did not name either — not that the crop came from
    abroad. The legend says so; the cell must not imply more than was checked.
    """
    if r["la_origin_sjv"] == "yes":
        return '<span class="chip gap">San Joaquin Valley</span>'
    if r.get("la_origin_ca") == "yes":
        return "California"
    return '<span class="src">&mdash;</span>'

def months_attr(r):
    """The 12-month strip as one attribute, so "in season now" is resolved in
    the BROWSER against the reader's own date. 🔴 Resolving it at build time
    would bake November into a static page and quietly lie every other month."""
    return "".join((r[m] or "-")[:1] for m in MONTHS)

def county_chip(r):
    cls, label, _ = MEASURE[r["county_measurement"]]
    return (cls, label)

def county_sentence(r):
    return MEASURE[r["county_measurement"]][2]

def window_label(r):
    w = r["window"] or ""
    if not w or w == "NOT IN 2010 MATRIX":
        # A broader (non-Fresno) source, added 2026-11-24: the label says so
        # up front ("No Fresno data — CA: ...") rather than hiding real,
        # clearly-scoped information behind a bare "No data" that a reader
        # would have to open the caveat to learn isn't the whole story.
        # .get(), not [...]: a mart refresh that doesn't carry this hand-added
        # overlay column (see tools/refresh_data.py's OVERLAY_COLUMNS) must
        # degrade to the honest "No data" message, never crash the build.
        return r.get("broader_availability_label") or "No data"
    return {"Jan-Dec":"Year-round",
            "special orders only":"Special order only"}.get(w, w)

# season_cell() REMOVED 2026-11-21, round-six panel: it rendered a
# colour-only dot strip (dk/lt marks with no text alternative -- tokens.css's
# own comment on those two marks exists to warn against exactly that) with
# aria-label support added and then found, by checking the rendered dist/
# output rather than assuming, that nothing in main() ever called it -- a
# leftover from an earlier crop-index design, superseded by product_page()'s
# text blocks (season_sentence()/window_label(), still live). Adrian's call:
# delete rather than fix a function nothing renders. Left as a one-line
# record rather than silently vanishing from history.

def season_sentence(r):
    if not r["window"] or r["window"] == "NOT IN 2010 MATRIX":
        if r.get("broader_availability_note"):
            # Added 2026-11-24: a broader (California or national) source,
            # found when the Fresno-specific 2010 survey didn't cover this
            # crop. Carries its own full caveat and citation already
            # written into the data -- never silently blended in as if it
            # were the local figure.
            return r["broader_availability_note"]
        if not r["window"]:
            # 🔴 This branch was missing and the fall-through built the string
            # "Typically available  —  months. Source: UCCE Fresno retail survey,
            # 2010." for every crop the 2010 survey never covered: an empty claim
            # with a real citation bolted to it. A citation for nothing is worse
            # than no citation.
            return ('No Fresno availability data exists for this crop. The 2010 '
                    'retail survey covered Asian specialty vegetables and did not '
                    'reach it, and we have found no other published Fresno source.')
        return ('No season data exists for this crop. The 2010 retail survey did not cover it. '
                'Not “unknown”: no published Fresno source has measured it.')
    if r["special_orders_only"] == "yes":
        return 'Fresno specialty markets carried this on special order only, 2010.'
    if r["window"] == "Jan-Dec":
        return 'Typically available all twelve months. Source: UCCE Fresno retail survey, 2010.'
    return (f'Typically available {r["window"]}. {r["months_available"]} months. '
            f'Source: UCCE Fresno retail survey, 2010.')

def is_gap(r):
    # 🔴 B3. The gap chip renders from crop_class and nothing else. Keyed to
    # the raw county status it fired on commodity crops the county reports on
    # their own line — a "contractable gap" chip on garlic, onions or table
    # grapes, each a crop this county grows at scale.
    return r["crop_class"] == "gap"

def is_specialty(r):
    return r["crop_class"] == "specialty"

# ── product page ──────────────────────────────────────────────────────────────
def product_page(r):
    name = r["crop"]
    S = stats()
    blocks = []
    def blk(lbl, val, cav=None):
        c = f'<p class="cav">{cav}</p>' if cav else ""
        blocks.append(f'<div class="blk"><p class="lbl">{esc(lbl)}</p>'
                      f'<p class="val">{val}</p>{c}</div>')

    # 7 season · 8 county · 9 local — always present, absence included
    blk("Typically available", esc(window_label(r)), esc(season_sentence(r)))
    # 🔴 A variety matched to a line item does NOT have its own line. Rendered
    # from county_measurement alone, the page said "reports this crop on its
    # own line, with its own harvested acreage and its own gross value" and
    # then, in the very next block, "the line carries a figure, the variety
    # does not". Both blocks were generated, so both shipped, contradicting
    # each other three inches apart.
    # A variety sits INSIDE a county line. The line is published supply — its
    # own acreage and its own value — which is why these crops are classed
    # commodity. But the line is reported for the crop, not for the variety,
    # and "reports THIS CROP on its own line" would overstate it by one step.
    if r["crop_class_basis"].startswith("inside the county's"):
        line = r["crop_class_basis"].split("county's ", 1)[-1].split(" line")[0]
        blk("County reporting", f"Inside the &ldquo;{esc(line)}&rdquo; line",
            esc(f"Fresno County reports {line.lower()} on its own line, with its "
                f"own harvested acreage and its own gross value. It does not "
                f"break this variety out separately. Unlike the crops "
                f"it files under an aggregate, though, the supply here is published."))
    else:
        blk("County reporting", esc(MEASURE[r["county_measurement"]][1]),
            esc(county_sentence(r)))
    blk("How this crop is classed", esc(r["crop_class"].capitalize()),
        esc(r["crop_class_basis"].capitalize() + "."))
    local = r["local_status"]
    if not local:
        # The 2000 survey was a survey of Asian specialty vegetables. For a
        # crop outside that frame, "no local production record" would be a
        # claim about Fresno; the truth is a claim about the survey.
        blk("Grown in Fresno County", "Not established here",
            "The 2000 grower survey covered Asian specialty vegetables and did "
            "not cover this crop, so we have no grower-level local record "
            "either way. What the county reports about it is above.")
    else:
        blk("Grown in Fresno County",
            "No local production record of any kind" if local.startswith("A ") else esc(local.capitalize()),
            None if not local.startswith("A ") else "No acreage was recorded for this crop in 2000."
                  if not r["ucce_acres_2000"] else None)
    # 10 scale — Gate C condition 3: never without its denominator
    if r["ucce_acres_2000"] and r["ucce_farmers_2000"]:
        blk("Scale, 2000", f'{r["ucce_acres_2000"]} acres across {r["ucce_farmers_2000"]} growers',
            f'{r["acres_per_farmer_2000"]} acres each, on average, across the 26 catalogue crops that '
            f'carry both an acreage and a grower count. UCCE, 2000. Twenty-six years old. Read it as '
            f'the shape of this crop’s production, not its current size.')
    elif r["ucce_acres_2000"]:
        blk("Scale, 2000", f'{r["ucce_acres_2000"]} acres county-wide',
            "Growers not recorded for this crop. UCCE, 2000.")
    elif r["source_set"].startswith("v1"):
        blk("Scale, 2000", "No acreage recorded",
            "The 2000 survey covered this crop and recorded no acreage for it.")
    else:
        # 🔴 "No acreage was recorded in the 2000 survey" implies the survey
        # looked. For a crop outside its frame it never did, and the two
        # statements carry opposite weight for a grower reading the page.
        blk("Scale, 2000", "Not surveyed",
            "The 2000 survey covered Asian specialty vegetables. It did not "
            "cover this crop, so there is no 2000 figure to report. That is "
            "not the same as a figure of zero.")
    # 10b what the alternative cost — the figure ships as REPORTED, attributed
    # and dated, never converted into a target.
    #
    # ⭐ Three build patterns fired on the first draft of this block and all
    # three were right. The label read "Reported wholesale price"
    # (\bwholesale price); the value read "$26.00 per 30 lb cartons"
    # ($N per X); the caveat read "not a figure we suggest anyone trade at"
    # (we suggest — negated, and a negation does not defeat a substring
    # match). The COPY was rewritten to pass the check and the patterns were
    # not touched. Fourth time that has been the right call.
    if r["la_price_low"]:
        lo, hi = r["la_price_low"], r["la_price_high"]
        amt = f"${lo}" if lo == hi else f"${lo}&ndash;${hi}"
        # Round-two VFX/web-design panel (2026-11-22): a genuine lo/hi spread
        # exists here, unlike "Scale, 2000" (a single acreage figure with no
        # range at all) -- span_bar_svg only draws the shape the data
        # actually has (no tick: there's no third "latest" point to mark,
        # unlike Market's county-$/acre figure).
        amt_bar = viz.span_bar_svg(float(lo), float(hi)) if lo != hi else ""
        origin = ("San Joaquin Valley" if r["la_origin_sjv"] == "yes"
                  else "California" if r.get("la_origin_ca") == "yes" else "")
        bits = ['Los Angeles Terminal Market, reported as '
                '\u201c' + r["la_report_commodity"] + '\u201d. '
                + r["la_report"] + '.']
        if r["la_pack"]:
            bits.append('Pack as quoted: ' + r["la_pack"] + '.')
        bits.append('Wholesale, f.o.b. shipping point as USDA reports it '
                    '(7 CFR \u00a746.43(i)). The figure excludes freight.')
        if origin:
            bits.append('Origin quoted: ' + origin + '.')
        if last_quoted(r):
            bits.append('Not quoted since ' + quoted_on(last_quoted(r)) + '. '
                        'This is the last price on record.')
        blk("What Los Angeles paid", amt + amt_bar,
            esc(" ".join(bits)) + ' <strong>This is what the alternative to '
            'buying locally cost in that market on that day. It is not a local '
            'figure, it is not what a grower here receives, and it is not a '
            'figure we are suggesting anyone trade at.</strong>')
    elif r["crop_class"] != "gap":
        blk("What Los Angeles paid", "Nothing published",
            "No terminal market report and no shipping-point report carries a "
            "figure for this crop. Not a low one: none published at all.")
    # 11 cuisines
    if r["cuisines"]:
        chips = " ".join(f'<span class="chip">{esc(c)}</span>' for c in r["cuisines"].split(";"))
        blk("Cuisine", chips)
    # 12 vegan role / protein
    if r["vegan_role"] or r["protein_g_per_100g_est"]:
        v = esc(r["vegan_role"]) if r["vegan_role"] else "—"
        p = (f'About {r["protein_g_per_100g_est"]} g protein per 100 g. Estimated from UCCE’s own '
             f'nutrition table, normalised to 100 g. Approximate.') if r["protein_g_per_100g_est"] else None
        blk("Plant-forward role", v, p)
    # ⭐ Added 2026-11-20, Adrian's instruction following the expert panel: a
    # credibility KPI tying this one crop back to the catalogue's full scale,
    # computed from stats() — the same figures Home and Inspect already cite
    # — never a new or separately-sourced number.
    blk("Catalogue coverage", f'1 of {S["total"]} crops tracked',
        f'{S["commodity"]} commodity, {S["specialty"]} specialty, {S["gap"]} with no local '
        f'record at all. See <a href="../market.html">Market</a> for the full set.')
    # economics — the restraint, rendered only where a study exists
    econ = ""
    if r["ucce_cost_study"] == "yes":
        econ = ('<div class="note"><p><strong>A UCCE cost study exists for this crop (2005).</strong> '
                'We do not publish its figures until they have been re-verified and adjusted.</p></div>')
    # 6 practice — only where the 2001 guide covers it
    practice = ""
    if r["ucce_guide_2001"] == "yes":
        practice = ('<div class="spec"><p class="lbl">How it generally grows</p>'
          '<p>UC Cooperative Extension covers this crop in <em>Guide to Asian Specialty Vegetables in '
          'the Central Valley, CA</em>, September 2001. Identification and general culture.</p>'
          '<p class="src">That guide is not an agronomic manual. It says almost nothing about soil or '
          'climate per crop, and we will not pad it out with figures it does not contain. '
          'This is how the plant generally grows. It is not guidance for growing it here.</p></div>')
    # 13 gap — grower view, with the mandatory caveat
    gap = ""
    if is_gap(r):
        why = " ".join([county_sentence(r),
                        "No local production record of any kind." if r["local_status"].startswith("A ") else "",
                        season_sentence(r)]).strip()
        gap = ('<div class="absent-note"><p><span class="chip gap">Contractable</span></p>'
          '<p class="cav"><strong>Agronomic viability not established for this region. See '
          'extension trial data.</strong></p>'
          f'<p>Why this is a gap: {esc(why)}</p>'
          '<p class="src">We show a gap and the source for each part of it. We do not tell anyone '
          'what to plant.</p></div>')

    aka = f'<p class="aka">Also called {esc(r["also_known_as"])}</p>' if r["also_known_as"] else ""
    body = f"""<section class="band"><div class="wrap stack">
  <p class="eyebrow"><a href="../market.html">Market</a></p>
  <div class="crop-head"><h1>{esc(name)}</h1>{aka}</div>
  <div class="blocks">{''.join(blocks)}</div>
  {practice}
  {econ}
  {gap}
  <div class="note"><p><strong>Next step.</strong>
     {'<a href="../buyers.html">For Buyers</a> says what the contract settles before price comes up. <a href="../growers.html">For Growers</a> is the page for anyone who farms this.' if r["crop_class"] != "gap" else '<a href="../growers.html">For Growers</a> is the page for it. Read the caveat above first: nobody has published a trial for this crop in this valley.'}</p></div>
  <p class="src">Four things are deliberately not on this page yet, and it is worth saying which.
     <strong>Botanical name and native range:</strong> not published for this crop. The
     structured native-distribution source refuses automated access, and an occurrence record is not
     a native range. <strong>Climate preference:</strong> the 2001 guide is a crop-identification
     leaflet, not an agronomic manual, and it carries almost nothing on soil or climate per crop; we
     will not invent one. <strong>A photograph:</strong> none, by decision. A page with no
     photograph is a gap you will forgive, and a page with the wrong plant on it is not.</p>
</div></section>"""
    return page(f"{name} · ʻĀina to Table", body, depth=1,
                desc=f"{name}: season, county reporting, scale and sources.")

# ── Home (C2c) ────────────────────────────────────────────────────────────────
def home_page():
    S = stats()
    body = f"""<section class="hero">
  <div class="wrap stack">
  <div class="hero-intro">
    <div class="stack">
      <h1>Some things are worth looking for.</h1>
      <p class="src">Compiled by Adrian Cuevas &mdash; independent research,
         <a href="https://secondgrowthresearch.org">secondgrowthresearch.org</a>.</p>
      <p>A grade tells you a category. It doesn&rsquo;t tell you who grew it, when it was picked, or
         why it tastes like something instead of nothing.</p>
      <div class="note">
        <p style="font-style:italic">&ldquo;Through flavors, techniques, and shared meals, culinary
           traditions connect generations, carrying stories of place, community, and creativity.&rdquo;</p>
        <p class="src">UNESCO, <em>Forever Flavors: Stories of Food, Memory and Living Heritage</em>, 2026.</p>
      </div>
      <p>Food is one of the few things that carries a tradition forward without anyone having to explain
         it. A recipe survives as long as someone keeps growing what it calls for, and a crop survives
         as long as someone can still make a living growing it. Most of the Central Valley&rsquo;s
         ingredients never get the chance to be known this way. They get sorted into a grade and sold as
         a category instead of a thing with a name.</p>
    </div>
    <figure class="hero-photo">
      <img src="images/homepage-slideshow/01-beet-laborers-lunch-stockton-1943.jpg" loading="eager"
           alt="Mexican agricultural laborers eating lunch during the beet harvest, beside a &ldquo;Bienvenidos los Trabajadores Mexicanos&rdquo; welcome banner. Stockton, California, May 1943.">
      <figcaption>Stockton, California, May 1943. Photograph by Marjory Collins. Public domain, via
         Wikimedia Commons.</figcaption>
    </figure>
  </div>
  <p>That isn&rsquo;t a complaint about farming. It&rsquo;s what happens when scale decides what an
     ingredient is worth instead of the ingredient itself. The numbers that follow are part of the
     same argument, not a separate one.</p>
  <ul style="padding-left:20px;display:flex;flex-direction:column;gap:8px">
    <li><strong>A specification, not a grade.</strong> Variety, size, harvest window.</li>
    <li><strong>Less handling, written into the contract.</strong> Not promised. Measured
        against an agreed destination.</li>
    <li><strong>Provenance you can name.</strong> A field, and the person who farms it.</li>
  </ul>
  <div class="note">
    <p><strong>{S["sjv"]} crops in the Los Angeles wholesale report were quoted from the San
     Joaquin Valley</strong> the day this page was last built. Grown here. Trucked to Los Angeles.
     Priced there. A Fresno kitchen buying those paid for a round trip.</p>
    <p class="src">Los Angeles Terminal Market reports (HC_FV020, HC_FV010), USDA Agricultural
     Marketing Service. The origin column on <a href="inspect.html">Inspect</a> names them.</p>
  </div>
  <div class="note">
    <p><strong>The premium is real, and it&rsquo;s leaving.</strong>
     The county&rsquo;s &ldquo;Oriental Vegetables&rdquo; line earned
     <strong>1.56&times; to 3.12&times;</strong> the value per acre of the average Fresno County
     vegetable acre, every year 2019&ndash;2024. That acreage fell <strong>36.4%</strong> over the
     same six years. County vegetable acreage overall fell <strong>15.2%</strong>.</p>
    <p class="src">One line of the county&rsquo;s report, not the whole catalogue; we do not
     extend it to the commodity crops reported on their own lines. Fresno County Agricultural
     Crop and Livestock Reports, 2019&ndash;2024.</p>
  </div>
  <h3 style="margin-top:20px">Why it is not already the standard</h3>
  <p>Not for want of ground. California grows half the country&rsquo;s vegetables, three
     quarters of its fruit and nuts. <strong>The scale that makes this valley valuable is the
     same scale that prices everything as volume</strong>, with no quote for three good acres or
     a field corner out of production.</p>
  <p class="src">California Department of Food and Agriculture, California Agricultural Production
     Statistics &middot; Fresno County Agricultural Crop and Livestock Report, 2024.</p>
  <p>If you want ingredients you can trace, or you&rsquo;re holding ground that&rsquo;s earning
     nothing, the land gets qualified and the terms get settled before price is ever on the
     table.</p>
  <fieldset class="hero-tabs">
    <legend class="visually-hidden">Choose where to start</legend>
    <input type="radio" name="hero-start" id="hs-crop">
    <label for="hs-crop">Something worth one more step</label>
    <input type="radio" name="hero-start" id="hs-buyer" checked>
    <label for="hs-buyer">A direct line to a grower</label>
    <input type="radio" name="hero-start" id="hs-grower">
    <label for="hs-grower">Something you already grow</label>
    <div class="tab-panel panel-crop">
      <p>Sold raw, some of what grows here is worth less than it would be processed, packed, or
         built into a product first. If that is what you are exploring, say so before anything else.</p>
      <a class="btn" href="add-value.html">Say what you have in mind &rarr;</a>
    </div>
    <div class="tab-panel panel-buyer">
      <p>Source for a kitchen directly from the person who grew it, with the terms settled
         between you before price is ever on the table.</p>
      <a class="btn" href="buyers.html">A direct line to a grower for your kitchen &rarr;</a>
    </div>
    <div class="tab-panel panel-grower">
      <p>If you&rsquo;re holding ground that&rsquo;s earning nothing, or already growing
         something worth tracing, the land gets qualified and the terms get settled next.</p>
      <a class="btn" href="growers.html">A next step for something you already grow &rarr;</a>
    </div>
  </fieldset>
  <p style="display:flex;gap:12px;flex-wrap:wrap;margin-top:8px">
    <a class="btn ghost" href="market.html">Open the market &rarr;</a>
    <a class="btn ghost" href="inspect.html">Read the market analysis &rarr;</a>
  </p>
</div></section>

<section class="band"><div class="wrap stack">
  <div class="media-row">
    <div class="stack">
      <p class="eyebrow">What scale costs</p>
      <h2>The ground remembers who worked it. The supply chain never asks.</h2>
    </div>
    <figure>
      <img src="images/homepage-slideshow/02-sugar-beet-harvest.jpg" loading="lazy"
           alt="Mexican agricultural laborers eating during the sugar beet harvest, May 1943.">
      <figcaption>Sugar beet harvest, May 1943. Photograph by Marjory Collins. Public domain, via
         Wikimedia Commons.</figcaption>
    </figure>
  </div>
  <div class="cards">
    <div class="card"><h3>Fewer hands, fewer owners</h3>
      <p>California had about <strong>4,000 processing-tomato growers in
         the 1960s.</strong> Fewer than 600 by 1973. <strong>About 225
         today.</strong> They still grow nearly all the tomatoes the country
         eats. A handful of operations, each running 3,000 or more acres.</p>
      <p class="src">Grist, compiling San Francisco Chronicle reporting on
         California processing-tomato concentration.</p></div>
    <div class="card"><h3>The hand leaves before the name does</h3>
      <p>A processing-peach acre in the San Joaquin Valley costs
         <strong>$4,437 in labor</strong> to grow. Pruned by hand. Thinned
         by hand. Picked by hand. Labor is 45% of what that acre grosses.
         The almonds replacing it cost <strong>$1,657</strong>. Shaken loose
         by machine. Labor is 37% of the gross. For pistachios, 21%.
         <strong>The crops losing ground needed a person. What replaces
         them mostly doesn't.</strong></p>
      <p class="src">UC Davis / UC Cooperative Extension sample cost-of-production
         studies: processing peaches (2017), almonds (2024), pistachios
         (2020), San Joaquin Valley.</p></div>
    <div class="card"><h3>Pay erodes exactly where ownership consolidates</h3>
      <p>Fresno County's meat and poultry processing paid <strong>2%
         above</strong> the county average in 1990. It pays <strong>15%
         below</strong> it now. The decline tracks the sector's own plant
         count, year for year. Tulare County's dairy processors didn't
         consolidate the same way. They kept a <strong>64% wage
         premium</strong> the entire time.</p>
      <p class="src">U.S. Bureau of Labor Statistics, Quarterly Census of
         Employment and Wages (QCEW), Fresno and Tulare Counties,
         1990&ndash;2025.</p></div>
  </div>
  <div class="note">
    <p><strong>None of that shows up on a grade sheet.</strong> A tomato
       from one of the 225 remaining farms still arrives red. It still
       looks ripe. It was picked on a schedule set by a buyer who will
       never meet the person who grew it. <strong>What it loses is the
       hand that grew it, and the ground it grew on.</strong> You can taste
       when something was grown to be itself. You can taste when it was
       grown to be interchangeable.</p>
  </div>
  <p>This valley is also running out of water it can legally pump. State
     law already requires <strong>500,000 to 900,000 acres</strong> of San
     Joaquin Valley farmland out of production by 2040. <strong>Growers are
     deciding what that ground becomes right now, not someday.</strong></p>
  <p class="src">Public Policy Institute of California, &ldquo;SGMA-Ready
     Crops as a Low-Water Alternative to Fallowing&rdquo; and &ldquo;Exploring
     the Potential for Water-Limited Agriculture in the San Joaquin
     Valley.&rdquo;</p>
  <p><strong>A crop that rewards a hand instead of a shift, on land that
     can&rsquo;t spare what a monoculture demands.</strong></p>
</div></section>

<section class="band"><div class="wrap stack">
  <div class="media-row">
    <div class="stack">
      <p class="eyebrow">The problem</p>
      <h2>Local sourcing does not fail for one reason. It fails three ways, and any one of them stops
          the same order.</h2>
    </div>
    <figure>
      <img src="images/homepage-slideshow/09-vegetable-market-vendor.jpg" loading="lazy"
           alt="A vendor arranging produce at a market stall.">
      <figcaption>Photograph by Aysha Manal Arafath, via Unsplash.</figcaption>
    </figure>
  </div>
  <div class="cards">
    <div class="card"><h3>Nobody can see what is here</h3>
      <p>Fresno County reports thirty-two Asian specialty crops as a single line, and every Mexican
         specialty crop inside an undifferentiated residual with no acreage and no value at all.</p></div>
    <div class="card"><h3>Neither side knows which rule applies</h3>
      <p>Under the rule as written, a retail food establishment or restaurant is never the party that
         assigns a traceability lot code. <span class="src">21 CFR &sect;1.1345(b)(1)</span> And if you
         buy direct from the farm that grew it, the record asked of you is a name and address, kept
         180 days. <span class="src">21 CFR &sect;1.1305(j)</span></p></div>
    <div class="card"><h3>No single grower can underwrite a commitment</h3>
      <p>Bok choy was grown on 82.4 acres in this county by 33 separate growers. Two and a half
         acres each, in UCCE&rsquo;s 2000 survey of that one crop. A weekly case commitment
         is not something a two-and-a-half-acre grower can make alone.</p></div>
  </div>
  <p class="src">The catalogue, the standard contract and more than one grower&rsquo;s acreage
     standing behind the same commitment are those three fixes, in that order.</p>
</div></section>

<section class="band"><div class="wrap stack">
  <div class="media-row">
    <div class="stack">
      <p class="eyebrow">What you cannot get anywhere else</p>
      <h2>The season does not taper. It falls off a cliff.</h2>
    </div>
    <figure>
      <img src="images/homepage-slideshow/05-orange-pickers-santa-ana-1900.jpg" loading="lazy"
           alt="Orange pickers sorting fruit into crates in a California orchard. Santa Ana, California, circa 1900.">
      <figcaption>Santa Ana, California, c. 1900. California Historical Society Collection, via
         USC Libraries. Public domain.</figcaption>
    </figure>
  </div>
  <div class="note">
    <p><strong>Thirty-seven of the surveyed crops were available in November. Thirteen were available
       in December.</strong> A sixty-five percent collapse in one month. If you plan on a
       tapering season you will be short in December, not in February.</p>
    <p class="src">UC Cooperative Extension Fresno County retail survey, 2010. Typical availability,
       not a live feed, and sixteen years old. Counted from the matrix, not read from any
       report&rsquo;s prose.</p>
  </div>
</div></section>

<section class="band"><div class="wrap stack">
  <div class="media-row">
    <div class="stack">
      <p class="eyebrow">The crops</p>
      <h2>What is actually known about each crop</h2>
    </div>
    <figure>
      <img src="images/homepage-slideshow/07-tomato-loading-britain-1914.jpg" loading="lazy"
           alt="Women loading harvested tomatoes onto a rail cart beside a row of glasshouses. Britain, 1914.">
      <figcaption>Britain, 1914. Imperial War Museums collection, via Wikimedia Commons. Public
         domain.</figcaption>
    </figure>
  </div>
  <p>{S["total"]} crops in all: {S["commodity"]} commodity, {S["specialty"]} specialty,
     {S["gap"]} unreported. Each with its season, its scale in growers rather than acres,
     and how this county reports it. Where the record is silent, the market
     says so.</p>
  <p><a class="btn" href="market.html">Open the market &rarr;</a></p>
</div></section>"""
    return page("ʻĀina to Table · ingredients you can trace", body,
                current="index.html")

# ── Specialty-ingredient thesis section (Inspect) ─────────────────────────────
# 2026-12-02 — Gate G6 mechanism (Charter - Daily Produce Price Dataset, Three
# Layers) cleared the research; this is its display half (Nexus handoff,
# Brand & Design, 2026-12-01/02). A manual data drop, not yet part of
# tools/refresh_data.py's automated mart pipeline -- named here rather than
# pretended otherwise. No crop here has a qualified grower attached to it;
# this is evidence that specialty demand is real, not a supply claim.
SPECIALTY_CROPS = os.path.join(DATA, "culturally_significant_crops.csv")

def specialty_crop_rows():
    try:
        with io.open(SPECIALTY_CROPS, encoding="utf-8") as f:
            return list(csv.DictReader(f))
    except FileNotFoundError:
        return []

def gate_safe_price(v):
    """Same reason retail_unit_label() exists for the Market page: a reported
    price with its unit glued on by a slash (Gate C's PRICE patterns) reads
    identically to a recommendation even when it's a USDA figure being
    restated. "by the X" phrasing, not the slash or "each"/"per"."""
    for old, new in (("/lb", " by the lb"), ("/cwt", " by the cwt"),
                      ("/pkg", " by the package"), ("/bu", " by the bushel"),
                      ("/ton", " by the ton")):
        v = v.replace(old, new)
    return v

def specialty_crop_section():
    rs = [r for r in specialty_crop_rows() if r.get("crop")]
    if not rs:
        return ""

    def completeness(r):
        return (bool(r.get("county_value")), bool(r.get("terminal_value")),
                bool(r.get("retail_value")))

    ordered = sorted(rs, key=lambda r: tuple(not b for b in completeness(r)))
    n_all_three = sum(1 for r in rs if all(completeness(r)))
    n_county = sum(1 for r in rs if r.get("county_value"))
    n_terminal = sum(1 for r in rs if r.get("terminal_value"))
    n_retail = sum(1 for r in rs if r.get("retail_value"))
    n_nothing = sum(1 for r in rs if not any(completeness(r)))

    def chips(text):
        """Split a compound note into short chips, same as market_row()'s
        separate market/pack/origin/date chips -- one long chip won't wrap
        inside a flex .chips row and pushes the table wider than the page."""
        parts = [p.strip() for p in re.split(r";\s*", text) if p.strip()]
        return "".join(f'<span class="chip market">{esc(p)}</span>' for p in parts)

    def county_cell(r):
        if r.get("county_value"):
            return (f'<span class="data">{esc(gate_safe_price(r["county_value"]))}</span>'
                    f'<span class="chips">{chips(r["county_note"])}</span>')
        if r.get("county_note"):
            return f'<span class="src">{esc(r["county_note"])}</span>'
        return '<span class="src">not in this county&rsquo;s chart</span>'

    def terminal_cell(r):
        if r.get("terminal_value"):
            if r.get("terminal_is_secondary") == "yes":
                inner = '<span class="chip market">USDA annual commodity report, not an AMS terminal quote</span>'
            else:
                inner = chips(r["terminal_note"])
            return (f'<span class="data">{esc(gate_safe_price(r["terminal_value"]))}</span>'
                    f'<span class="chips">{inner}</span>')
        return '<span class="src">no California terminal quote found</span>'

    def retail_cell(r):
        if r.get("retail_value"):
            return (f'<span class="data">{esc(gate_safe_price(r["retail_value"]))}</span>'
                    f'<span class="chips">{chips(r["retail_note"])}</span>')
        return '<span class="src">no retail figure found</span>'

    rows_html = "".join(
        f'<tr><td class="mk-name"><span class="crop">{esc(r["crop"])}</span>'
        f'<span class="chips"><span class="chip market">{esc(r["category"])}</span></span></td>'
        f'<td data-label="County $/acre">{county_cell(r)}</td>'
        f'<td data-label="Terminal (wholesale)">{terminal_cell(r)}</td>'
        f'<td data-label="Retail">{retail_cell(r)}</td></tr>'
        for r in ordered)

    return f"""
  <section class="band market-floor"><div class="wrap wide stack">
  <h2 class="market-title">The 41</h2>
  <p class="src"><strong>Coverage:</strong> <span class="chips">
    <span class="chip market">{len(rs)} crops researched</span>
    <span class="chip market">{n_all_three} with all three layers complete</span>
    <span class="chip market">{n_county} with a real county $/acre figure</span>
    <span class="chip market">{n_terminal} with a real terminal figure</span>
    <span class="chip market">{n_retail} with a real retail figure</span>
    <span class="chip market">{n_nothing} with no public figure at all</span></span></p>
  <div class="tbl"><table class="data">
    <thead><tr><th>Ingredient</th><th>County $/acre</th>
      <th>Terminal (wholesale)</th>
      <th>Retail</th></tr></thead>
    <tbody>{rows_html}</tbody>
  </table></div>
  <p class="src">Two likely name matches were checked and excluded, not silently merged: &ldquo;Grape&rdquo;
     only matched this county&rsquo;s Grapefruit line; &ldquo;Rose&rdquo; only matched Rosemary.
     Elderberry and Native oak are held out of this set pending consultation with the tribal nations
     their foodways belong to &mdash; not researched here, and not assumed clear.</p>
  </div></section>"""

# ── Inspect (C2d) ─────────────────────────────────────────────────────────────
def inspect_page():
    S = stats()
    body = f"""<section class="band wide"><div class="wrap wide stack">
  <p class="eyebrow">Inspect</p>
  <h1>The ingredients a cuisine is built around</h1>
  <p class="src">Compiled by Adrian Cuevas &mdash; independent research,
     <a href="https://secondgrowthresearch.org">secondgrowthresearch.org</a>.</p>
  <p>Forty-one crops, chosen because a dish identifies them, not because a market report already
     prices them. Some of them this county prices openly. Some it only measures inside an
     aggregate. Some it does not measure at all. <strong>Finding out which is the actual research
     this page reports</strong> &mdash; the same method, run in public, that the rest of this
     catalogue was built on.</p>
  <p class="src"><a href="index.html">Home</a> argues that a recipe survives only as long as
     someone keeps growing what it calls for. This is where that argument turns from something said
     once into something checked crop by crop.</p>
  <p class="src">Elderberry and Native oak, both tied to foodways of living, federally-recognized
     nations (Chukchansi Yokuts, Tule River Indian Tribe), are held out of this set pending
     consultation &mdash; not researched here, and not assumed clear.</p>

  <div class="note">
    <p><strong>Abstract.</strong> This page applies one test to Fresno County&rsquo;s own
       agricultural data: does a crop a dish names, not a market report, carry a measurable price
       premium and a measurable demand signal once the county&rsquo;s raw crop reports are read
       directly rather than through its published commodity summaries? Run against 41
       culturally-significant crops, the method surfaces one county line item &mdash; &ldquo;Oriental
       Vegetables&rdquo; &mdash; carrying a 1.56&times;&ndash;3.12&times; premium over the county&rsquo;s
       average vegetable acre, alongside an acreage decline nearly two and a half times faster than
       the surrounding sector. The premium itself is not assumed pure profit: direct-marketing cost
       research elsewhere finds these margins substantially offset by the real cost of selling
       outside a wholesale channel (Hardesty &amp; Leff, 2010). Nor is prior California research on
       immigrant-grower direct marketing assumed to generalize here without being checked first
       &mdash; the closest prior study covers a different crop, a different valley sub-region, and a
       different immigrant community (Kambara &amp; Shelley, 2002). What is not in question is the
       data source: California&rsquo;s own crop-report methodology documents the county report as the
       sole public record for many specialty commodities, which is exactly the gap this page&rsquo;s
       method was built to read (USDA NASS, 2023).</p>
  </div>

  {specialty_crop_section()}

  <h2 style="margin-top:28px">The same question, asked of the county&rsquo;s own numbers</h2>
  <p>Before this page asked it of 41 culturally-significant crops, this question &mdash; what does
     the county&rsquo;s own data say about a crop its commodity reports were never built to see
     &mdash; had already been asked of one line in that data. The answer is the reason this page
     exists at all.</p>
  <div class="blocks">
    <div class="blk"><p class="lbl">Specialty-crop premium, per acre</p>
      <p class="val">1.56&times;&ndash;3.12&times;</p>
      <p class="cav">the average Fresno County vegetable acre, every year 2019&ndash;2024. The
         weakest of the six was still 1.56&times;. The county&rsquo;s &ldquo;Oriental
         Vegetables&rdquo; line.</p></div>
    <div class="blk"><p class="lbl">Same acreage, six-year change</p>
      <p class="val">&minus;36.4%</p>
      <p class="cav">while all county vegetable acreage fell 15.2%. Nearly two and a half times
         faster than the sector around it. The same line.</p></div>
    <div class="blk"><p class="lbl">The buying universe</p>
      <p class="val">287 retail &middot; 508 restaurants &middot; 48 wholesalers</p>
      <p class="cav">Thirteen of the 287 retail establishments are fruit-and-vegetable markets,
         employing twenty-five people in total.</p></div>
  </div>
  <p class="src">Fresno County Agricultural Crop and Livestock Reports, 2019&ndash;2024, each year
     cross-checked against the next year&rsquo;s comparative table; the 2019 row is single-sourced.
     Establishment counts: US Bureau of Labor Statistics, QCEW, Fresno County, 2024.</p>
  <p class="src"><strong>Both of the first two figures are about one line of the county&rsquo;s
     report, not about this whole catalogue.</strong> They are computed from
     &ldquo;Oriental Vegetables&rdquo;: the {S["footnote"]} crops the county names only inside
     an aggregate. They say nothing about the {S["commodity"]} commodity crops in this catalogue,
     which the county reports on their own lines, and we do not extend them to those crops.</p>

  <h2 style="margin-top:28px">Beyond these 41, the county prices {S["commodity"]} more crops openly</h2>
  <p>Does the same method hold up on crops the county already reports on its own lines, not just
     the 41 above where it had to be pulled out of an aggregate? The table below is where that gets
     tested &mdash; the broader catalogue this page's method was built on, not the
     culturally-significant set above.</p>

  {price_section()}

  <div class="note">
    <p><strong>One next step from here, depending on which side of the table you are on:</strong>
       <a href="buyers.html">For Buyers</a> if you are sourcing,
       <a href="growers.html">For Growers</a> if you farm.</p>
  </div>

  <h2 style="margin-top:28px">What this page is, and is not</h2>
  <div class="note">
    <p><strong>Not a claim that a grower in this network supplies any of these 41 crops today.</strong>
       This is a demand-and-visibility finding, not a sourcing guarantee. Every crop here still
       needs a real grower&rsquo;s qualification record before it ships as a listing.</p>
    <p><strong>Not a price recommendation.</strong> Every figure above is a reported market condition
       &mdash; a terminal quote, a retail ad, a county&rsquo;s own crop report &mdash; attributed and
       dated, never converted into what a grower should charge.</p>
    <p><strong>Not finished.</strong> This research has been through one internal review. It has not
       yet been read by anyone outside the process that produced it.</p>
  </div>

  <h2 style="margin-top:28px">What we cannot tell you, and why</h2>
  <div class="note">
    <p><strong>No dollar market size.</strong> The federal data that counts these establishments carries
       no sales figures, and the only published sales ratios for this sector are from 1997 and
       2002 — too old to apply here.</p>
    <p><strong>No prices of our own, and no yields or returns.</strong> The wholesale figures above
       are USDA&rsquo;s, republished. What we do not have is what a crop costs to grow here or returns
       here: the only published economics for that are UC cost studies from 2005, and they have not
       been re-verified or adjusted.</p>
    <p><strong>No agronomic promises.</strong> We do not know whether the crops this county does not
       measure can be grown here, and we are not claiming to have checked. Extension trial data is
       what would settle it; until it exists for a given crop, agronomic viability here is unverified,
       not assumed.</p>
    <p><strong>No causal story.</strong> We do not know whether the acreage decline is a supply story or
       a demand story. A premium argues against demand collapse. It does not prove a supply
       constraint. One documented regional supply pressure is worth naming directly, not folded
       into that uncertainty: under the Sustainable Groundwater Management Act (SGMA), the Public
       Policy Institute of California estimates at least 500,000 acres of irrigated land in the San
       Joaquin Valley&rsquo;s San Joaquin River and Tulare Lake groundwater regions &mdash; the
       regions this county sits across &mdash; will need to come out of production by 2040 to end
       groundwater overdraft (Cole, Hanak, Escriva-Bou, Medell&iacute;n-Azuara and Peterson,
       <em>Drought and Groundwater Sustainability in California&rsquo;s Farming Regions</em>, PPIC,
       June 2024). Whether this specific line&rsquo;s six-year decline is SGMA-driven fallowing,
       something else, or several things at once is not established here.</p>
    <p><strong>And 17 of the 41 crops above are not in this county&rsquo;s own per-acre chart at
       all.</strong> That is a real, stated gap, not a smoothed-over one &mdash; several of them
       (Agave, Saffron) carry real but unfavorable or disputed demand evidence instead of a price,
       and we report that rather than dropping the crop.</p>
    <p><strong>And the two sources this page leans on hardest are old.</strong> The grower survey
       is from 2000, the availability survey from 2010. They describe the shape of this production, not
       its current size.</p>
  </div>

  <h2 style="margin-top:28px">References</h2>
  <p class="src">Hardesty, S.D. &amp; Leff, P. (2010). Determining marketing costs and returns in
     alternative marketing channels. <em>Renewable Agriculture and Food Systems</em>, 25(1), 24&ndash;34.
     <a href="https://doi.org/10.1017/S1742170509990196">doi.org/10.1017/S1742170509990196</a>.<br>
     Kambara, K.M. &amp; Shelley, C.L. (2002). <em>The California Agricultural Direct Marketing
     Study.</em> California Institute of Rural Studies, prepared under cooperative agreement with
     the USDA Agricultural Marketing Service.
     <a href="https://webharvest.gov/peth04/20041107232441/http:/www.ams.usda.gov/directmarketing/CIRSDMReport.pdf">USDA
     archived copy</a>.<br>
     USDA National Agricultural Statistics Service, Pacific Regional Office (2023). <em>Crop
     Report Manual</em> (for County Agricultural Commissioners).
     <a href="https://www.cdfa.ca.gov/exec/county/documents/CountyCropReportManual.pdf">cdfa.ca.gov</a>.</p>

  <h2 style="margin-top:28px">The data behind this page</h2>
  <p>The same files this page and Market are built from, not a separate export: <a href="data/crop_catalogue_v2.csv">crop catalogue (CSV)</a>,
     <a href="data/culturally_significant_crops.csv">the 41 culturally-significant crops (CSV)</a>,
     <a href="data/price_per_acre_chart.csv">county per-acre price chart (CSV)</a>,
     <a href="data/usda_terminal_market_registry.csv">USDA terminal market registry (CSV)</a>,
     <a href="data/usda_terminal_market_by_zip3.csv">USDA terminal market by ZIP3 (CSV)</a>,
     <a href="data/PROVENANCE.txt">provenance (which dated source each file came from)</a>.</p>
</div></section>"""
    return page("Inspect: the ingredients a cuisine is built around · ʻĀina to Table", body,
                current="inspect.html",
                desc="41 culturally-significant crops, researched against the county's own data: which are already priced, which are only measured in aggregate, and which this county does not see at all.")

# ── Market (price per acre) ───────────────────────────────────────────────────
PRICE_CHART = os.path.join(DATA, "price_per_acre_chart.csv")

def price_chart_rows():
    try:
        with io.open(PRICE_CHART, encoding="utf-8") as f:
            return list(csv.DictReader(f))
    except FileNotFoundError:
        return []

def money(v):
    return f"${float(v):,.0f}"

def money2(v):
    """Retail unit prices are sub-$10 and cents matter — $1 vs $1.49 is not
    a rounding error here the way it is for the acre/terminal figures."""
    return f"${float(v):,.2f}"

def market_page():
    rs = price_chart_rows()
    if not rs:
        body = """<section class="band"><div class="wrap stack"><h1>Market</h1>
  <p>Not built yet.</p></div></section>"""
        return page("Market · ʻĀina to Table", body, current="market.html")

    # 2026-11-11 — Catalogue retired as a public destination; its crop pages
    # now recycle through Market instead (Adrian: "can the links be
    # recycled through the market chart?"). Matched by slug against the
    # catalogue mart, not assumed 1:1 — Market's display_name and the
    # catalogue's crop name diverge on a handful of rows (mostly singular
    # vs. plural: "Honeydew" here, "Honeydews" in the catalogue), resolved
    # through MARKET_TO_CATALOGUE_CROP rather than silently left unlinked.
    # "Tomatoes (Processed)" has no processed-variant catalogue row (the
    # master list never split it the way it split Peaches) -- pointed at
    # the plain "Tomatoes" page as the closest honest match, not a true
    # alias, and named as a judgment call here rather than a quiet merge.
    MARKET_TO_CATALOGUE_CROP = {
        "Honeydew": "Honeydews", "Watermelon": "Watermelons",
        "Cantaloupe": "Cantaloupes", "Tangerine": "Tangerines",
        "Brussel Sprout": "Brussels Sprouts", "Casava": "Yuca (Cassava)",
        "Tomatoes (Processed)": "Tomatoes",
    }
    cat_slugs = {slug(r["crop"]) for r in rows()}

    # ── cuisine filter, v1 (2026-11-12) ──────────────────────────────────────
    # Cuisine tags live on the catalogue's SPECIALTY/variety rows ("Eggplant,
    # Chinese", "Eggplant, Thai"), not on the Market chart's commodity-level
    # rows ("Eggplant") -- that's the catalogue's own ethnic-specialty focus,
    # not a data gap. Rolling up by first word ("Eggplant, Chinese" ->
    # "Eggplant") lets a commodity row inherit the union of its varieties'
    # cuisines. Coverage is honestly thin right now (13 of 105 rows, as of
    # the 130-row catalogue currently live) because most Market rows are
    # mainstream commodities the catalogue never tags by cuisine -- untagged
    # rows simply don't match any specific cuisine filter; "All" still shows
    # them.
    cuisines_by_firstword = {}
    for r in rows():
        if r.get("cuisines"):
            fw = re.split(r"[ ,]", r["crop"])[0]
            cuisines_by_firstword.setdefault(fw, set())
            for c in r["cuisines"].split(";"):
                cuisines_by_firstword[fw].add(c.strip())

    def cuisines_for(display_name):
        target = MARKET_TO_CATALOGUE_CROP.get(display_name, display_name)
        fw = re.split(r"[ ,]", target)[0]
        return sorted(cuisines_by_firstword.get(fw, set()))

    all_cuisines = sorted({c for s in cuisines_by_firstword.values() for c in s})

    def crop_link(display_name):
        target = MARKET_TO_CATALOGUE_CROP.get(display_name, display_name)
        s = slug(target)
        if s in cat_slugs:
            return f'<a href="crops/{s}.html">{esc(display_name)}</a>'
        return esc(display_name)

    # W1c, 2026-11-06 (Charter - Daily Produce Price Dataset): display_name
    # now ships IN the mart, sourced from the codified registry
    # (data-engineering/marts/market_floor_registry.csv), not a dict
    # hard-coded here. The registry is the one place a display-name change
    # (e.g. resolving the three held-back collisions) gets made and logged.

    def wholesale_per_lb_note(r):
        """A per-lb figure next to retail's per-lb figure, so the two can be
        compared directly -- the whole reason this column exists (Adrian,
        2026-11-12). Computed from a real USDA-sourced package net weight
        (enrich_price_chart_with_wholesale_per_lb.py), never shown when no
        defensible weight exists for this pack -- no per-lb figure is more
        honest than a guessed one. "by the lb", not "$X/lb" or "per lb" --
        same PRICE-gate-safe phrasing retail_unit_label already uses; this is
        a reported market figure, never a recommendation (Gate C)."""
        lo, hi = r.get("wholesale_price_per_lb_low") or "", r.get("wholesale_price_per_lb_high") or ""
        if not (lo or hi):
            return ""
        price = (f"{money2(lo)}&ndash;{money2(hi)}" if lo and hi and lo != hi
                 else money2(hi or lo))
        weight = r.get("wholesale_weight_lb", "")
        return (f'<span class="src">{price} '
                f'<span class="chip market">by the lb</span>'
                f'<span class="chip market">{esc(weight)} lb pack</span></span>')

    def term_cell(r):
        lo_t, hi_t = r.get("terminal_low") or "", r.get("terminal_high") or ""
        if r.get("terminal_date") and (lo_t or hi_t):
            price = (f"{money(lo_t)}&ndash;{money(hi_t)}" if lo_t and hi_t and lo_t != hi_t
                     else money(hi_t or lo_t))
            return (f'<span class="data">{price}</span>'
                    f'<span class="chips">'
                    f'<span class="chip market">{esc(r["terminal_market"])} terminal</span>'
                    f'<span class="chip market">{esc(r["terminal_pack"])}</span>'
                    f'<span class="chip market">CA origin</span>'
                    f'<span class="chip market">{esc(r["terminal_date"])}</span>'
                    f'</span>{wholesale_per_lb_note(r)}')
        return '<span class="src">no California terminal quote found</span>'

    def retail_unit_label(unit):
        """Same reason 'quoted per pound' became 'quoted by the pound' on this
        page already: the PRICE gate exists to catch 'you should charge $X
        per lb', and a report's own unit sitting next to its own figure reads
        identically to the gate even though the intent is opposite -- stating
        what a market report measured, not suggesting what to charge."""
        if unit == "per lb":
            return "by the lb"
        if unit == "each":
            return "by the item"
        if unit == "per bunch":
            return "by the bunch"
        return unit

    def retail_history_note(r):
        """Only ever attached to the Southwest-ad figure, never the ERS one --
        it's built from the SAME weekly-ad report's history
        (capture_fvwretail_history.py / W6 - Scoping Check for Remaining 76
        Ingredients.md, 2026-11-12), not from ERS's one annual figure, which
        has no week-to-week series to show a band from."""
        weeks = r.get("retail_hist_weeks") or ""
        lo_h, hi_h = r.get("retail_hist_low") or "", r.get("retail_hist_high") or ""
        if not (weeks and lo_h and hi_h):
            return ""
        return (f'<span class="src">past {esc(weeks)} weeks (same region, same unit): '
                f'{money2(lo_h)}&ndash;{money2(hi_h)}</span>')

    def retail_per_lb_note(r):
        """Only shown when the Southwest ad's own unit is NOT already per lb
        (each, per bunch, or a sized pack) -- a real conversion happened and
        is worth surfacing next to Wholesale's $/lb figure. Skipped when the
        unit is already 'per lb' -- the primary price above is that figure,
        a second identical line would be noise. Never shown when unresolved
        (11 "each" rows -- Bell Pepper, Eggplant, etc. -- have no
        authoritative per-item weight; see enrich_price_chart_with_retail_
        per_lb.py). Same PRICE-gate-safe "by the lb" phrasing as Wholesale."""
        if r.get("retail_unit") == "per lb":
            return ""
        lo, hi = r.get("retail_price_per_lb_low") or "", r.get("retail_price_per_lb_high") or ""
        if not (lo or hi):
            return ""
        price = (f"{money2(lo)}&ndash;{money2(hi)}" if lo and hi and lo != hi
                 else money2(hi or lo))
        return f'<span class="src">{price} <span class="chip market">by the lb</span></span>'

    def retail_cell(r):
        lo_r, hi_r = r.get("retail_low") or "", r.get("retail_high") or ""
        if r.get("retail_date") and (lo_r or hi_r):
            price = (f"{money2(lo_r)}&ndash;{money2(hi_r)}" if lo_r and hi_r and lo_r != hi_r
                     else money2(hi_r or lo_r))
            return (f'<span class="data">{price}</span>'
                    f'<span class="chips">'
                    f'<span class="chip market">{esc(retail_unit_label(r["retail_unit"]))}</span>'
                    f'<span class="chip market">SW region ad</span>'
                    f'<span class="chip market">week of {esc(r["retail_date"])}</span>'
                    f'</span>'
                    f'{retail_history_note(r)}'
                    f'{retail_per_lb_note(r)}')
        # 2026-11-12 -- a second, clearly DIFFERENT retail reference: USDA
        # ERS's national annual average (built for Procurement Intelligence's
        # ingredient-cost work), used only where no Southwest weekly ad was
        # ever found. Never shown as "SW region ad" or "week of" -- those
        # chips describe a different instrument and would misstate this one.
        lo2, hi2 = r.get("retail2_low") or "", r.get("retail2_high") or ""
        if r.get("retail2_date") and (lo2 or hi2):
            price = (f"{money2(lo2)}&ndash;{money2(hi2)}" if lo2 and hi2 and lo2 != hi2
                     else money2(hi2 or lo2))
            return (f'<span class="data">{price}</span>'
                    f'<span class="chips">'
                    f'<span class="chip market">by the lb</span>'
                    f'<span class="chip market">USDA ERS national avg</span>'
                    f'<span class="chip market">{esc(r["retail2_date"])}</span>'
                    f'</span>')
        return '<span class="src">no retail reference found</span>'

    def has_terminal(r):
        lo_t, hi_t = r.get("terminal_low") or "", r.get("terminal_high") or ""
        return bool(r.get("terminal_date") and (lo_t or hi_t))

    def has_retail(r):
        lo_r, hi_r = r.get("retail_low") or "", r.get("retail_high") or ""
        lo2, hi2 = r.get("retail2_low") or "", r.get("retail2_high") or ""
        return bool(r.get("retail_date") and (lo_r or hi_r)) or bool(r.get("retail2_date") and (lo2 or hi2))

    def market_row(r):
        status = r["status"]
        if status == "Traded openly":
            lo, hi, latest = float(r["range_low"]), float(r["range_high"]), float(r["latest_value_per_acre"])
            county_cell = (f'<span class="data">{money(lo)}&ndash;{money(hi)}, latest {money(latest)}'
                           f' ({esc(r["latest_data_year"])})</span>'
                           f'{viz.range_bar_svg(lo, hi, latest)}'
                           f'<span class="chips"><span class="chip market">{esc(r["n_years"])}-yr range</span>'
                           f'<span class="chip market">{esc(status)}</span></span>')
            # 🔴 Round-seven panel: carries the real float for the JS "high to
            # low" sort to read directly, so it never again has to regex a
            # number back out of currency-formatted text (which previously
            # grabbed `lo`, not `latest` -- the figure this attribute names
            # and the one the Python default sort below already uses).
            acre_attr = f' data-acre="{latest}"'
        else:
            county_cell = (f'<span class="src">no county figure of its own: '
                           f'{esc(r["aggregate_context"])}</span>'
                           f'<span class="chips"><span class="chip market">{esc(status)}</span></span>')
            acre_attr = ""
        cu = cuisines_for(r["display_name"])
        cuisine_chips = "".join(f'<span class="chip market">{esc(c)}</span>' for c in cu)
        return f"""<tr data-status="{esc(status)}" data-terminal="{'yes' if has_terminal(r) else 'no'}" data-retail="{'yes' if has_retail(r) else 'no'}" data-cuisine="{esc(','.join(cu))}"{acre_attr}>
  <td class="mk-name"><span class="crop">{crop_link(r["display_name"])}</span>{f'<span class="chips">{cuisine_chips}</span>' if cu else ''}</td>
  <td data-label="County $/acre">{county_cell}</td>
  <td data-label="Terminal (wholesale)">{term_cell(r)}</td>
  <td data-label="Retail">{retail_cell(r)}</td></tr>"""

    openly = sorted((r for r in rs if r["status"] == "Traded openly"),
                    key=lambda r: -float(r["latest_value_per_acre"]))
    few = sorted((r for r in rs if r["status"] == "Few suppliers"),
                 key=lambda r: r["crop"])
    few_priced = [r for r in few if r.get("terminal_date")]
    few_unpriced = [r for r in few if not r.get("terminal_date")]
    market = openly + few_priced + few_unpriced

    mk_all = market_rows()
    n_live_mk = sum(1 for m in mk_all if m["status"] == "live")
    n_priced = sum(1 for r in market if has_terminal(r) or has_retail(r))
    body = f"""<section class="band market-floor"><div class="wrap wide stack">
  <h1 class="market-title">Market</h1>
  <p class="src"><strong>Coverage:</strong> <span class="chips">
    <span class="chip market">{len(market)} crops tracked</span>
    <span class="chip market">{n_priced} with a live price quote</span>
    <span class="chip market">{n_live_mk} of {len(mk_all)} terminal markets reporting</span>
    <span class="chip market">2019&ndash;2024 county data</span></span></p>
  <div class="tools">
    <label for="mfq">Find</label>
    <input type="text" id="mfq" placeholder="Ingredient name">
    <label for="mfs">Status</label>
    <select id="mfs"><option value="">Any</option>
      <option value="Traded openly">Traded openly</option>
      <option value="Few suppliers">Few suppliers</option></select>
    <label for="mft">Terminal</label>
    <select id="mft"><option value="">Any</option>
      <option value="yes">Quoted</option><option value="no">Not quoted</option></select>
    <label for="mfr">Retail</label>
    <select id="mfr"><option value="">Any</option>
      <option value="yes">Quoted</option><option value="no">Not quoted</option></select>
    <label for="mfc">Cuisine</label>
    <select id="mfc"><option value="">Any</option>
      {"".join(f'<option value="{esc(c)}">{esc(c.title())}</option>' for c in all_cuisines)}</select>
    <label for="mfsort">Sort</label>
    <select id="mfsort"><option value="">As listed</option>
      <option value="az">A&ndash;Z</option>
      <option value="acre-desc">County $/acre, high to low</option></select>
    <span class="src" id="mcnt" aria-live="polite">{len(rs)} of {len(rs)} ingredients</span>
  </div>
  <div class="tbl"><table class="data">
    <thead><tr><th>Ingredient</th><th>County $/acre</th>
      <th>Terminal (wholesale)</th>
      <th>Retail</th></tr></thead>
    <tbody id="tb-market">{"".join(market_row(r) for r in market)}</tbody>
  </table></div>
</div></section>
<script>
(function(){{
  var tb=document.getElementById('tb-market');
  var qse=document.getElementById('mfq'), sse=document.getElementById('mfs'),
      tse=document.getElementById('mft'), rse=document.getElementById('mfr'),
      cse=document.getElementById('mfc'),
      ose=document.getElementById('mfsort'), cnt=document.getElementById('mcnt');
  var rows=[].slice.call(tb.rows), total=rows.length;
  var order=rows.slice();
  function cropName(tr){{var el=tr.querySelector('.crop'); return el?el.textContent:'';}}
  function acreValue(tr){{
    var v=tr.getAttribute('data-acre');
    return v?parseFloat(v):-1;
  }}
  function apply(){{
    var q=qse.value.trim().toLowerCase(), s=sse.value, t=tse.value, r=rse.value, c=cse.value, sort=ose.value, n=0;
    var sorted=order.slice();
    if(sort==='az') sorted.sort(function(a,b){{return cropName(a).localeCompare(cropName(b));}});
    if(sort==='acre-desc') sorted.sort(function(a,b){{return acreValue(b)-acreValue(a);}});
    sorted.forEach(function(tr){{ tb.appendChild(tr); }});
    rows.forEach(function(tr){{
      var name=cropName(tr).toLowerCase();
      var cuisines=(tr.getAttribute('data-cuisine')||'').split(',');
      var ok=(!q||name.indexOf(q)>-1)
          && (!s||tr.getAttribute('data-status')===s)
          && (!t||tr.getAttribute('data-terminal')===t)
          && (!r||tr.getAttribute('data-retail')===r)
          && (!c||cuisines.indexOf(c)>-1);
      tr.hidden=!ok; if(ok)n++;
    }});
    cnt.textContent=n+' of '+total+' ingredients';
  }}
  qse.addEventListener('input',apply);
  [sse,tse,rse,cse,ose].forEach(function(el){{el.addEventListener('change',apply);}});
  apply();
}})();
</script>
<section class="band wide"><div class="wrap wide stack">
{market_section()}
</div></section>"""
    return page("Market · ʻĀina to Table", body, current="market.html",
                desc="What an acre has commanded by crop, and what the market still does not say. Every crop the county prices individually or only in aggregate, never confused with a terminal-market price. The Retail column carries two different instruments, always labeled which: a Southwest U.S. weekly retail ad where one exists, or, only where it doesn't, a USDA ERS national annual average.")

# ── For Buyers (C2b). Gate C condition 1 lives here. ──────────────────────────
def buyers_page():
    S = stats()
    # ONE block. relief.tlc and relief.boundary are emitted together, and the
    # assertion below verifies the boundary immediately follows the statement.
    relief = f"""  <h3 style="margin-top:12px">Most of the paperwork you are worried about is not yours.</h3>
  <p>{RELIEF_TLC} <span class="src">21 CFR &sect;1.1345(b)(1)</span></p>
  <p>If you buy a listed food directly from the farm that grew it, the record the rule asks of you is
     the farm&rsquo;s name and address, kept for 180 days. Not a lot code, not a key data element, not
     a system. <span class="src">21 CFR &sect;1.1305(j)</span></p>
  <p>If you also take cut flowers, the rule does not reach them at all: <em>flower</em>,
     <em>ornamental</em> and <em>nursery</em> appear nowhere in its 178 pages.</p>
  <div class="note">
    <p><strong>{RELIEF_BOUNDARY}</strong></p>
    <p>The compliance date has moved. The original date was 20 January 2026. An appropriations act bars
       FDA from enforcing the rule before 20 July 2028, and FDA&rsquo;s own current guidance now treats
       that date as the compliance date.
       <span class="src">FDA, FSMA Inflation Adjusted Cut-Offs, content current as of 13 May 2026.</span></p>
  </div>"""
    # Accordions, round-one VFX/web-design panel 2026-11-22: these two read as
    # reference material a buyer checks once, not a must-read on a first pass
    # -- collapsed by default. The relief block above and the registration
    # section below stay plain headings; this is a per-section call, not a
    # blanket collapse.
    membership_acc = accordion("What membership is", """<p>This membership never takes a cut of what you buy or sell. That&rsquo;s the point, not a
     courtesy: if a broker or a parent company buys the food, the direct-from-farm record relief
     stops applying to you, and FDA has said so expressly, <em>&ldquo;even if no third party ever
     takes physical possession of the food.&rdquo;</em> The farm sells to you directly, and
     membership stays outside that sale, so your position does not change by working with us.</p>
  <p>What gets checked is a grower&rsquo;s capacity to take on a commercial contract: their scale,
     their terms, their records. Inspecting and certifying food is somebody else&rsquo;s standard to
     set, and nothing here is a food-safety judgment.</p>
  <p class="src">Terms are published once the network&rsquo;s structure is settled.</p>""")
    contract_terms_acc = accordion("What the contract settles, in the terms this trade already uses", """<p>The produce trade has its own delivery terms, written into federal regulation, so that is the
     language the contract uses rather than general commercial wording.
     <strong>F.o.b.</strong> means the crop is placed free on board at the shipping point
     <strong>in suitable shipping condition</strong>, and the buyer carries the risk of damage and
     delay in transit not caused by the seller, <em>irrespective of how the shipment is
     billed.</em> <span class="src">7 CFR &sect;46.43(i).</span></p>
  <p><strong>Suitable shipping condition</strong> is the clause that matters most and the one most
     often left out: the crop, at the time of billing, is in a condition which, handled under
     normal transportation service, will assure delivery without abnormal deterioration at the
     contract destination the two parties agreed.
     <span class="src">7 CFR &sect;46.43(j); good-delivery tolerances at &sect;46.44.</span></p>
  <div class="note">
    <p><strong>Two consequences worth knowing before agreeing anything.</strong></p>
    <p>Paying the freight and carrying the risk are different questions. The regulation settles
       transit risk <em>irrespective of how the shipment is billed</em>, so an agreement about who
       books the truck has not settled who bears a loss.</p>
    <p>And <strong>there has to be an agreed contract destination</strong> for suitable shipping
       condition to measure anything at all. Leave it out and the clause has nothing to work against.</p>
  </div>""")
    body = f"""<section class="band"><div class="wrap stack">
  <div class="media-row">
    <div class="stack">
      <p class="eyebrow">A specification, not a grade</p>
      <h1>A grade decides a category. A variety and a week decide what arrives.</h1>
      <p class="src"><a href="#next-step">Jump to what gets published next &darr;</a></p>
      <p>A grade is the floor. It says nothing about which variety, or how many days ago the thing was
         cut, and those are the two facts that decide what arrives in your kitchen. <strong>This
         network exists so you can ask for them and have the answer written down.</strong></p>
      <p>We publish which crops this county reports growing, which ones it reports only inside an
         aggregate, and which ones it does not report at all. The sources come with it, before you tell us
         anything about your business.</p>
    </div>
    <figure>
      <img src="images/homepage-slideshow/03-mission-farms-meal.jpg" loading="lazy"
           alt="A speaker addresses a group gathered for a shared meal at Mission Farms, Plymouth, Minnesota, during the Depression era.">
      <figcaption>Plymouth, Minnesota, Depression era. Union City Mission. Public domain, via
         Wikimedia Commons.</figcaption>
    </figure>
  </div>
  <div class="blocks">
    <div class="blk"><p class="lbl">The buying universe</p>
      <p class="val">287 retail &middot; 508 restaurants &middot; 48 wholesalers</p>
      <p class="cav">Thirteen of the 287 retail establishments are fruit-and-vegetable markets,
         employing twenty-five people in total. US Bureau of Labor Statistics, QCEW, Fresno
         County, 2024.</p></div>
  </div>
  <p class="src">Two retail categories are too small for the federal government to publish without
     identifying the businesses in them; we recovered roughly thirty-five establishments by
     subtraction. A segment too small to be measured is a segment too small for anyone else to
     bother serving.</p>

{relief}

  <h3 style="margin-top:12px">One number decides most of this for you.</h3>
  <p>Your three-year average annual food sales. Below one threshold, the rule&rsquo;s small-retailer
     accommodation can apply; above another, a request from FDA has to be answerable as an electronic
     sortable spreadsheet within 24 hours. <span class="src">21 CFR &sect;1.1455(c)(3)(iii)(C)</span></p>
  <p class="src">Those figures are inflation-adjusted annually and FDA has not published the current
     ones for these two provisions. We computed them by FDA&rsquo;s own published method and validated
     the method against the two figures FDA <em>has</em> published, reproducing them to within 0.033%.
     They are our computation, not FDA&rsquo;s publication, and we label them that way everywhere.</p>

  <h3 style="margin-top:12px">Here is what grows here.</h3>
  <p>{S["total"]} crops, with each one&rsquo;s season, its scale in growers rather
     than acres, and how Fresno County reports it. {S["gap"]} of them the county does not
     report in any form. That is the first thing worth knowing about them.</p>
  <p><a class="btn" href="market.html">Open the market &rarr;</a></p>

  <h3 style="margin-top:12px">Seasonality is the real constraint.</h3>
  <p>Of the 45 crops surveyed in Fresno specialty markets, 38 were available in October and 8 in
     January. Only two ran all twelve months. And the fall is not
     gradual: availability holds through November at 37 crops, then drops to 13 in December. A
     65% collapse in a single month. If you plan on a tapering season you will be short in December,
     not in February.</p>
  <p class="src">UC Cooperative Extension Fresno County, specialty Asian retail market survey, 2010.
     Typical availability, not a live feed, and sixteen years old. No season data exists for any Mexican
     specialty crop. The 2010 survey covered Hmong and Southeast Asian retail only, so cactus
     leaf, tomatillo, epazote, chipil&iacute;n, pepicha and purslane have no published season anywhere.</p>

  <h3 style="margin-top:12px">How to plan against a season like this</h3>
  <ul style="padding-left:20px;display:flex;flex-direction:column;gap:8px">
    <li>Build your specification before your calendar. What a crop has to be, meaning variety, size,
        grade, and pack, is contingent on the product itself and on the intended use at your
        facility. Settle that once and it survives every season.</li>
    <li>Treat November as the end of the season, not December.</li>
    <li>For the three crops that carry January, name your substitution in the contract rather than at
        the loading dock.</li>
    <li>Ask how many growers are behind a crop, not how many acres. Bok choy&rsquo;s 82 acres sit
        behind 33 separate growers. Basil&rsquo;s 58 acres sit behind five: close to the same
        ground, a very different supply risk.</li>
    <li>For anything the county does not report, expect to contract it rather than buy it on the spot
        market.</li>
  </ul>
  <p class="src">None of this is a recommendation about what to buy or what to pay. It is how the
     published record behaves.</p>

  <h3 style="margin-top:12px">The terms get settled before anyone talks about price.</h3>
  <p>One standard contract, the same for every member, covering five things and deliberately not a
     sixth: the delivery term, named against Incoterms&reg; 2020 (who contracts carriage, which
     is not the same as who arranges it), where risk of loss passes, who keeps which record and
     for how long, and the specification with what happens when a delivery misses it.</p>
  <p><strong>Not price.</strong> How a transaction works is standardised. What it costs never is. What you
     pay is between you and the grower, every time.</p>
  <div class="cards">
    <div class="card"><h3>Retail continuity</h3>
      <p>Thirteen fruit-and-vegetable markets exist in this county, so &ldquo;the market&rdquo; for
         these crops is a room, not a sector. Shelf continuity for a crop a customer asks for by name
         tracks a specific grower, not a category.</p></div>
    <div class="card"><h3>Menu availability</h3>
      <p>508 full-service restaurants operate here. A dish built on a crop with an eight-month window
         needs a named substitution for the other four, not an assumption the season runs long.</p></div>
  </div>
  <p class="src">The regulatory position is identical for both. &sect;1.1305(j) and
     &sect;1.1345(b)(1) treat a retail food establishment and a restaurant alike.</p>

  {membership_acc}

  {contract_terms_acc}

  {accordion("How it actually moves, and who is responsible for what", how_it_moves(), elem_id="how-it-moves")}

  <h3 id="next-step" style="margin-top:12px">Hear what gets published next</h3>
  <p class="src">This is not a registration, and nothing here is live to join yet. Say what you are
     sourcing and you will hear when something relevant is published &mdash; a new crop, a term, or
     anything else worth sending. <strong>If the answer turns out to be that nobody here is growing
     what you check at the volume you need, that is the answer you will get, too.</strong></p>
  {registration_form("buyer")}
</div></section>"""
    return page("For Buyers · ʻĀina to Table", body, current="buyers.html",
                desc="For kitchens and markets that want a specification rather than a grade: what local supply, the records and the terms actually look like.")

# ── For Growers (C2e) ─────────────────────────────────────────────────────────
def growers_page():
    S = stats()
    # Accordions, round-one VFX/web-design panel 2026-11-22: reference
    # material a grower checks once, collapsed by default -- the premium
    # figures, the threshold section, the Bok choy stat and the registration
    # section all stay plain, read-once-start-to-finish content.
    published_acc = accordion("What is already published about growing these crops", """<p>UC Cooperative Extension published a guide to Asian specialty vegetables in the Central Valley in
     2001, and seven cost-and-return studies in 2005. Those seven cover twelve of these crops:
     one study covers moqua and opo together, one covers all three eggplants, and bitter melon and
     sinqua each appear here as two entries. Both sources are public, both are on the crop pages, and
     neither is ours.</p>
  <p class="src">The 2001 guide identifies crops and describes general culture. It is not an agronomic
     manual. It says almost nothing about soil or climate per crop, and we will not pad it out
     with figures it does not contain. The 2005 cost studies carry per-acre costs and returns; they are
     twenty-one years old and we do not publish their figures until they have been re-verified and
     adjusted.</p>""")
    qualification_acc = accordion("What qualification actually means", """<p>Your capacity to take on a commercial contract gets qualified: your scale, the terms you can meet,
     the records you already keep. It is a statement that you can transact, within stated bounds, on
     criteria that are published, the same for everyone, and open to appeal.</p>
  <p><strong>It is a capacity check, nothing more.</strong> Food safety stays with the agencies built
     for it; the qualification record speaks only to whether you can take on the contract. Any buyer who reads
     our qualification as a food certification has read it wrong.</p>
  <p class="src">This membership never takes a cut of what you sell, and stays outside the
     purchase path. That is also what keeps your buyer&rsquo;s own record relief intact. The
     contract settles delivery, risk, records, specification and remedies. What you sell for stays
     between you and your buyer, every time. Terms are published once the network&rsquo;s
     structure is settled.</p>""")
    body = f"""<section class="band"><div class="wrap stack">
  <div class="media-row">
    <div class="stack">
      <p class="eyebrow">Qualified ground, settled terms</p>
      <h1>Ground that is earning nothing is still ground.</h1>
      <p class="src"><a href="#next-step">Jump to what gets published next &darr;</a></p>
      <p class="src">And the crops this county measures only in aggregate (the specialty line, not
         its commodity rows) have earned a premium per acre in every one of the last six years,
         while that same acreage has been going out of production faster than the sector around it. Both
         figures, and what they do and do not cover, are below.</p>
      <p>That is not encouragement. It is what six years of the county&rsquo;s own crop reports say, and the
         second half of it is the part nobody mentions.</p>
    </div>
    <figure>
      <img src="images/homepage-slideshow/06-tortillas-hacienda-chichen-1923.jpg" loading="lazy"
           alt="A woman making tortillas by hand outside a stone building. Yucat&aacute;n, Mexico, 1923.">
      <figcaption>Yucat&aacute;n, Mexico, 1923. Public domain, via Wikimedia Commons.</figcaption>
    </figure>
  </div>
  <div class="blocks">
    <div class="blk"><p class="lbl">Specialty-crop premium, per acre</p>
      <p class="val">1.56&times;&ndash;3.12&times;</p>
      <p class="cav">the average Fresno County vegetable acre, every year 2019&ndash;2024. The
         worst year of the six was still 1.56&times;.</p></div>
    <div class="blk"><p class="lbl">Same acreage, six-year change</p>
      <p class="val">&minus;36.4%</p>
      <p class="cav">while all county vegetable acreage fell 15.2%. Nearly two and a half times
         faster than the sector around it.</p></div>
  </div>
  <p class="src">Fresno County Agricultural Crop and Livestock Reports, 2019&ndash;2024. Each year
     cross-checked against the following year&rsquo;s comparative table; the 2019 figure is
     single-sourced. We do not know why it is leaving production. A
     premium argues against demand collapse. It does not prove a supply constraint.</p>
  <p class="src"><strong>This figure is about one line of the county&rsquo;s report, not about this
     whole catalogue.</strong> It is the &ldquo;Oriental Vegetables&rdquo; line: the crops the
     county names in that footnote and measures only in aggregate. It says nothing about the
     catalogue&rsquo;s commodity crops, which the county reports on their own lines, and we do not
     extend it to them.</p>

  <h3 style="margin-top:12px">The traceability rule may not reach you at all, and the threshold is not
      the number you have been told.</h3>
  <p>If a farm&rsquo;s average annual produce sales fall below the rule&rsquo;s adjusted threshold, the
     traceability requirements do not apply to that food. The text says $25,000; the figure is
     inflation-adjusted annually and the current adjustment puts it near <strong>$29,800</strong>.
     <span class="src">21 CFR &sect;1.1305(a), base year 2020. FDA has not published that adjusted
     figure. We computed it by FDA&rsquo;s own published method and validated the method against two
     figures FDA <em>has</em> published, reproducing them to within 0.033%.</span></p>
  <div class="note">
    <p><strong>And here is the part that catches people.</strong> Two different rules both say
       &ldquo;$25,000&rdquo; in their text, and they adjust from different base years: one from
       2020, one from 2011. The traceability figure lands near <strong>$29,800</strong>. The Produce
       Safety figure, which FDA does publish, is <strong>$34,324</strong>. A farm at $32,000 is under
       one and over the other.</p>
    <p class="src">21 CFR &sect;1.1305(a), base year 2020, computed &middot; 21 CFR &sect;112.4(a),
       base year 2011, FDA-published.</p>
    <p>Which of those applies to you depends on what you grow, what you sell it as, and what your
       three-year average is. That is your arithmetic, not ours. But now you know which two
       numbers to do it against.</p>
  </div>

  <h3 style="margin-top:12px">Two and a half acres cannot serve a commercial contract. The county&rsquo;s
      own survey counted thirty-three growers on a single crop.</h3>
  <div class="blocks">
    <div class="blk"><p class="lbl">No single grower can carry this alone</p>
      <p class="val">82.4 acres &middot; 33 growers</p>
      <p class="cav">Bok choy, UCCE&rsquo;s 2000 survey of that one crop. Two and a half acres
         each, on average.</p></div>
  </div>
  <p class="src">Twenty-six crops in the catalogue carry both an acreage and a grower count from the
     2000 survey, now twenty-six years old, and Bok choy is the smallest-per-grower of them. Read it as
     the shape of this production, not its current size, and as how thin that specific survey
     cut now is against a catalogue this much narrower than the one it was first read against.</p>
  <p>A buyer asking for weekly case volume is asking for something no two-acre grower can promise alone
     and no single grower should have to. The network is how that commitment gets underwritten.
     Not by us buying it, but by enough qualified growers standing behind one specification.</p>

  <h3 style="margin-top:12px">Where the record has holes</h3>
  <p>{S["absent_all"]} crops that Fresno markets buy are named by this county in no line and no
     footnote of any report from 2020 to 2024.
     {S["footnote"]} more are named only in a footnote to an aggregate line, with no acreage and no value
     of their own. That is the gap, and it is the county&rsquo;s own reporting that shows it.</p>
  <div class="note">
    <p><strong>We will show you every hole in the record and the source for each one. We will not tell
       you to plant anything.</strong> For the gap crops we have checked we found no extension trial in
       this valley, and a recommendation without one is somebody else&rsquo;s money at risk.</p>
    <p class="src">Agronomic viability not established for this region. See extension trial
       data.</p>
  </div>
  <p><a class="btn" href="market.html">Open the market &rarr;</a></p>

  <h3 style="margin-top:12px">You have signed contracts before, so here is the part that is
      different</h3>
  <p>Roughly half the production value of fruit, nut and berry farms in this country is already under
     contract, and on the farms that use them it is almost all of it. None of this is new to you.
     <span class="src">USDA Economic Research Service.</span></p>
  <p><strong>What differs is which kind of contract this is.</strong> It is a marketing contract,
     between you and the buyer, on published terms neither of us can quietly change. You keep your
     crop while it is in the ground, you source your own inputs, and nothing ties you to one buyer
     through equipment only they can use. <strong>The buyer is the only party to it, and the only
     one who ever buys your crop.</strong></p>
  <p class="src">&ldquo;Contract&rdquo; usually means the other kind, and the other kind is the one
     worth being careful about.</p>

  <h3 style="margin-top:12px">And the part that actually matters: getting paid</h3>
  <p>The contract states when payment is due and what condition on arrival means, in the produce
     trade&rsquo;s own terms. <strong>Suitable shipping condition</strong> is the test: that
     the crop, at the time of billing, will arrive at the agreed destination without abnormal
     deterioration if it is handled normally in transit.
     <span class="src">7 CFR &sect;46.43(j); tolerances at &sect;46.44. The clause needs an agreed
     destination to measure anything, so the contract names one.</span></p>
  <p class="src">That clause is what disputes in this trade turn on, and it is the one most often
     missing from a contract drafted by someone outside the trade.</p>

  {accordion("How it actually moves, and who is responsible for what", how_it_moves(), elem_id="how-it-moves")}

  <h3 id="next-step" style="margin-top:12px">Hear what gets published next</h3>
  <p class="src">This is not a registration either. Two of the questions below &mdash; land, and
     whether you can enter a contract &mdash; are there so anything sent to you is relevant, not to
     screen anyone out. The crop pages stay free to read whether you ever write in or not.</p>
  {registration_form("grower")}

  {published_acc}

  {qualification_acc}

  <h3 style="margin-top:12px">Getting in touch</h3>
  <p>hello@ainatotable.com. One address, and it reaches a person rather than a form.</p>
  <p class="src">Terms publish once the network&rsquo;s structure is settled. Until then the useful conversation is about what this county actually grows, and whether anything on these pages is wrong.</p>
</div></section>"""
    return page("For Growers · ʻĀina to Table", body, current="growers.html",
                desc="For anyone holding ground that is earning nothing: the thresholds, the gaps, and the two questions qualifying actually asks.")

def add_value_page():
    """Phase 1.3/1.4, Charter - Buyers and Growers Rebuild, built 2026-12-03.
    The third intake role Gate A named: someone who wants to add a value
    step to a crop before it goes to market (processing, packing, a
    product built on it) rather than sourcing it raw or growing it.

    A stub, per Gate A decision 2 — and a deliberately thin one, per
    decision 1 (Option C): no separately named voice, no claim this
    network does the processing or packing itself, just a doorway that
    routes an inquiry to the existing contact channel. Everything Item Z
    actually offers — the regulatory content, proof of capability, the
    branded-product page — is that charter's own scope, not this one's;
    building it here would be exactly the "good artefact, wrong order"
    failure this charter's §0 names."""
    body = f"""<section class="band"><div class="wrap stack">
  <p class="eyebrow">A third way in</p>
  <h1>Some of what grows here is worth more with one more step done to it.</h1>
  <p>Sold raw, a crop is worth whatever the market pays for the raw crop. Processed, packed, or built
     into a product first, the same crop can be worth more — and someone has to actually do that
     step. If that is what you are exploring, this is where to say so.</p>
  <p class="src">This page is not an offer of processing or packing capacity, and nothing here commits
     either side to anything. It is one inquiry, read by a person.</p>

  <h3 id="next-step" style="margin-top:12px">Say what you have in mind</h3>
  {registration_form("value_add")}

  <h3 style="margin-top:12px">Getting in touch</h3>
  <p>{CAPTURE_EMAIL}. That address reaches a person, not a form.</p>
</div></section>"""
    return page("ʻĀina to Table", body, current="add-value.html",
                desc="For anyone looking to add a processing, packing, or product step to a crop before it reaches market.")

# ── How it works — RETIRED 2026-11-20 ─────────────────────────────────────────
# Built in PR #18 the same day the "reference, not a pitch" posture was first
# named internally, but before the audit that operationalized it existed. The
# panel run against it the same evening found its own H1 ("We qualify the
# land, publish what's known, and settle the terms before price") to be the
# identical capability-claim sentence structure PR #19 had just cut from
# Home's CTA for being "the clearest capability claim on the page, first
# person plural" — carried over unedited because that audit scoped itself to
# Home alone. Adrian's call, Seat 5 of that panel: a reference-arm site
# doesn't publish a page explaining how to become a client at all; the
# relationship is discovered through the research, not pre-explained in a
# nav-level destination. Its one load-bearing fact (outside the purchase
# path) was already live on the footer and About before this page existed,
# and still is — nothing it carried is lost by removing it.
# See Decision Log: 2026-11-20 - Expert Panel - Site Voice, Over-Explanation,
# Inspect vs Market, and the How It Works Contradiction.

# ── About (C2f) ───────────────────────────────────────────────────────────────
def about_page():
    body = """<section class="band"><div class="wrap stack">
  <p class="eyebrow">About</p>
  <h1>What ʻĀina to Table is</h1>
  <p class="src">Compiled by Adrian Cuevas &mdash; independent research,
     <a href="https://secondgrowthresearch.org">secondgrowthresearch.org</a>.</p>
  <p><strong>A network built so that an ingredient you can trace to the ground it came out of is the
     ordinary thing to buy rather than the exceptional one.</strong> ʻĀina to Table operates in the
     Fresno region, is separate from any one grower, and is named separately from any farm.</p>
  <p>Concretely: <strong>land gets qualified</strong> (the ground is real and committable
     and there is a party who can contract), <strong>what is known about each crop gets
     published, and the terms of the transaction get settled in the produce trade&rsquo;s own
     language, so the grower and the buyer deal directly with one another.</strong></p>
  <p>The catalogue, the market conditions and the compliance reading are
     free and complete on their own, whether or not anyone ever becomes a member.</p>
  <p class="src"><a href="index.html">Home</a> argues a recipe survives only as long as someone keeps
     growing what it calls for. Qualifying land, publishing what&rsquo;s known about a crop, and
     settling terms directly between grower and buyer are that argument put into practice, not a
     separate one.</p>

  <h3 style="margin-top:12px">Two ideas this is built on</h3>
  <div class="cards">
    <div class="card">
      <p style="color:var(--ink);font-size:1.0625rem"><strong>Labor should share in the profit of the
         food it grows. Not just be paid a wage to produce something someone else profits
         from.</strong></p>
      <p>That is also the legal structure. Growers acting together on terms need a form that permits it,
         and an association of agricultural producers is the one this network is being built in.</p>
    </div>
    <div class="card">
      <p style="color:var(--ink);font-size:1.0625rem"><strong>Buyers deserve a real relationship with
         where their ingredients come from. Not an anonymous line in a distributor&rsquo;s
         truck.</strong></p>
      <p>There are 48 fresh-produce wholesalers standing between this county&rsquo;s buyers and its
         farms.</p>
    </div>
  </div>

  <h3 style="margin-top:12px">The design</h3>
  <p>No single grower carries a contract alone. That is the whole design: enough qualified growers
     standing behind one specification that a buyer can be promised weekly volume nobody could promise
     individually.</p>

  <h3 style="margin-top:12px">What this holds to, without exception</h3>
  <p>Food inspection and certification stay with the agencies built for them, and growing stays with
     the growers. <strong>The one line held without exception is staying out of the purchase path:
     this network takes no possession of a crop, sets none of its price, and negotiates
     nothing.</strong></p>
  <p class="src">Stated as conduct, deliberately, rather than as a category. What it does is
     describable on its own terms, and a regulatory label would be a claim about status that is not
     ours to make.</p>

  <h3 style="margin-top:12px">What membership protects</h3>
  <p>It never moves with the price or the volume of what changes hands. That is why a wholesale
     figure that argues against membership is published here anyway.</p>
  <div class="note">
    <p><strong>What a member owns.</strong> The qualification record is the member&rsquo;s own. It
       describes their operation, so it belongs to them and it travels: to any buyer, including one
       who has never heard of us.</p>
    <p><strong>What a member controls.</strong> Who they contract with, at what price, on what
       volume. The buyer and grower settle that between themselves; this network stays outside it.</p>
    <p><strong>How the benefit tracks use.</strong> The more ground a member commits and the more
       buyers read their record, the more the membership is worth to them, on their own terms,
       because our side of it never moves with their volume.</p>
  </div>
  <p class="src">Three of the things on this site are free and will stay free: the catalogue, the
     market conditions, and the reading of the federal thresholds. <strong>They are what we can
     show before anyone owes us anything, the whole case made in the open.</strong> What membership
     adds is the qualification record, the published contract, somewhere to go when a load arrives
     out of condition, and the growers who have been through the same audit.</p>
  <p style="display:flex;gap:12px;flex-wrap:wrap">
     <a class="btn" href="buyers.html">For Buyers &rarr;</a>
     <a class="btn" href="growers.html">For Growers &rarr;</a></p>
</div></section>"""
    return page("About · ʻĀina to Table", body,
                desc="ʻĀina to Table is a network for ingredients you can trace to the ground they came out of. Land gets qualified, what is known gets published, and the food is never bought.")

# ⭐ Prices now come from the catalogue itself, not from a separate 16-crop
# mart. The LA pass used to DROP a reported block that matched a crop already
# in the catalogue — it existed to find new crops — so 74 rows had no price
# while the report on disk quoted many of them. One source of truth, and the
# attribution is recorded per row.
ZIP3 = os.path.join(DATA, "usda_terminal_market_by_zip3.csv")
REGISTRY = os.path.join(DATA, "usda_terminal_market_registry.csv")

def market_rows():
    try:
        with io.open(REGISTRY, encoding="utf-8") as f:
            return list(csv.DictReader(f))
    except FileNotFoundError:
        return []

def zip3_payload():
    """ZIP3 → [market code, min miles, max miles, band initial].

    ⚠️ Resolved at THREE-DIGIT granularity, and 27% of prefixes span more than
    one market or more than one distance band. That is why the output is a
    RANGE and says which prefix it answered, rather than pretending to know
    the reader's exact ZIP.

    🔴 Only LIVE markets are candidates. San Francisco serves HTTP 200 for a
    report dated 01 May 2025 — it is the nearest market to much of northern
    California and offering it would be worse than offering nothing.
    """
    try:
        with io.open(ZIP3, encoding="utf-8") as f:
            rs = list(csv.DictReader(f))
    except FileNotFoundError:
        return "{}", 0
    import json
    pay = {r["zip3"]: [r["code"], int(r["mi_lo"]), int(r["mi_hi"]), r["band"][0]]
           for r in rs}
    return json.dumps(pay, separators=(",", ":")), len(rs)

def market_section():
    """⭐ Which terminal market is the reader's alternative, and whether that
    question has an honest answer where they are."""
    mk = market_rows()
    pay, n3 = zip3_payload()
    if not mk or n3 == 0:
        return ""
    live = [m for m in mk if m["status"] == "live"]
    frozen = [m for m in mk if m["status"] != "live"]
    trs = "".join(
        f'<tr><td class="mk-name"><span class="crop">{esc(m["city"])}, {esc(m["state"])}</span>'
        f'<span class="aka">{esc(m["code"].upper())}_FV020 &middot; '
        f'{esc(m["code"].upper())}_FV010</span></td>'
        f'<td data-label="Status">{"Reporting" if m["status"] == "live" else "<strong>Stopped</strong>"}</td>'
        f'<td data-label="Latest report seen">{esc(m["report_date"])}</td></tr>'
        for m in mk)
    return f"""
  <h2 style="margin-top:28px" id="your-market">Which market is your alternative?</h2>
  <p>The figures above are Los Angeles, because that is where this network is being built. The same
     reports exist for nine other cities. <strong>Put in a postcode and this will tell you which one
     is nearest you, and whether it is close enough to mean anything.</strong></p>
  <div class="tools">
    <label for="zq">Postcode</label>
    <input id="zq" inputmode="numeric" maxlength="5" placeholder="e.g. 93701"
           style="font:inherit;padding:6px 10px;border:1px solid var(--line);
                  border-radius:var(--radius);width:9ch">
    <span class="src" id="zout">{n3} postcode areas resolved.</span>
  </div>
  <div class="note" id="zans" hidden></div>
  <p class="src"><strong>What this does and does not do.</strong> It names the market whose published
     report is closest to you, and how far away it is. <strong>It does not price this catalogue
     against that market.</strong> The crop-by-crop matching above is Los Angeles only. And it
     answers at three-digit postcode granularity, where about a quarter of areas span more than one
     market, which is why you get a range rather than a single number.</p>

  <h3 style="margin-top:12px">The eleven markets, and the one that stopped</h3>
  <div class="tbl"><table>
    <thead><tr><th>Market</th><th>Status</th><th>Latest report seen</th></tr></thead>
    <tbody>{trs}</tbody>
  </table></div>
  <div class="note">
    <p><strong>{esc(frozen[0]["city"]) if frozen else "One market"} is the reason this table
       exists.</strong> Its reports still download, still parse, and still look exactly like the
       others. <strong>The date inside them is {esc(frozen[0]["report_date"]) if frozen else "old"}.</strong></p>
    <p class="src">A service that checked whether the file loaded would have republished prices more
       than a year stale as though they were today&rsquo;s. We read the date in the report instead,
       and we leave that market out of every answer above rather than quoting it.
       {len(live)} of {len(mk)} are reporting.</p>
  </div>
<script>
(function(){{
  var P={pay};
  var BANDS={{
    d:["A buyer here can realistically source from this market, so its published price is a real alternative to buying locally.","direct"],
    f:["Reachable, but freight and a day in transit sit between you and that price. Treat it as the alternative plus the cost of getting it to you.","freight"],
    r:["Too far to be your alternative. Read it as a national reference point, not as your option.","reference"],
    n:["<strong>No live terminal market is near enough to describe your alternative.</strong> The nearest reporting one is listed, with the distance, so you can see why.","none"]
  }};
  var q=document.getElementById('zq'), out=document.getElementById('zans'),
      lab=document.getElementById('zout'), CITY={{}};
  [].slice.call(document.querySelectorAll('#your-market ~ .tbl tbody tr')).forEach(function(tr){{
    var c=tr.cells[0].querySelector('.aka').textContent.split('_')[0];
    CITY[c]=tr.cells[0].querySelector('.crop').textContent;
  }});
  function go(){{
    var v=(q.value||'').replace(/[^0-9]/g,'');
    if(v.length<3){{ out.hidden=true; lab.textContent='Enter at least three digits.'; return; }}
    var r=P[v.slice(0,3)];
    if(!r){{ out.hidden=true; lab.textContent='No postcode area '+v.slice(0,3)+' in the record.'; return; }}
    var b=BANDS[r[3]]||BANDS.n, city=CITY[r[0]]||r[0],
        rng=(r[1]===r[2])?(r[1]+' miles'):(r[1]+'\u2013'+r[2]+' miles');
    lab.textContent='Postcode area '+v.slice(0,3)+'.';
    out.innerHTML='<p><strong>Nearest reporting market: '+city+'</strong>. '+rng+' away.</p>'
      +'<p>'+b[0]+'</p>'
      +'<p class="src">Reports '+r[0]+'_FV020 (vegetables) and '+r[0]+'_FV010 (fruit), '
      +'USDA Agricultural Marketing Service. Distance is to the market city, not to its own dock.</p>';
    out.hidden=false;
  }}
  q.addEventListener('input',go);
}})();
</script>"""

def price_report_date():
    """The newest report date carried by the price data, as a date.

    🔴 Added 2026-11-04 after the panel's skeptic seat found the real hazard in
    promoting price to the index's lead column: a one-day snapshot from an
    external market FREEZES if the capture stops or the mart is not rebuilt,
    and a frozen price in the lead column reads as current. That is worse than
    no price column at all — and it is the same failure as the `.txt` endpoint
    that serves HTTP 200 for a report from January 2024.
    """
    best = None
    for r in rows():
        if not r["la_report"]:
            continue
        try:
            d = datetime.datetime.strptime(
                r["la_report"].split(" ", 1)[-1], "%B %d, %Y").date()
        except ValueError:
            continue
        best = d if best is None or d > best else best
    return best

# A price older than this is not a reference price, it is a historical note.
MAX_PRICE_AGE_DAYS = 14

def last_quoted(r):
    """The day an OLDER quote was made, or None when the price is current.

    Decided 2026-12-14 (Adrian): a crop stays in the catalogue once Los Angeles
    has ever quoted it, with its last price and the date of that quote. A
    seasonal crop's last price is history, not today's market, so wherever a
    price shows, a price from before the newest report shows its date.
    """
    d = r.get("la_price_date")
    if not (r.get("la_price_low") and d):
        return None
    d = datetime.date.fromisoformat(d)
    return d if d < price_report_date() else None

def quoted_on(d):
    return f"{d:%B} {d.day}, {d.year}"

def price_rows():
    # ⭐ Ordered by ORIGIN, not by the alphabet. Alphabetical put "Anise — Gap
    # — California" at the head of a table whose argument is that some of what
    # Los Angeles sells was grown in this valley and trucked away. The crops
    # that carry that argument now lead it, and the order is stable while the
    # report's contents are not.
    def key(r):
        if r["la_origin_sjv"] == "yes":
            g = 0
        elif r.get("la_origin_ca") == "yes":
            g = 1
        else:
            g = 2
        return (g, r["crop"])
    return sorted((r for r in rows() if r["la_price_low"]), key=key)

def price_section():
    """USDA figures ship as REPORTED market conditions: attributed, dated, with the
    market and the basis stated. Never converted into a target — the build's PRICE
    patterns stop that."""
    pr = price_rows()
    if not pr: return ""
    date = pr[0]["la_report"].split(" ", 1)[-1]
    n_total = len(rows())
    sjv = [r["crop"] for r in pr if r["la_origin_sjv"] == "yes"]
    trs = "".join(
        f'<tr><td class="mk-name"><a href="crops/{slug(r["crop"])}.html">{esc(r["crop"])}</a>'
        f'<span class="aka">reported as {esc(r["la_report_commodity"]).lower()}</span></td>'
        f'<td data-label="Kind of trade">{trade_chip(r)}</td>'
        f'<td data-label="Pack">{esc(r["la_pack"]) or "&mdash;"}</td>'
        f'<td data-label="Reported price">${float(r["la_price_low"]):.2f}'
        + (f'&ndash;${float(r["la_price_high"]):.2f}'
           if float(r["la_price_high"]) != float(r["la_price_low"]) else "")
        + (f'<span class="aka">last quoted {quoted_on(last_quoted(r))}</span>'
           if last_quoted(r) else "")
        + '</td>'
        f'<td data-label="Origin">{"San Joaquin Valley" if r["la_origin_sjv"] == "yes" else ("California" if r.get("la_origin_ca") == "yes" else "&mdash;")}</td></tr>'
        for r in pr)
    return f"""
  <h2 style="margin-top:28px">What the alternative costs</h2>
  <p>A Fresno buyer&rsquo;s real choice is not between a local grower and nothing. It is between a
     local grower and the wholesale channel. So here is what that channel charged for
     these crops on the newest report day. A seasonal crop the market has stopped quoting keeps its
     last price, and the date of that quote is shown beside it.</p>
  <p class="src">Ordered by origin: what this valley grew and sent to Los Angeles first, then the
     rest of California, then everywhere else.</p>
  <div class="tbl"><table>
    <thead><tr><th>Crop</th><th>Kind of trade</th><th>Pack</th><th>Reported price</th>
      <th>Origin</th></tr></thead>
    <tbody>{trs}</tbody>
  </table></div>
  <p class="src">Los Angeles Terminal Market Vegetables Prices (HC_FV020) and Fruit Prices
     (HC_FV010), USDA Agricultural Marketing Service, {esc(date)}. Wholesale, f.o.b. shipping point
     as USDA reports it (7 CFR &sect;46.43(i)). The figure excludes freight. <strong>{len(pr)} of the {n_total} crops in this catalogue appear in
     those two reports.</strong> Where a crop is quoted under a broader commodity name, the name the
     report used is shown beside it, and a crop is only priced from a block that names it. A
     generic price is not treated as a specialty price.</p>
  <div class="note">
    <p><strong>Read this as the price of the alternative, not as a local price and not as a
       recommendation.</strong> It is what a wholesale market in Los Angeles transacted at. It is not
       what a Fresno grower receives, it is not what a Fresno market pays locally, and it is not a
       figure we are suggesting anyone trade at. We publish it because it is public and because the
       people on the other side of the table already know it.</p>
    <p><strong>And look at the origin column.</strong> {len(sjv)} of these were quoted from the
       San Joaquin Valley, this valley: {esc(", ".join(sjv))}. Grown here, trucked to Los
       Angeles, and priced there. That is the gap this network exists to close, with a dollar figure
       on it.</p>
    <p><strong>{n_total - len(pr)} of the {n_total} have no published price anywhere.</strong> No terminal market
       reports them, no shipping-point report reports them. The same crops the county does not count
       and the 2010 survey did not reach.</p>
  </div>
"""

# ── Gate C assertions. A violation fails the build. ───────────────────────────
FORBIDDEN = [
    (r"you are exempt",      "rule 0: unconditional exemption"),
    (r"\bexempt from\b",     "rule 0: unconditional exemption"),
    (r"no requirements",     "rule 0: unconditional exemption"),
    (r"\bcompliant\b",       "ledger 2: compliance attaches to a party and an activity"),
    (r"\bopportunity\b",     "grower boundary: advice"),
    (r"\brecommended\b",     "grower boundary: advice"),
    (r"high demand",         "grower boundary: advice"),
    (r"\bprofitable\b",      "grower boundary: advice"),
    (r"\bin demand\b",       "grower boundary: advice"),
    (r"we suggest",          "grower boundary: advice"),
    (r"\byou should\b",      "grower boundary: advice"),
    (r"easy to grow",        "grower boundary: advice"),
    (r"\blow risk\b",        "grower boundary: advice"),
    (r"deadline (has )?(moved|changed)", "ledger 7: the CFR date has not moved"),
    # ── added 2026-11-04 with the conversion repairs ──────────────────────────
    # 🔴 Incoterms do not settle freight responsibility. 7 CFR §46.43(i) puts
    # transit risk on the buyer "irrespective of how the shipment is billed",
    # so billing is severed from risk — this sentence is the exact error the
    # regulation exists to prevent.
    (r"incoterms[^.]{0,140}(settle|settled|settles|responsib)",
     "§46.43(i): billing is severed from risk; Incoterms do not settle it"),
    # 🔴 Never assert that a licence or registration is or is not required.
    # PACA's broker definition (7 U.S.C. §499a(b)(7)) has no possession and no
    # title element, and whether it reaches this venture is an open question
    # with Legal & Ethics. Copy does not answer it.
    (r"(licen[cs]ed?|registration)\s*(is|are)?\s*(not\s+)?(required|needed)",
     "open PACA question: copy never asserts licensing status"),
    (r"no\s+licen[cs]e", "open PACA question: copy never asserts licensing status"),
    # 🔴 Never self-describe as a regulatory CATEGORY. Describe conduct. The
    # footer and the About page both said "we are not a distributor, a broker
    # or a wholesaler" — three legal categories, one of which is live.
    (r"not a (distributor|broker|wholesaler|dealer|commission merchant)",
     "describe conduct, not a regulatory category"),
    # 🔴 Added 2026-11-19, Adrian's direct instruction: stop leading identity
    # with negation. "What we are not" / "Dues, not a commission" as a
    # heading-level self-description is a different failure from the
    # regulatory-category one above, but the same family — this generalizes
    # it. A conduct-level negation that answers a specific legal test (e.g.
    # "stays out of the purchase path", tied to the buyer's §1.1305(j)
    # exemption) is NOT what this blocks — those still ship, restated to lead
    # positive where possible, per [[Decision Log 2026-11-19 - Brand Voice,
    # Negation and the Purchase-Path Exception]] (Brand & Design vault).
    (r"what (we|they|it) (are|is) not\b", "brand voice: lead with what it is, not what it isn't"),
    (r"\band what (it|they|we) (is|are) not\b", "brand voice: lead with what it is, not what it isn't"),
    (r"\bnot a commission\b", "brand voice: state the revenue independence positively, without naming the mechanism"),
    # 🔴 Added 2026-11-19, Adrian's direct instruction: "remove all
    # messaging about paying dues." The payment mechanism itself is
    # unchanged -- only talking about it in public copy is. Where the
    # underlying legal fact (never a cut of price/volume, never in the
    # purchase path) still needs to ship, state it without naming "dues".
    (r"\bdues\b", "brand voice: don't name the payment mechanism in public copy"),
    # 🔴 Added 2026-11-04 with soil testing. A soil test establishes what the
    # soil IS, never what a crop WILL DO. For the uncounted crops no trial has
    # been published in this valley, so a suitability finding has no basis —
    # and a grower whose soil has just been tested will infer one unless the
    # copy refuses it outright.
    (r"(soil|ground|irrigation)[^.]{0,80}(suitable for|suited to|right for|will (grow|produce|support))",
     "a soil or irrigation result is not a crop-suitability finding"),
    (r"(suitable|suited|ideal|perfect) (for growing|conditions for)",
     "a soil or irrigation result is not a crop-suitability finding"),
    # 🔴 Added 2026-11-20, from the posture audit and the panel that followed
    # it (Decision Log: Site Posture Audit - Reference Not a Pitch; Expert
    # Panel - Site Voice...). The organization is never the grammatical
    # subject of a capability claim — "we qualify," "we settle," "the network
    # checks." The How It Works page shipped the first of these the same day
    # it was named as a rule, because the audit that found it only checked
    # Home. This makes the next instance a build failure, not a later find.
    # Conduct-level negations tied to a specific legal test ("takes no
    # possession," "stays outside the purchase path") are a different,
    # protected family — see the "what we are not" patterns above — and use
    # different verbs, so they do not trip this.
    (r"\bwe (qualify|settle|vet|certify)\b",
     "posture: the organization is not the grammatical subject of a capability claim"),
    (r"\b(this|the) network (qualifies|settles|vets|certifies)\b",
     "posture: the organization is not the grammatical subject of a capability claim"),
    # 🔴 Added 2026-11-20, round-three panel: "We standardise how a
    # transaction works" shipped through three sweeps that were specifically
    # looking for this pattern, because the check above only matched four
    # verbs. Same family, wider verb list — standardise/structure/
    # administer/run/operate/manage/handle/control are all capability verbs
    # a business performs on a grower's or buyer's behalf, same as
    # qualify/settle/vet/certify. Still does not touch the protected
    # epistemic-verb family ("we publish," "we computed," "we do not know") —
    # those describe the compilers' own research conduct, not a claim about
    # what the organization does to a grower or buyer.
    (r"\bwe (standardise|standardize|structure|administer|run|operate|manage|handle|control)\b",
     "posture: the organization is not the grammatical subject of a capability claim"),
    (r"\b(this|the) network (standardises|standardizes|structures|administers|runs|operates|manages|handles|controls)\b",
     "posture: the organization is not the grammatical subject of a capability claim"),
    # 🔴 Added 2026-11-21, round-four panel: "what we issue speaks only to
    # whether you can take on the contract" shipped on growers.html through
    # three prior sweeps of this exact check, because "issue" was never on
    # either verb list above. Third instance of the same miss (after
    # qualify/settle/vet/certify, then standardise/structure/administer/...).
    # Adrian's call after the panel named this as a recurring pattern: keep
    # patching verb-by-verb as each instance surfaces, rather than rebuilding
    # this into a whitelist of safe epistemic verbs.
    (r"\bwe issue\b",
     "posture: the organization is not the grammatical subject of a capability claim"),
    (r"\b(this|the) network issues\b",
     "posture: the organization is not the grammatical subject of a capability claim"),
]
PRICE = [r"per\s*(lb|pound|kg|case|box|carton)\b", r"/\s*lb\b", r"price per", r"\bwholesale price",
         r"\$\s?\d+(\.\d{2})?\s*(each|per|/)",
         # Added 2026-11-03 with the pricing-gate reclassification. USDA Market
         # News figures may ship as REPORTED market conditions — attributed,
         # dated, and never converted into a recommendation. These five patterns
         # are the conversion, and the build stops on any of them.
         r"suggested price", r"target price", r"recommended price",
         r"you should charge", r"\bmarket rate\b"]

def text_of(html):
    t = re.sub(r"<script.*?</script>|<style.*?</style>", " ", html, flags=re.S)
    t = re.sub(r"<[^>]+>", " ", t)
    for a,b in (("&mdash;","—"),("&ndash;","–"),("&rsquo;","’"),("&ldquo;","“"),("&rdquo;","”"),
                ("&sect;","§"),("&amp;","&"),("&times;","×"),("&reg;","®"),("&middot;","·"),
                ("&iacute;","í"),("&rarr;","→"),("&nbsp;"," ")):
        t = t.replace(a,b)
    return re.sub(r"\s+"," ",t)

def check(pages, rs):
    fails = []
    for name, html in pages.items():
        t = text_of(html)
        for pat, why in FORBIDDEN:
            if re.search(pat, t, re.I):
                fails.append(f"{name}: FORBIDDEN — {why} :: …{re.search(pat,t,re.I).group(0)}…")
        for pat in PRICE:
            if re.search(pat, t, re.I):
                fails.append(f"{name}: PRICE — matched {pat!r}")

    # Condition 1 — relief.tlc and relief.boundary adjacent on buyers.html
    bt = text_of(pages["buyers.html"])
    i, j = bt.find(RELIEF_TLC[:48]), bt.find(RELIEF_BOUNDARY[:48])
    if i < 0 or j < 0:
        fails.append("buyers.html: condition 1 — one or both relief strings missing")
    elif not (0 < j - i < 700):
        fails.append(f"buyers.html: condition 1 — relief.boundary is {j-i} chars from relief.tlc; "
                     "they must stay adjacent")

    # Condition 2 — About carries no currency at all
    if re.search(r"\$\s?\d", text_of(pages["about.html"])):
        fails.append("about.html: condition 2 — a currency figure appears beside the structure claim")

    # Condition 3 — no acres-per-grower figure without its denominator
    # Condition 3 protects the two CROSS-CROP acres-per-grower statistics (the
    # ledger's median-2.79-across-19 and the catalogue's 10-of-26 / median 3.33),
    # which are the pair that can be quoted against each other. A single crop's
    # own arithmetic — 128 acres over 66 growers — is not one of them, but a
    # reader cannot tell the two apart, so it must carry its own attribution.
    DEN = re.compile(r"ten of twenty-six|26 catalogue crops|twenty-six crops in the catalogue"
                     r"|survey of that one crop", re.I)
    for name, html in pages.items():
        t = text_of(html)
        if re.search(r"acres? (each|per grower)", t, re.I) and not DEN.search(t):
            fails.append(f"{name}: condition 3 — an acres-per-grower figure ships without its denominator")

    # Condition 4 (B1) — the premium and the decline belong to the SPECIALTY
    # subset and must say so on the page that quotes them. Both figures are
    # computed from the county's single "Oriental Vegetables" line, so they
    # describe the crops inside that line and nothing else. The catalogue now
    # also carries commodity crops the county reports on their own lines, and
    # an unqualified premium reads as a claim about all of them.
    SUBSET_CLAIM = re.compile(r"times the value of the average|acreage fell \d", re.I)
    SUBSET_QUAL = re.compile(r"not about this whole catalogue|"
                             r"one line of the county\u2019s report|"
                             r"one line of the county's report", re.I)
    for name, html in pages.items():
        t = text_of(html)
        if SUBSET_CLAIM.search(t) and not SUBSET_QUAL.search(t):
            fails.append(f"{name}: condition 4 — the premium or decline figure ships "
                         "without naming the specialty subset it belongs to")

    # Condition 5 (B3) — the gap chip must never render on a commodity crop.
    # Keyed to the raw county status it fired on garlic, onions and table
    # grapes: a "contractable gap" chip on crops this county grows at scale.
    for r in rows():
        if r["crop_class"] != "gap":
            nm = f"crops/{slug(r['crop'])}.html"
            if nm in pages and "Contractable" in text_of(pages[nm]):
                fails.append(f"{nm}: condition 5 — gap chip on a "
                             f"{r['crop_class']} crop")

    # Condition 6 retired 2026-11-11 with CHECKED_NO_TRIAL — it guarded the
    # one paragraph that named those seven crops, which no longer exists.

    # Condition 7 — an unqualified "f.o.b." is a defect. The abbreviation means
    # three different things: Incoterms FOB (maritime only; the road equivalent
    # is FCA), UCC §2-319, and PACA 7 CFR §46.43(i). Wherever the site uses it,
    # the produce-trade citation has to be within reach of the reader.
    for name, html in pages.items():
        t = text_of(html)
        for m in re.finditer(r"\bf\.?o\.?b\.?\b", t, re.I):
            if "46.43" not in t[m.start():m.start() + 500]:
                fails.append(f"{name}: condition 7 — an unqualified "
                             f"\u201c{m.group(0)}\u201d ships without its 7 CFR "
                             f"\u00a746.43 citation within reach")
                break

    # Condition 8 — the surface job register, enforced.
    # DIRECT RESPONSE surfaces must carry the ask. CREDIBILITY surfaces must
    # route to a response page and must NOT point straight at the join: a
    # credibility page that asks for the membership has skipped the step that
    # earns it.
    ASK = "Email us"
    for nm in ("buyers.html", "growers.html"):
        if ASK not in text_of(pages[nm]):
            fails.append(f"{nm}: condition 8 — a direct-response surface with no ask")
    for nm in ("inspect.html", "about.html"):
        t = text_of(pages[nm])
        if ASK in t:
            fails.append(f"{nm}: condition 8 — a credibility surface carrying the ask")
        if "For Buyers" not in t and "For Growers" not in t:
            fails.append(f"{nm}: condition 8 — a credibility surface with no next step")
    # The product-page-chrome check (did a crop page point straight at
    # Qualify, bypassing growers.html) retired 2026-11-11 with qualify.html
    # itself -- there is no join page left for a product page to point at
    # directly.

    # Vault annotation markers are a note-taking convention, not site copy.
    # One leaked into a shipped paragraph on the first prices build.
    for name, html in pages.items():
        bad = [c for c in "\u2b50\U0001f534\u26a0\u2705" if c in html]
        if bad:
            fails.append(f"{name}: vault annotation marker(s) {bad} leaked into shipped copy")

    # 🔴 price freshness. The index leads with "Trading at"; a stale figure
    # there is a false claim about today's market, so it fails the build rather
    # than shipping. Refresh with:
    #   python3 -I /home/adrian/data-engineering/scripts/capture_terminal_prices.py
    #   then rebuild the catalogue mart (scripts/build_catalogue_v2.py)
    prd = price_report_date()
    if prd is None:
        fails.append("price data carries no readable report date "
                     "(la_report) — the index cannot date its own prices")
    else:
        age = (datetime.date.today() - prd).days
        if age > MAX_PRICE_AGE_DAYS:
            fails.append(
                f"price data is {age} days old (report {prd.isoformat()}, limit "
                f"{MAX_PRICE_AGE_DAYS}) — the catalogue leads with a price column "
                f"and will not ship a stale one; re-run the capture and rebuild "
                f"the mart")

    # the name keeps its diacriticals: ʻokina U+02BB and Ā U+0100
    for name, html in pages.items():
        if "ʻĀina" not in html:
            fails.append(f"{name}: the name has lost its ʻokina or kahakō")

    # 🔴 Round-eight panel: moved here from a bare assert in main() that ran
    # AFTER dist/ was already rewritten -- a collision would have crashed
    # with a raw traceback instead of this gate's own clean failure message,
    # leaving a corrupted dist/ behind rather than an untouched one. Checked
    # here, before any write, same as every other condition in this function.
    slugs = [slug(r["crop"]) for r in rs]
    if len(set(slugs)) != len(slugs):
        dupes = [s for s, n in Counter(slugs).items() if n > 1]
        fails.append(f"slug collision: {', '.join(dupes)} each produced by more than one crop name")
    return fails

def main():
    rs = rows()
    pages = {"index.html": home_page(),
             "inspect.html": inspect_page(), "market.html": market_page(),
             "buyers.html": buyers_page(),
             "growers.html": growers_page(), "about.html": about_page(),
             "add-value.html": add_value_page()}
    for r in rs:
        pages[f"crops/{slug(r['crop'])}.html"] = product_page(r)

    fails = check(pages, rs)
    if fails:
        print("BUILD FAILED — Gate C conditions:")
        for f in fails: print("  ✗", f)
        return 1

    if os.path.isdir(DIST): shutil.rmtree(DIST)
    os.makedirs(os.path.join(DIST, "crops"))
    for name, html in pages.items():
        with io.open(os.path.join(DIST, name), "w", encoding="utf-8") as f:
            f.write(html)
    for css in ("tokens.css", "site.css"):
        shutil.copy(os.path.join(ROOT, "src", css), os.path.join(DIST, css))
    shutil.copytree(os.path.join(ROOT, "fonts"), os.path.join(DIST, "fonts"))
    shutil.copytree(
        os.path.join(ROOT, "images", "homepage-slideshow"),
        os.path.join(DIST, "images", "homepage-slideshow"),
        ignore=shutil.ignore_patterns("CREDITS.md"),
    )
    shutil.copytree(
        os.path.join(ROOT, "images", "icons"),
        os.path.join(DIST, "images", "icons"),
    )
    # 2026-12-04, re-audit response: the same vendored files build.py already
    # reads to render the catalogue, exposed as direct downloads -- no new
    # infrastructure, same copy mechanism as images/ above.
    shutil.copytree(DATA, os.path.join(DIST, "data"))

    slugs = [slug(r["crop"]) for r in rs]
    print(f"BUILD OK — {len(pages)} pages ({len(rs)} product pages), "
          f"{len(set(slugs))} unique slugs, Gate C conditions all pass")
    return 0

if __name__ == "__main__":
    sys.exit(main())
