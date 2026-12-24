"""Shared HTML chrome for TornadoWire: page shell, header, footer and
the standing safety notice.

Modelled on the QuakeWire family templates. Differences that are rules,
not style: the not-a-warning notice is the strengthened life-safety
version; there is no Google site-verification tag (that belongs to a
sibling property); the GA4 snippet is emitted only when config.json
carries a measurement ID for THIS site.
"""
import html

# Google Analytics 4 measurement ID. build.py sets this from the
# "ga_id" value in config.json at startup; empty means no tracking
# snippet is emitted on any page.
GA_ID = ""


def ga_snippet():
    if not GA_ID:
        return ""
    return f"""
<!-- Google tag (gtag.js) -->
<script async src="https://www.googletagmanager.com/gtag/js?id={GA_ID}"></script>
<script>window.dataLayer = window.dataLayer || []; function gtag(){{dataLayer.push(arguments);}} gtag('js', new Date()); gtag('config', '{GA_ID}');</script>"""


def ga_note():
    if not GA_ID:
        return ""
    return ('<p class="small">This site uses Google Analytics, which '
            'sets cookies, to measure traffic in aggregate.</p>\n')


NOTICE = ("Not a warning system. TornadoWire republishes official "
          "National Weather Service and Storm Prediction Center data on "
          "a 30-minute cycle and is never the fastest source. If you are "
          "under a tornado warning, follow the National Weather Service "
          "and local media now. In an emergency, call 911.")

LIVE_NOTICE = ("This page republishes an official National Weather "
               "Service alert word for word. TornadoWire is not a "
               "warning system and this page is never the fastest "
               "source: if this warning covers your area, follow the "
               "National Weather Service and local media now, and take "
               "shelter as the warning instructs. In an emergency, "
               "call 911.")

CSS = """
:root{--ink:#1a2332;--mut:#3d4c61;--line:#d8dee7;--bg:#f7f9fb;--card:#fff;
--red:#b3261e;--org:#c2570a;--amb:#9a6b00;--grn:#1e7a34;--acc:#0b5394}
*{box-sizing:border-box}
body{margin:0;font-family:-apple-system,'Segoe UI',Roboto,Helvetica,Arial,sans-serif;
color:var(--ink);background:var(--bg);line-height:1.5}
a{color:var(--acc);text-decoration:none;overflow-wrap:break-word}
a:hover{text-decoration:underline}
header.site{background:#263238;color:#fff;padding:14px 16px}
header.site .wrap,main,footer.site .wrap{max-width:960px;margin:0 auto}
header.site a{color:#fff}
.brand{font-size:22px;font-weight:700;text-align:center}
.tag{color:#cfd8dc;font-size:13px;text-align:center;overflow-wrap:normal;
word-break:normal;hyphens:none}
nav.main{margin-top:8px;font-size:14px;text-align:center}
nav.main a{margin:0 8px;color:#eceff1}
main{padding:16px}
footer.site{border-top:1px solid var(--line);margin-top:32px;padding:16px;
font-size:13px;color:var(--mut);background:#fff}
h1{font-size:24px;margin:8px 0 12px}h2{font-size:18px;margin:24px 0 8px}
.ptitle{text-align:center}
.pdate{text-align:center;font-size:16px;color:var(--mut);margin:-4px 0 10px}
.card{background:var(--card);border:1px solid var(--line);border-radius:8px;
padding:14px 16px;margin:12px 0}
.notice{background:#fff4e0;border:1px solid #e0b34e;border-radius:8px;
padding:10px 14px;font-size:14px;margin:12px 0}
.livenotice{background:#fdecea;border:2px solid var(--red);border-radius:8px;
padding:12px 16px;font-size:15px;margin:12px 0}
table{border-collapse:collapse;width:100%;background:#fff}
th,td{border:1px solid var(--line);padding:6px 9px;text-align:left;font-size:14px;vertical-align:top}
th{background:#eef2f7}
table.list th{width:auto}
.rate{display:inline-block;min-width:42px;text-align:center;font-weight:700;
border-radius:4px;padding:1px 6px;background:#e8f3ea;color:var(--grn)}
.rate.r2{background:#fdf3d7;color:var(--amb)}
.rate.r3{background:#fdeeda;color:var(--org)}
.rate.r4,.rate.r5{background:#fbe3e1;color:var(--red)}
.rate.ru{background:#eceff1;color:var(--mut)}
.stats{display:flex;flex-wrap:wrap;gap:12px}
.stat{background:#fff;border:1px solid var(--line);border-radius:8px;
padding:10px 16px;min-width:150px}
.stat .n{font-size:26px;font-weight:700}.stat .l{font-size:14px;color:var(--mut)}
.small{font-size:14px;color:var(--mut)}
ul.events{list-style:none;padding:0;margin:0}
ul.events li{padding:7px 0;border-bottom:1px solid var(--line)}
ul.events li:last-child{border-bottom:none}
.warnbox{border:3px solid var(--red);border-radius:8px;padding:12px 16px;
margin:12px 0;background:#fff5f5}
.warnbox h2{margin-top:0;color:var(--red)}
pre.wxtext{white-space:pre-wrap;font-family:inherit;font-size:14.5px;
line-height:1.55;margin:0}
svg.chart{width:100%;height:auto;display:block}
svg.chart text{font-family:inherit}
svg.track{width:100%;height:auto;display:block;background:#eef3f6;
border:1px solid var(--line);border-radius:8px}
.prelim{background:#fdf3d7;border:1px solid #e0b34e;border-radius:8px;
padding:8px 14px;font-size:14px;margin:12px 0}
"""

FUNNEL = ('<svg width="26" height="26" viewBox="0 0 100 100" '
          'aria-hidden="true" style="vertical-align:-6px;margin-right:8px">'
          '<defs><linearGradient id="fung" x1="0" y1="0" x2="0" y2="1">'
          '<stop offset="0" stop-color="#b0bec5"/>'
          '<stop offset="1" stop-color="#546e7a"/></linearGradient></defs>'
          '<path d="M8 14h84c-6 14-16 24-26 33-4 4-7 8-8 13l-2 16c0 6-10 6-11 0'
          'l-2-14c-1-6-4-10-9-15C24 38 14 28 8 14z" fill="url(#fung)" '
          'stroke="#37474f" stroke-width="2"/></svg>')


def esc(x):
    return html.escape("" if x is None else str(x), quote=True)


def page(title, description, root, body, build_stamp, head_extra="",
         canonical=""):
    canonical_tag = ('<link rel="canonical" href="' + esc(canonical) + '">'
                     if canonical else "")
    css = " ".join(CSS.split())  # minified: one line, no indent runs
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="manifest" href="{root}manifest.webmanifest">
<meta name="theme-color" content="#263238">
<link rel="apple-touch-icon" href="{root}assets/icons/apple-touch-icon.png">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
{canonical_tag}
<style>{css}</style>
{ga_snippet()}
{head_extra}
</head>
<body>
<header class="site"><div class="wrap">
<div class="brand"><a href="{root}index.html">{FUNNEL}TornadoWire</a></div>
<div class="tag">Tornado warnings now, and every recorded US tornado since 1950</div>
<nav class="main">
<div><a href="{root}index.html">Home</a>
<a href="{root}alerts/index.html">Live Warnings</a>
<a href="{root}today/index.html">Today</a>
<a href="{root}counties/index.html">Counties</a>
<a href="{root}states/index.html">States</a></div>
<div><a href="{root}years/index.html">Years</a>
<a href="{root}on-this-day/index.html">On This Day</a>
<a href="{root}outbreaks/index.html">Outbreaks</a>
<a href="{root}guides/index.html">Guides</a>
<a href="{root}articles/index.html">Articles</a>
<a href="{root}about/index.html">About &amp; Sources</a></div>
</nav>
</div></header>
<main>
{body}
</main>
<footer class="site"><div class="wrap">
<p>{esc(NOTICE)}</p>
<p>Data: the <a href="https://www.weather.gov">National Weather Service</a>
and the <a href="https://www.spc.noaa.gov">Storm Prediction Center</a>
(NOAA). Historical records are the SPC Tornado Database, 1950-2025.
This site is not affiliated with NOAA. Figures are reproduced exactly
as the agencies published them; if a source did not publish a number,
this site does not invent one.</p>
<p>Sister sites: <a href="https://quakewire.net/">QuakeWire</a> — earthquakes and severe weather alerts, and <a href="https://recallwire.net/">RecallWire</a> — every US food, drug, product and vehicle recall.</p>
<p class="small"><a href="{root}privacy/index.html">Privacy</a> · <a href="{root}disclaimer/index.html">Disclaimer</a> · <a href="{root}about/index.html">About &amp; Sources</a></p>
{ga_note()}<p class="small">Page generated {esc(build_stamp)} UTC. Data refreshes automatically every 30 minutes.</p>
</div></footer>
<script>
if ("serviceWorker" in navigator) {{
  window.addEventListener("load", function () {{
    navigator.serviceWorker.register("{root}sw.js").catch(function () {{}});
  }});
}}
</script>
</body>
</html>
"""


def notice_box():
    return f'<div class="notice"><strong>⚠ {esc(NOTICE)}</strong></div>'


def live_notice_box():
    return f'<div class="livenotice"><strong>⚠ {esc(LIVE_NOTICE)}</strong></div>'
