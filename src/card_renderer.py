import html
import shutil
import subprocess
import tempfile
from pathlib import Path
from src.logo_fetcher import get_company_logo_data_uri

BASE_CSS = """
* { box-sizing: border-box; margin: 0; padding: 0; }
body {
  width: 1080px;
  height: 1350px;
  background: radial-gradient(circle at 20% 10%, #104935 0%, #072219 55%, #04140e 100%);
  color: #f4f7f5;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Noto Sans Telugu", Arial, sans-serif;
  position: relative;
  overflow: hidden;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  padding: 46px 52px 38px 52px;
}
.grid-bg {
  position: absolute; inset: 0; pointer-events: none; z-index: 0;
  background-image:
    linear-gradient(rgba(230,195,106,0.045) 1px, transparent 1px),
    linear-gradient(90deg, rgba(230,195,106,0.045) 1px, transparent 1px);
  background-size: 54px 54px;
}
.bg-watermark-logo {
  position: absolute;
  top: 52%; left: 50%;
  transform: translate(-50%, -50%);
  width: 680px; height: 680px;
  object-fit: contain;
  opacity: 0.11;
  filter: saturate(1.1) drop-shadow(0 0 40px rgba(230,195,106,0.22));
  pointer-events: none;
  z-index: 1;
}
.layer { position: relative; z-index: 2; }
.topbar {
  display: flex; align-items: center; justify-content: space-between;
  border-bottom: 2px solid rgba(230,195,106,0.28);
  padding-bottom: 22px;
}
.brand { display: flex; align-items: center; gap: 16px; }
.brand-badge {
  width: 62px; height: 62px; border-radius: 50%;
  background: linear-gradient(135deg, #1b6b4d, #0a2d20);
  border: 3px solid #e6c36a;
  display: flex; align-items: center; justify-content: center;
  font-weight: 900; font-size: 24px; color: #f6dc93;
  letter-spacing: -1px;
}
.brand-name { font-size: 32px; font-weight: 800; color: #f6dc93; letter-spacing: 0.4px; }
.brand-sub { font-size: 17px; color: #a7c9bc; margin-top: 2px; }
.date-pill {
  background: rgba(230,195,106,0.14);
  border: 2px solid #e6c36a;
  color: #f6dc93;
  padding: 10px 22px;
  border-radius: 999px;
  font-size: 21px;
  font-weight: 800;
  letter-spacing: 0.6px;
}
.footer {
  display: flex; align-items: center; justify-content: space-between;
  border-top: 2px solid rgba(230,195,106,0.25);
  padding-top: 20px;
  font-size: 20px;
  color: #9ec0b3;
}
.footer strong { color: #f6dc93; }
.source-tag { max-width: 720px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.handle-tag { font-weight: 800; color: #f6dc93; font-size: 22px; }
.card-panel {
  background: rgba(5, 25, 18, 0.78);
  border: 2px solid rgba(230, 195, 106, 0.35);
  border-radius: 26px;
  padding: 28px 32px;
  backdrop-filter: blur(6px);
}
.pill-green { background: rgba(34,197,94,0.18); border: 2px solid #22c55e; color: #4ade80; }
.pill-red { background: rgba(239,68,68,0.18); border: 2px solid #ef4444; color: #f87171; }
.pill-gold { background: rgba(230,195,106,0.18); border: 2px solid #e6c36a; color: #f6dc93; }
.tag-pill {
  display: inline-block; padding: 8px 20px; border-radius: 999px;
  font-size: 21px; font-weight: 800; letter-spacing: 0.5px; text-transform: uppercase;
}
table.sp-table { width: 100%; border-collapse: collapse; margin-top: 14px; }
table.sp-table th {
  text-align: left; padding: 14px 16px; font-size: 21px; font-weight: 800;
  color: #062118; background: linear-gradient(90deg, #e6c36a, #f6dc93);
}
table.sp-table th:first-child { border-radius: 12px 0 0 12px; }
table.sp-table th:last-child { border-radius: 0 12px 12px 0; text-align: right; }
table.sp-table td {
  padding: 18px 16px; font-size: 24px; font-weight: 700;
  border-bottom: 1px solid rgba(230,195,106,0.2);
}
table.sp-table td.num { text-align: right; font-variant-numeric: tabular-nums; }
table.sp-table tr.total-row td {
  border-top: 2px solid #e6c36a; border-bottom: none;
  color: #f6dc93; font-size: 27px; font-weight: 900; padding-top: 20px;
}
"""

def _render_html_to_png(html_str: str, output_path: Path, width: int = 1080, height: int = 1350) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as f:
        f.write(html_str)
        tmp_html = Path(f.name)

    try:
        # Prefer Playwright if available, else direct headless Chromium binary (zero-dep fallback)
        try:
            from playwright.sync_api import sync_playwright
            with sync_playwright() as p:
                browser = p.chromium.launch(executable_path=__import__("os").getenv("CHROME_BIN") or None)
                page = browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=1)
                page.goto(tmp_html.as_uri(), wait_until="networkidle")
                if page.evaluate("document.body.scrollHeight > 1350 || Array.from(document.images).some(i => !i.naturalWidth)"): raise ValueError("Card overflow or image missing")
                page.screenshot(path=str(output_path), full_page=False)
                browser.close()
            return output_path
        except ValueError: raise
        except Exception:
            chrome_bin = shutil.which("chromium") or shutil.which("google-chrome") or shutil.which("chromium-browser")
            if not chrome_bin:
                raise RuntimeError("Neither Playwright nor Chromium binary is available for PNG rendering.")
            cmd = [
                chrome_bin,
                "--headless=new",
                "--no-sandbox",
                "--disable-gpu",
                f"--window-size={width},{height}",
                f"--screenshot={output_path}",
                tmp_html.as_uri(),
            ]
            subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return output_path
    finally:
        tmp_html.unlink(missing_ok=True)

def _shell(body_html: str, date_label: str, source_label: str, bg_logo_uri: str = "") -> str:
    wm = f'<img class="bg-watermark-logo" src="{bg_logo_uri}" alt=""/>' if bg_logo_uri else ""
    return f"""<!DOCTYPE html>
<html lang="en">
<head><meta charset="UTF-8"><style>{BASE_CSS}</style></head>
<body>
  <div class="grid-bg"></div>
  {wm}
  <div class="layer topbar">
    <div class="brand">
      <div class="brand-badge">SP</div>
      <div>
        <div class="brand-name">Stock Purse</div>
        <div class="brand-sub">Market News • IPOs • Stock Analysis</div>
      </div>
    </div>
    <div class="date-pill">{html.escape(date_label)}</div>
  </div>
  <div class="layer" style="flex:1; display:flex; flex-direction:column; justify-content:center; gap:26px; padding:18px 0;">
    {body_html}
  </div>
  <div class="layer footer">
    <div class="source-tag"><strong>Source:</strong> {html.escape(source_label)}</div>
    <div class="handle-tag">@stockpurseindia</div>
  </div>
</body>
</html>"""

def render_ipo_subscription_card(data: dict, output_path: Path) -> Path:
    """
    IPO Subscription Card:
    - Company logo prominently placed in the background watermark + header badge
    - QIB, NII, Retail BOTH Amount-wise (₹ Cr) AND Application-wise (Times / Apps)
    """
    company = data["company_name"]
    logo_uri = get_company_logo_data_uri(company, data.get("domain", ""))
    rows_html = ""
    for row in data["categories"]:
        rows_html += f"""
        <tr>
          <td>{html.escape(row['category'])}</td>
          <td class="num">{html.escape(row['amount_cr'])}</td>
          <td class="num">{html.escape(row['applications'])}</td>
          <td class="num" style="color:#4ade80;">{html.escape(row['times'])}</td>
        </tr>"""
    tot = data["total"]
    marquee = data.get("marquee_investors", "")
    marquee_html = ""
    if marquee:
        marquee_html = f"""
        <div class="card-panel" style="padding:20px 26px; border-color:#e6c36a; background:rgba(230,195,106,0.10);">
          <div style="font-size:19px; color:#f6dc93; font-weight:800; text-transform:uppercase; letter-spacing:0.6px;">Marquee / Anchor Investors</div>
          <div style="font-size:23px; font-weight:700; margin-top:6px; color:#ffffff;">{html.escape(marquee)}</div>
        </div>"""

    body = f"""
    <div style="display:flex; align-items:center; justify-content:space-between; gap:20px;">
      <div>
        <span class="tag-pill pill-gold">{html.escape(data.get('status_badge', 'LIVE IPO SUBSCRIPTION'))}</span>
        <div style="font-size:54px; font-weight:900; margin-top:14px; line-height:1.1; color:#ffffff;">{html.escape(company)}</div>
        <div style="font-size:24px; color:#b8d7cb; margin-top:10px;">
          Price Band: <strong style="color:#f6dc93;">{html.escape(data['price_band'])}</strong> &nbsp;|&nbsp;
          Issue Size: <strong style="color:#f6dc93;">{html.escape(data['issue_size'])}</strong>
        </div>
      </div>
      <div style="width:128px; height:128px; border-radius:26px; background:#ffffff; padding:12px; display:flex; align-items:center; justify-content:center; border:3px solid #e6c36a; flex-shrink:0;">
        <img src="{logo_uri}" style="max-width:100%; max-height:100%; object-fit:contain;" alt=""/>
      </div>
    </div>

    <div class="card-panel">
      <div style="font-size:22px; font-weight:800; color:#f6dc93; margin-bottom:8px;">
        Subscription Breakdown — Amount-wise &amp; Application-wise ({html.escape(data.get('as_of', 'Live'))})
      </div>
      <table class="sp-table">
        <thead>
          <tr>
            <th>Category</th>
            <th style="text-align:right;">Amount (₹ Cr)</th>
            <th style="text-align:right;">Applications</th>
            <th style="text-align:right;">Subscribed</th>
          </tr>
        </thead>
        <tbody>
          {rows_html}
          <tr class="total-row">
            <td>TOTAL</td>
            <td class="num">{html.escape(tot['amount_cr'])}</td>
            <td class="num">{html.escape(tot['applications'])}</td>
            <td class="num">{html.escape(tot['times'])}</td>
          </tr>
        </tbody>
      </table>
    </div>
    {marquee_html}
    """
    html_doc = _shell(body, data["date_label"], data["source_label"], bg_logo_uri=logo_uri)
    return _render_html_to_png(html_doc, output_path)

def render_market_open_card(data: dict, output_path: Path) -> Path:
    is_up = data.get("direction", "UP").upper() == "UP"
    pill_cls = "pill-green" if is_up else "pill-red"
    accent = "#4ade80" if is_up else "#f87171"
    arrow = "▲" if is_up else "▼"
    cards = ""
    for idx in data["indices"]:
        c_up = str(idx.get("change", "")).startswith("+")
        c_col = "#4ade80" if c_up else "#f87171"
        cards += f"""
        <div class="card-panel" style="display:flex; justify-content:space-between; align-items:center; padding:24px 30px;">
          <div>
            <div style="font-size:24px; color:#a7c9bc; font-weight:700;">{html.escape(idx['name'])}</div>
            <div style="font-size:46px; font-weight:900; color:#ffffff; margin-top:4px;">{html.escape(idx['level'])}</div>
          </div>
          <div style="text-align:right;">
            <div style="font-size:32px; font-weight:900; color:{c_col};">{html.escape(idx['change'])}</div>
            <div style="font-size:24px; font-weight:700; color:{c_col}; margin-top:4px;">{html.escape(idx['pct'])}</div>
          </div>
        </div>"""
    body = f"""
    <div>
      <span class="tag-pill {pill_cls}">{arrow} {html.escape(data['badge'])}</span>
      <div style="font-size:56px; font-weight:900; margin-top:16px; line-height:1.12;">{html.escape(data['headline'])}</div>
      <div style="font-size:25px; color:#b8d7cb; margin-top:12px;">{html.escape(data.get('subline', ''))}</div>
    </div>
    <div style="display:flex; flex-direction:column; gap:18px;">
      {cards}
    </div>
    <div class="card-panel" style="border-color:{accent}; padding:22px 28px;">
      <div style="font-size:20px; color:#f6dc93; font-weight:800; text-transform:uppercase;">Key Market Cues</div>
      <div style="font-size:24px; line-height:1.45; margin-top:8px; color:#ffffff;">{html.escape(data.get('cues', ''))}</div>
    </div>
    """
    return _render_html_to_png(_shell(body, data["date_label"], data["source_label"]), output_path)

def render_breaking_news_card(data: dict, output_path: Path) -> Path:
    company = data["company_name"]
    logo_uri = get_company_logo_data_uri(company, data.get("domain", ""))
    sentiment = data.get("sentiment", "NEUTRAL").upper()
    pill_cls = "pill-green" if sentiment == "POSITIVE" else ("pill-red" if sentiment == "NEGATIVE" else "pill-gold")
    metric_col = "#4ade80" if sentiment == "POSITIVE" else ("#f87171" if sentiment == "NEGATIVE" else "#f6dc93")

    points_html = "".join(
        f'<li style="margin-bottom:14px; font-size:25px; line-height:1.42; color:#eef5f2;">{html.escape(pt)}</li>'
        for pt in data.get("bullets", [])
    )
    body = f"""
    <div style="display:flex; align-items:center; justify-content:space-between; gap:22px;">
      <div>
        <span class="tag-pill {pill_cls}">{html.escape(data.get('badge', 'MARKET ALERT'))}</span>
        <div style="font-size:52px; font-weight:900; margin-top:14px; line-height:1.12;">{html.escape(company)}</div>
      </div>
      <div style="width:136px; height:136px; border-radius:28px; background:#ffffff; padding:14px; display:flex; align-items:center; justify-content:center; border:3px solid #e6c36a; flex-shrink:0;">
        <img src="{logo_uri}" style="max-width:100%; max-height:100%; object-fit:contain;" alt=""/>
      </div>
    </div>

    <div class="card-panel" style="border-color:{metric_col}; text-align:center; padding:30px;">
      <div style="font-size:22px; color:#b8d7cb; font-weight:700; text-transform:uppercase;">{html.escape(data.get('metric_label', 'KEY MOVE'))}</div>
      <div style="font-size:74px; font-weight:900; color:{metric_col}; margin-top:6px;">{html.escape(data['metric_value'])}</div>
      <div style="font-size:25px; color:#ffffff; margin-top:8px; font-weight:700;">{html.escape(data.get('metric_sub', ''))}</div>
    </div>

    <div class="card-panel">
      <div style="font-size:22px; font-weight:800; color:#f6dc93; margin-bottom:14px; text-transform:uppercase;">Verified Reason &amp; Key Facts</div>
      <ul style="padding-left:28px;">{points_html}</ul>
    </div>
    """
    return _render_html_to_png(_shell(body, data["date_label"], data["source_label"], bg_logo_uri=logo_uri), output_path)

def render_mf_monthly_card(data: dict, output_path: Path) -> Path:
    """
    Monthly Mutual Fund Consensus Card (Large Cap / Mid Cap / Small Cap):
    4 Quadrants: Fresh Entry, Complete Exit, Stake Increased, Stake Reduced
    """
    def _box(title: str, color: str, items: list[dict]) -> str:
        lis = "".join(
            f'<div style="display:flex; justify-content:space-between; padding:10px 0; border-bottom:1px solid rgba(255,255,255,0.09); font-size:21px;">'
            f'<span style="font-weight:700; color:#fff;">{html.escape(i["stock"])}</span>'
            f'<span style="font-weight:800; color:{color};">{html.escape(i["detail"])}</span></div>'
            for i in items[:4]
        )
        return f"""
        <div class="card-panel" style="padding:20px 22px; border-color:{color};">
          <div style="font-size:22px; font-weight:900; color:{color}; margin-bottom:10px; text-transform:uppercase;">{html.escape(title)}</div>
          {lis}
        </div>"""

    body = f"""
    <div>
      <span class="tag-pill pill-gold">MONTHLY MUTUAL FUND CONSENSUS</span>
      <div style="font-size:50px; font-weight:900; margin-top:12px;">{html.escape(data['cap_category'])} — {html.escape(data['month_label'])}</div>
      <div style="font-size:22px; color:#b8d7cb; margin-top:6px;">Stocks where the highest number of Indian Mutual Funds changed positions</div>
    </div>
    <div style="display:grid; grid-template-columns:1fr 1fr; gap:20px;">
      {_box("Fresh Entry (Most MFs Bought)", "#4ade80", data["fresh_entry"])}
      {_box("Complete Exit (Most MFs Exited)", "#f87171", data["complete_exit"])}
      {_box("Stake Increased", "#38bdf8", data["stake_increased"])}
      {_box("Stake Reduced", "#fbbf24", data["stake_reduced"])}
    </div>
    """
    return _render_html_to_png(_shell(body, data["date_label"], data["source_label"]), output_path)

def render_fii_dii_card(data: dict, output_path: Path) -> Path:
    def _row(label: str, val_cr: float, mtd_cr: float) -> str:
        col = "#4ade80" if val_cr >= 0 else "#f87171"
        sign = "+" if val_cr >= 0 else ""
        msign = "+" if mtd_cr >= 0 else ""
        return f"""
        <div class="card-panel" style="display:flex; justify-content:space-between; align-items:center; border-color:{col}; padding:30px 34px;">
          <div>
            <div style="font-size:34px; font-weight:900; color:#ffffff;">{label}</div>
            <div style="font-size:22px; color:#a7c9bc; margin-top:6px;">Month-to-Date: <strong style="color:#f6dc93;">{msign}₹{mtd_cr:,.2f} Cr</strong></div>
          </div>
          <div style="font-size:52px; font-weight:900; color:{col};">{sign}₹{val_cr:,.2f} Cr</div>
        </div>"""
    body = f"""
    <div>
      <span class="tag-pill pill-gold">INSTITUTIONAL CASH FLOW</span>
      <div style="font-size:54px; font-weight:900; margin-top:14px;">FII vs DII Daily Activity</div>
      <div style="font-size:24px; color:#b8d7cb; margin-top:8px;">NSE Provisional Cash Market Data</div>
    </div>
    {_row("FII / FPI Net Flow", data["fii_net_cr"], data["fii_mtd_cr"])}
    {_row("DII Net Flow", data["dii_net_cr"], data["dii_mtd_cr"])}
    """
    return _render_html_to_png(_shell(body, data["date_label"], data["source_label"]), output_path)
