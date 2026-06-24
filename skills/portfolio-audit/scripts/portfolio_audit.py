"""
Daily Portfolio Audit — Curated Wealth Partners
-------------------------------------------------------
Reads the most recent batch of Asset Allocation Audit PDFs and flags:
  1. Any account that FAILED the audit
  2. High cash / MMF balances (> CASH_THRESHOLD %)
  3. Significant unclassified positions (> UNCLASSIFIED_THRESHOLD %)
  4. Fixed Income or Equity drift exceeding DRIFT_THRESHOLD %

Supports both filename conventions:
  - New:  "Pass - Client - Account.pdf"
  - Old:  "AA - Client - Account - Pass/Fail (timestamp).pdf"

Run directly on Windows (where OneDrive files are synced locally):
    python portfolio_audit.py

To enable email: fill in SMTP_PASSWORD below (use an App Password from
your Microsoft 365 account: aka.ms/mfasetup).
"""

import os, re, glob, smtplib, sys
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from datetime import datetime

# ─── CONFIGURATION ─────────────────────────────────────────────────────────────

PORTFOLIO_DIR = r"C:\Users\rr\Curated Wealth Partners\Curated Wealth Partners - Curated Wealth Partners\Portfolios\Output"

CASH_THRESHOLD         = 2.0   # % — flag Cash & Equivalents above this
UNCLASSIFIED_THRESHOLD = 5.0   # % — flag Unclassified above this
DRIFT_THRESHOLD        = 15.0  # % — flag any asset class |Var %| above this

# Email (optional) — leave SMTP_PASSWORD empty to skip sending
SMTP_ENABLED  = False
SMTP_SERVER   = "smtp.office365.com"
SMTP_PORT     = 587
SMTP_USER     = "rr@curatedwealthpartners.com"
SMTP_PASSWORD = ""   # ← paste your M365 App Password here, then set SMTP_ENABLED = True
EMAIL_TO      = "rr@curatedwealthpartners.com"
EMAIL_FROM    = "rr@curatedwealthpartners.com"

# ─── END CONFIGURATION ─────────────────────────────────────────────────────────


def parse_row_pcts(line):
    """
    Extract percentage values from an asset-class summary row.
    Returns [weight%, target%, var%] or fewer if not all present.
    Handles numbers like '31.7 %', '-17.3%', '( 0.9%)'
    """
    pcts = re.findall(r'-?\s*\d+\.\d+\s*%', line)
    return [float(p.replace(' ', '').replace('%', '')) for p in pcts]


def parse_pdf(pdf_path):
    """Parse one audit PDF and return a result dict."""
    try:
        import pdfplumber
    except ImportError:
        sys.exit("pdfplumber not installed. Run: pip install pdfplumber")

    fname = os.path.basename(pdf_path)

    # ── Parse filename ──
    # New format:  "Pass - Client - Account.pdf"
    # Old format:  "AA - Client - Account - Pass/Fail (timestamp).pdf"
    result = "Unknown"
    client = ""
    account = ""

    m_new = re.match(r'^(Pass|Fail)\s*-\s*(.+?)\s*-\s*(.+?)\.pdf$', fname, re.IGNORECASE)
    m_old = re.match(r'^AA\s*-\s*(.+?)\s*-\s*(.+?)\s*-\s*(Pass|Fail)', fname, re.IGNORECASE)

    if m_new:
        result  = m_new.group(1).capitalize()
        client  = m_new.group(2).strip()
        account = m_new.group(3).strip()
    elif m_old:
        client  = m_old.group(1).strip()
        account = m_old.group(2).strip()
        result  = m_old.group(3).capitalize()
    else:
        # Fall back to reading PDF for result
        client  = fname.replace('.pdf', '')
        account = ""

    # ── Read PDF text ──
    with pdfplumber.open(pdf_path) as pdf:
        text = "".join(p.extract_text() or "" for p in pdf.pages)

    lines = text.splitlines()

    # Confirm result from content if possible
    if "Audit: Fail" in text:
        result = "Fail"
    elif "Audit: Pass" in text:
        result = "Pass"

    def find_row(prefix):
        for l in lines:
            if l.strip().startswith(prefix):
                pcts = parse_row_pcts(l)
                if pcts:
                    return pcts
        return []

    cash_pcts = find_row("Cash & Equiv")
    fi_pcts   = find_row("Fixed Income ")
    eq_pcts   = find_row("Equity ")
    unc_pcts  = find_row("Unclassified ")

    cash_wt  = cash_pcts[0] if len(cash_pcts) > 0 else None
    cash_tgt = cash_pcts[1] if len(cash_pcts) > 1 else None
    fi_wt    = fi_pcts[0]   if len(fi_pcts) > 0   else None
    fi_var   = fi_pcts[2]   if len(fi_pcts) > 2   else None
    eq_wt    = eq_pcts[0]   if len(eq_pcts) > 0   else None
    eq_var   = eq_pcts[2]   if len(eq_pcts) > 2   else None
    unc_wt   = unc_pcts[0]  if len(unc_pcts) > 0  else None

    # ── Generate flags ──
    flags = []

    if result == "Fail":
        flags.append("❌ AUDIT FAIL")

    if cash_wt is not None and cash_wt > CASH_THRESHOLD:
        tgt_str = f" (target {cash_tgt:.1f}%)" if cash_tgt is not None else ""
        flags.append(f"💰 High cash/MMF: {cash_wt:.1f}%{tgt_str}")

    if unc_wt is not None and abs(unc_wt) > UNCLASSIFIED_THRESHOLD:
        flags.append(f"⚠️  Unclassified: {unc_wt:.1f}%")

    if fi_var is not None and abs(fi_var) > DRIFT_THRESHOLD:
        flags.append(f"📉 Fixed Income drift: {fi_var:+.1f}%")

    if eq_var is not None and abs(eq_var) > DRIFT_THRESHOLD:
        flags.append(f"📊 Equity drift: {eq_var:+.1f}%")

    return {
        "client":   client,
        "account":  account,
        "result":   result,
        "cash_wt":  cash_wt,
        "fi_wt":    fi_wt,
        "fi_var":   fi_var,
        "eq_wt":    eq_wt,
        "eq_var":   eq_var,
        "unc_wt":   unc_wt,
        "flags":    flags,
        "path":     pdf_path,
    }


def find_latest_batch(base_dir):
    """Return the path of the most recently created batch subfolder."""
    subfolders = [
        d for d in glob.glob(os.path.join(base_dir, "*"))
        if os.path.isdir(d) and re.match(r'\d{4}\.\d{2}\.\d{2}', os.path.basename(d))
    ]
    return sorted(subfolders)[-1] if subfolders else None


def find_ryan_subfolder(batch_folder):
    """Return the path of the 'Ryan to monitor' subfolder if it exists, else None."""
    for name in os.listdir(batch_folder):
        if re.search(r'ryan', name, re.IGNORECASE) and os.path.isdir(os.path.join(batch_folder, name)):
            return os.path.join(batch_folder, name)
    return None


def collect_pdfs(batch_folder):
    """
    Collect all PDFs from the batch folder (root + all subfolders).
    Returns a list of dicts: {path, ryan_client (bool)}
    The 'Ryan to monitor' subfolder PDFs are flagged as ryan_client=True.
    """
    ryan_folder = find_ryan_subfolder(batch_folder)
    ryan_paths  = set()
    if ryan_folder:
        ryan_paths = {p.lower() for p in glob.glob(os.path.join(ryan_folder, "*.pdf"))}

    # Collect all PDFs recursively (root + subfolders)
    all_pdfs = glob.glob(os.path.join(batch_folder, "**", "*.pdf"), recursive=True)
    # Also include root-level PDFs (in case glob misses them on some OS)
    all_pdfs += glob.glob(os.path.join(batch_folder, "*.pdf"))
    # Deduplicate
    seen = set()
    result = []
    for p in sorted(set(all_pdfs)):
        if p.lower() not in seen:
            seen.add(p.lower())
            result.append({"path": p, "ryan_client": p.lower() in ryan_paths})
    return result


def _summary_table_rows(results):
    """Return formatted table rows for a list of results."""
    rows = []
    for r in sorted(results, key=lambda x: (x["result"] != "Fail", x["client"])):
        status = "FAIL" if r["result"] == "Fail" else "pass"
        cash   = f"{r['cash_wt']:.1f}%" if r["cash_wt"] is not None else "—"
        eq     = f"{r['eq_wt']:.1f}%" if r["eq_wt"] is not None else "—"
        fi     = f"{r['fi_wt']:.1f}%" if r["fi_wt"] is not None else "—"
        warn   = " ⚠" if r["flags"] and r["result"] != "Fail" else ""
        rows.append(f"  {status:<6}  {r['client']:<22} {r['account']:<26} {cash:>5} {eq:>7} {fi:>7}{warn}")
    return rows


def build_report(results, batch_folder, run_time):
    ryan_results = [r for r in results if r.get("ryan_client")]
    main_results = [r for r in results if not r.get("ryan_client")]
    flagged      = [r for r in results if r["flags"]]
    batch        = os.path.basename(batch_folder)

    lines = []
    lines.append("=" * 68)
    lines.append("  CURATED WEALTH PARTNERS — DAILY PORTFOLIO AUDIT")
    lines.append(f"  Batch:     {batch}")
    lines.append(f"  Run time:  {run_time}")
    lines.append(f"  Portfolios: {len(results)} total ({len(ryan_results)} Ryan Clients)  |  {len(flagged)} flagged")
    lines.append("=" * 68)

    # ── Action Required ──
    if flagged:
        lines.append(f"\n🚨  ACTION REQUIRED ({len(flagged)} portfolios)\n")
        for r in sorted(flagged, key=lambda x: (x["result"] != "Fail", x.get("ryan_client", False), x["client"])):
            tag    = "FAIL  " if r["result"] == "Fail" else "pass  "
            ryan_m = " [Ryan]" if r.get("ryan_client") else ""
            lines.append(f"  {tag} {r['client']} — {r['account']}{ryan_m}")
            for f in r["flags"]:
                lines.append(f"         {f}")
            lines.append("")
    else:
        lines.append("\n✅  All portfolios pass — no issues found.\n")

    # ── Ryan Clients section (if subfolder present) ──
    if ryan_results:
        ryan_flagged = [r for r in ryan_results if r["flags"]]
        lines.append(f"\n{'─'*68}")
        lines.append(f"  👤 RYAN CLIENTS ({len(ryan_results)} portfolios, {len(ryan_flagged)} flagged)")
        lines.append(f"{'─'*68}")
        lines.append(f"  {'Status':<6}  {'Client':<22} {'Account':<26} {'Cash':>5} {'Equity':>7} {'FI':>7}")
        lines.append("  " + "─" * 72)
        lines.extend(_summary_table_rows(ryan_results))

    # ── Full summary table ──
    lines.append(f"\n{'─'*68}")
    label = "ALL PORTFOLIOS" if not ryan_results else "ALL OTHER PORTFOLIOS"
    lines.append(f"  {label} ({len(main_results)})")
    lines.append(f"{'─'*68}")
    lines.append(f"  {'Status':<6}  {'Client':<22} {'Account':<26} {'Cash':>5} {'Equity':>7} {'FI':>7}")
    lines.append("  " + "─" * 72)
    lines.extend(_summary_table_rows(main_results))

    lines.append("")
    lines.append("=" * 68)
    return "\n".join(lines)


def send_email(subject, body):
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"]    = EMAIL_FROM
    msg["To"]      = EMAIL_TO
    msg.attach(MIMEText(body, "plain"))
    html = f"<html><body><pre style='font-family:Consolas,monospace;font-size:13px'>{body}</pre></body></html>"
    msg.attach(MIMEText(html, "html"))
    with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as s:
        s.starttls()
        s.login(SMTP_USER, SMTP_PASSWORD)
        s.send_message(msg)
    print(f"✉️  Email sent to {EMAIL_TO}")


def main():
    run_time = datetime.now().strftime("%A, %B %d, %Y at %I:%M %p")
    batch    = find_latest_batch(PORTFOLIO_DIR)

    if not batch:
        print(f"❌ No batch folders found in:\n   {PORTFOLIO_DIR}")
        sys.exit(1)

    pdf_entries = collect_pdfs(batch)
    if not pdf_entries:
        print("❌ No PDFs in latest batch folder.")
        sys.exit(1)

    ryan_count = sum(1 for e in pdf_entries if e["ryan_client"])
    print(f"📂 Batch: {os.path.basename(batch)}")
    print(f"   {len(pdf_entries)} PDFs found ({ryan_count} in Ryan to monitor)\n")

    results = []
    for entry in pdf_entries:
        try:
            r = parse_pdf(entry["path"])
            r["ryan_client"] = entry["ryan_client"]
            results.append(r)
        except Exception as e:
            print(f"   ⚠ Skipped {os.path.basename(entry['path'])}: {e}")

    report = build_report(results, batch, run_time)
    print(report)

    flagged = sum(1 for r in results if r["flags"])
    subj = (
        f"⚠️ Portfolio Audit — {flagged} Issue(s) — {datetime.now():%b %d, %Y}"
        if flagged else
        f"✅ Portfolio Audit — All Clear — {datetime.now():%b %d, %Y}"
    )

    if SMTP_ENABLED and SMTP_PASSWORD:
        send_email(subj, report)
    else:
        print("\n💡 Email not sent. Set SMTP_PASSWORD and SMTP_ENABLED=True in portfolio_audit.py to enable.")

    return report


if __name__ == "__main__":
    main()
                                                                                                                                                  