import json
import re
from datetime import datetime, timezone, timedelta
from urllib.parse import urljoin
import requests
from bs4 import BeautifulSoup
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

PORTALS = [
    {"id": "wbpsc", "name": "WBPSC", "cat": "WB", "url": "https://psc.wb.gov.in/"},
    {"id": "wbpolice", "name": "WB Police Recruitment", "cat": "WB", "url": "https://wbpolice.gov.in/wbp/common/WBP_RecruitmentNew.aspx"},
    {"id": "wbssc_new", "name": "WBSSC (New)", "cat": "WB", "url": "https://www.westbengalssc.com/otr/recruitment/"},
    {"id": "wbssc_old", "name": "WBSSC (Old)", "cat": "WB", "url": "https://old.westbengalssc.com/sscorg/wbssc/home/"},
    {"id": "wbsedcl", "name": "WBSEDCL Careers", "cat": "WB", "url": "https://www.wbsedcl.in/irj/go/km/docs/internet/new_website/careers.html"},
    {"id": "wbsetcl", "name": "WBSETCL Career", "cat": "WB", "url": "https://www.wbsetcl.in/career.php"},
    {"id": "wbhealth", "name": "WB Health", "cat": "WB", "url": "https://www.wbhealth.gov.in/"},
    {"id": "rrb", "name": "RRB Apply Portal", "cat": "Central", "url": "https://www.rrbapply.gov.in/#/auth/landing"},
    {"id": "ssc", "name": "SSC", "cat": "Central", "url": "https://ssc.gov.in/"},
    {"id": "upsc", "name": "UPSC", "cat": "Central", "url": "https://www.upsc.gov.in/home/"},
    {"id": "ibps", "name": "IBPS", "cat": "Central", "url": "https://www.ibps.in/"},
    {"id": "sbi", "name": "SBI Careers", "cat": "Central", "url": "https://sbi.bank.in/web/careers/current-openings"},
]

KEYWORDS = re.compile(
    r"(recruit|advt|advertisement|notice|notification|vacancy|apply|exam|engagement|walk-in|result|schedule|corrigendum|post|selection|merit)",
    re.IGNORECASE,
)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Accept-Language": "en-US,en;q=0.9",
}


def scrape_portal(portal):
    url = portal["url"]
    notices = []
    status = "ok"
    note = ""

    try:
        resp = requests.get(url, headers=HEADERS, timeout=20, verify=False)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")

        seen = set()
        for a in soup.find_all("a", href=True):
            text = " ".join(a.get_text(" ", strip=True).split())
            href = a["href"].strip()
            if len(text) < 12 or len(text) > 220:
                continue
            if href.startswith(("javascript:", "#", "mailto:", "tel:")):
                continue
            if KEYWORDS.search(text) or ".pdf" in href.lower():
                full_link = urljoin(url, href)
                key = (text.lower(), full_link)
                if key in seen:
                    continue
                seen.add(key)
                notices.append({
                    "title": text,
                    "link": full_link,
                    "is_pdf": ".pdf" in full_link.lower(),
                })
            if len(notices) >= 12:
                break

        if not notices:
            status = "js_or_empty"
            note = "JS-rendered portal or no direct HTML links found; check official link directly."
    except Exception as exc:
        status = "blocked_or_error"
        note = str(exc)[:140]

    return {
        "id": portal["id"],
        "name": portal["name"],
        "cat": portal["cat"],
        "url": url,
        "status": status,
        "note": note,
        "notices": notices,
    }


def main():
    ist = timezone(timedelta(hours=5, minutes=30))
    now_ist = datetime.now(ist).strftime("%Y-%m-%d %I:%M %p IST")

    results = [scrape_portal(p) for p in PORTALS]
    payload = {
        "last_updated": now_ist,
        "total_portals": len(results),
        "total_notices": sum(len(r["notices"]) for r in results),
        "portals": results,
    }

    with open("notices.json", "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    print(f"Updated notices.json at {now_ist} with {payload['total_notices']} items.")


if __name__ == "__main__":
    main()
