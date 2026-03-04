import os
import re
import sys
import time
import requests
import pandas as pd
from datetime import datetime, timezone
from urllib.parse import urlparse
from dotenv import load_dotenv

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
load_dotenv()

SERPAPI_KEY = os.getenv("SERPAPI_KEY")

# ============================================================
# QUERIES (42 total)
# ============================================================

QUERIES = [
    # Hebrew: core niche x major cities
    "מטפל זוגי תל אביב",
    "מטפלת זוגית תל אביב",
    "מטפל מיני תל אביב",
    "מטפלת מינית תל אביב",
    "יועץ זוגי ירושלים",
    "מטפל זוגי ירושלים",
    "מטפל מיני ירושלים",
    "מטפל זוגי חיפה",
    "מטפל מיני חיפה",
    "מטפלת מינית חיפה",
    # Hebrew: non-central cities
    "מטפל זוגי אשדוד",
    "מטפל זוגי נתניה",
    "מטפל זוגי ראשון לציון",
    "מטפל זוגי פתח תקווה",
    "מטפל זוגי באר שבע",
    "מטפל זוגי רמת גן",
    "מטפל זוגי הרצליה",
    "מטפל זוגי רחובות",
    "מטפל זוגי כפר סבא",
    "מטפל מיני אשדוד",
    "מטפל מיני נתניה",
    "מטפל מיני ראשון לציון",
    "יועץ זוגי באר שבע",
    "יועץ זוגי נתניה",
    # Hebrew: online / zoom
    "ייעוץ זוגי אונליין",
    "ייעוץ זוגי זום",
    "טיפול זוגי אונליין",
    "טיפול מיני אונליין",
    "טיפול זוגי בזום",
    # Hebrew: intent / semi-amateur
    "מטפל זוגי מחיר",
    "יועץ זוגי פרטי",
    "טיפול זוגי קליניקה",
    "טיפול מיני קליניקה",
    "מטפל מיני המלצות",
    # English: Israel-based
    "Couples therapist Tel Aviv",
    "Sex therapist Tel Aviv",
    "Couples therapy Israel online",
    "Relationship counselor Israel",
    "Couples therapist Haifa",
    "Couples therapist Jerusalem",
    "Sex therapist Israel",
    "Couple counseling Jerusalem",
]

# ============================================================
# CONSTANTS
# ============================================================

PLATFORM_HOSTS = [
    "wixsite.com", "wix.com", "wordpress.com", "site123.me", "site123.com",
    "squarespace.com", "webflow.io", "blogspot.com", "weebly.com",
    "jimdo.com", "strikingly.com",
]

CTA_KEYWORDS = [
    "contact", "book", "schedule", "appointment",
    "צור קשר", "צרו קשר", "לקביעת פגישה", "קבעו תור", "קביעת תור",
    "לתיאום שיחת היכרות", "שיחת היכרות", "השאירו פרטים", "השאר פרטים",
    "דברו איתי", "דבר איתנו", "ליצירת קשר", "זמנו פגישה",
]

NICHE_KEYWORDS = [
    "טיפול", "מטפל", "מטפלת", "יועץ", "יועצת", "ייעוץ",
    "פסיכולוג", "פסיכותרפ", "פסיכוטרפ",
    "זוגי", "זוגית", "זוגיות", "מיני", "מינית",
    "משפחתי", "משפחתית", "הורים", "נפשי", "רגשי", "רגשית",
    "קליני", "קלינית", "סקסולוג", "טנטרה",
    "therap", "psycholog", "counseli", "counselor", "couples",
    "sexual", "sex ", "cbt", "psychother", "sexolog",
    "family", "marriage", "relationship", "mental health",
    "clinical", "psychiatr", "lpc", "mft",
]

INSTITUTE_KEYWORDS = [
    "מכון", "מרכז", "קליניקה", "עמותה", "אקדמיה", "בית ספר",
    "קבוצה", "צוות", "מרפאה", "לימודי", "קורס", "הכשרה",
    "academy", "institute", "center", "centre", "clinic",
    "group", "team", "associates", "training", "course",
]

BLACKLIST_NAME_KEYWORDS = [
    "דיטייל", "detail zone", "ציפוי ננו", "דיטיילינג",
    "אינסטלטור", "נזילות", "מקור מים",
    "עיסוי תינוקות", "בייבי יוגה", "דולה",
]

CITIES = [
    "תל אביב", "Tel Aviv", "חיפה", "Haifa", "ירושלים", "Jerusalem",
    "רמת גן", "Ramat Gan", "הרצליה", "Herzliya", "נתניה", "Netanya",
    "באר שבע", "Beer Sheva", "ראשון לציון", "Rishon LeZion",
    "פתח תקווה", "Petah Tikva", "אשדוד", "Ashdod",
    "רחובות", "Rehovot", "כפר סבא", "Kfar Saba",
]

# ============================================================
# HIGH-VALUE BUILD LEADS — DIRECTORY & ANTIQUATED CONFIG
# ============================================================

DIRECTORY_SITES = [
    "betipulnet.co.il",
    "hebpsy.net",
    "psychology.org.il",
    "alhasapa.co.il",
]

SOCIAL_DOMAINS = [
    "facebook.com", "instagram.com", "twitter.com",
    "linkedin.com", "youtube.com", "tiktok.com",
]

DIRECTORY_SEARCH_QUERIES = [
    "מטפל זוגי site:betipulnet.co.il",
    "מטפלת זוגית site:betipulnet.co.il",
    "מטפל מיני site:betipulnet.co.il",
    "יועץ זוגי site:betipulnet.co.il",
    "מטפל זוגי site:hebpsy.net",
    "מטפלת זוגית site:hebpsy.net",
    "מטפל מיני site:hebpsy.net",
    "מטפל זוגי site:psychology.org.il",
    "מטפלת זוגית site:psychology.org.il",
]

CMS_MARKERS = [
    "wp-content", "wp-includes",       # WordPress (self-hosted)
    "wixsite.com", "wixstatic.com",    # Wix
    "squarespace.com",                  # Squarespace
    "elementor",                        # Elementor (WordPress builder)
    "divi",                             # Divi builder
    "bootstrap",                        # Bootstrap (modern framework)
    "tailwindcss",                      # Tailwind
    "react", "vue.js", "angular",      # Modern JS frameworks
    "gatsby", "next.js", "nuxt",       # SSG/SSR
    "site123", "webflow", "weebly",    # Hosted builders
    "jimdo", "strikingly",
]


# ============================================================
# HELPERS
# ============================================================

def normalize_phone(raw_phone):
    """Normalize Israeli phone to +972XXXXXXXXX format."""
    if not raw_phone or pd.isna(raw_phone):
        return "", "unknown"
    digits = re.sub(r"[^\d+]", "", str(raw_phone))
    if digits.startswith("+972"):
        pass
    elif digits.startswith("972"):
        digits = "+" + digits
    elif digits.startswith("0"):
        digits = "+972" + digits[1:]
    else:
        return digits, "unknown"

    suffix = digits[4:]  # after +972
    if suffix and suffix[0] in "57" and len(suffix) == 9:
        return digits, "mobile"
    elif suffix and suffix[0] in "234689" and len(suffix) == 8:
        return digits, "landline"
    return digits, "unknown"


def normalize_url_for_dedup(url):
    """Normalize URL for deduplication."""
    if not url:
        return ""
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    if host.startswith("www."):
        host = host[4:]
    return f"{host}{parsed.path}".rstrip("/").lower()


def detect_platform(url):
    hostname = (urlparse(url).hostname or "").lower()
    for ph in PLATFORM_HOSTS:
        if hostname.endswith(ph) or hostname == ph:
            if "wix" in ph:
                return "Wix"
            if "wordpress" in ph:
                return "WordPress.com"
            if "site123" in ph:
                return "Site123"
            if "squarespace" in ph:
                return "Squarespace"
            return "Subdomain"
    return "Custom"


def extract_city(address):
    if not address:
        return ""
    for city in CITIES:
        if city.lower() in address.lower():
            return city
    return address.split(",")[0].strip() if "," in address else ""


def check_niche(name, html_text=""):
    """Check if business is couples/sex therapy related."""
    combined = (str(name) + " " + html_text).lower()
    for kw in BLACKLIST_NAME_KEYWORDS:
        if kw in str(name).lower():
            return False
    for kw in NICHE_KEYWORDS:
        if kw in combined:
            return True
    return False


def check_institute(name):
    name_lower = str(name).lower()
    for kw in INSTITUTE_KEYWORDS:
        if kw in name_lower:
            return True
    if re.search(r"המרכז\s+ל", str(name)):
        return True
    return False


def is_directory_url(url):
    """Return True if URL belongs to a therapist directory (not an independent site)."""
    if not url:
        return False
    hostname = (urlparse(url).hostname or "").lower()
    return any(d in hostname for d in DIRECTORY_SITES)


def _has_cms_markers(html):
    """Return True if raw HTML contains signs of a modern CMS or framework."""
    hl = html.lower()
    return any(m in hl for m in CMS_MARKERS)


def get_domain_age_years(url):
    """Return domain age in years via WHOIS, or None if unavailable."""
    try:
        import whois
        hostname = (urlparse(url).hostname or "").lower()
        if hostname.startswith("www."):
            hostname = hostname[4:]
        # For .co.il / .org.il style TLDs keep 3 parts; otherwise keep 2
        parts = hostname.split(".")
        if len(parts) >= 3 and parts[-2] in ("co", "org", "net", "gov"):
            hostname = ".".join(parts[-3:])
        elif len(parts) >= 2:
            hostname = ".".join(parts[-2:])
        w = whois.whois(hostname)
        creation = w.creation_date
        if isinstance(creation, list):
            creation = creation[0]
        if creation:
            if creation.tzinfo is None:
                creation = creation.replace(tzinfo=timezone.utc)
            age = (datetime.now(timezone.utc) - creation).days / 365.25
            return round(age, 1)
    except Exception:
        pass
    return None


def check_antiquated_tech(insp, domain_age_years=None):
    """
    Returns (is_antiquated: bool, reasons: list[str]).
    Criteria:
      - No mobile viewport meta tag
      - Platform is Custom with no CMS markers (plain HTML)
      - Domain registered 10+ years ago
    Antiquated = at least 2 of the above signals.
    """
    if insp["website_status"] != "ok":
        return False, []
    reasons = []
    if insp["mobile_friendly"] is False:
        reasons.append("No mobile viewport")
    if insp.get("has_cms_markers") is False and insp["platform"] == "Custom":
        reasons.append("Plain HTML (no CMS)")
    if domain_age_years is not None and domain_age_years >= 10:
        reasons.append(f"Domain {int(domain_age_years)}y old")
    return len(reasons) >= 2, reasons


def search_google(query):
    """
    Use SerpApi Google (non-Maps) engine to find directory profile links.
    Returns list of {profile_url, title}.
    """
    params = {
        "engine": "google",
        "q": query,
        "api_key": SERPAPI_KEY,
        "hl": "iw",
        "gl": "il",
        "num": 10,
    }
    resp = requests.get("https://serpapi.com/search", params=params, timeout=30)
    if resp.status_code != 200:
        return []
    results = []
    for r in resp.json().get("organic_results", []):
        link = r.get("link", "")
        if link and any(d in link for d in DIRECTORY_SITES):
            results.append({"profile_url": link, "title": r.get("title", "")})
    return results


def scrape_directory_profile(profile_url):
    """
    Fetch a therapist's directory profile page.
    Returns {name, phone, external_website, profile_url}.
    external_website is the therapist's own domain (empty string if none listed).
    """
    result = {"name": "", "phone": "", "external_website": "", "profile_url": profile_url}
    try:
        resp = requests.get(profile_url, timeout=15, headers={
            "User-Agent": "Mozilla/5.0 (Linux; Android 10) AppleWebKit/537.36"
        })
        html = resp.text

        # Name: h1 preferred, fallback to <title>
        h1 = re.search(r'<h1[^>]*>([^<]+)</h1>', html, re.IGNORECASE)
        if h1:
            result["name"] = h1.group(1).strip()
        else:
            t = re.search(r'<title[^>]*>([^<]+)</title>', html, re.IGNORECASE)
            if t:
                result["name"] = t.group(1).split("|")[0].split("–")[0].split("-")[0].strip()

        # Phone: Israeli mobile/landline pattern
        phone_m = re.search(
            r'\b0(?:5[0-9]|[2-4][0-9]|7[2-9]|8[0-9]|9[0-9])[-\s]?\d{3}[-\s]?\d{4}\b', html
        )
        if phone_m:
            result["phone"] = phone_m.group(0)

        # External website: any href not pointing to a directory, social, or bare anchor
        skip = DIRECTORY_SITES + SOCIAL_DOMAINS + ["google.com", "apple.com", "microsoft.com"]
        for m in re.finditer(r'href=["\']([^"\'#\s]+)["\']', html):
            href = m.group(1)
            parsed = urlparse(href)
            netloc = (parsed.netloc or "").lower()
            if not netloc or parsed.scheme not in ("http", "https"):
                continue
            if any(s in netloc for s in skip):
                continue
            result["external_website"] = href
            break

    except requests.RequestException:
        pass
    return result


# ============================================================
# SEARCH
# ============================================================

def search_businesses(query):
    url = "https://serpapi.com/search"
    params = {
        "engine": "google_maps",
        "q": query,
        "api_key": SERPAPI_KEY,
        "hl": "iw",
        "google_domain": "google.co.il",
    }
    response = requests.get(url, params=params, timeout=30)
    if response.status_code != 200:
        print(f"  [ERR] SerpApi {response.status_code}: {response.text[:500]}")
        response.raise_for_status()

    results = []
    for place in response.json().get("local_results", []):
        website = place.get("website", "")
        if website and "facebook.com" in website:
            website = ""  # strip facebook-only, but keep the lead
        results.append({
            "name": place.get("title", ""),
            "address": place.get("address", ""),
            "phone_raw": place.get("phone", ""),
            "website": website,
            "rating": place.get("rating"),
            "reviews": place.get("reviews"),
        })
    return results


# ============================================================
# WEBSITE INSPECTION
# ============================================================

def inspect_website(url):
    """Fetch website and extract all signals including CTA/conversion checks."""
    r = {
        "website_status": "none",
        "ssl": False,
        "platform": "none",
        "mobile_friendly": None,
        "has_cms_markers": None,     # None = unknown (no website fetched)
        "wa_hard": False,
        "wa_soft": False,
        "has_form": False,
        "form_looks_valid": None,    # True/False/None(unknown)
        "has_email": False,
        "email_address": "",
        "has_tel": False,
        "cta_above_fold": None,      # True/False/None(unknown)
        "has_contact_action": None,   # True/False/None(unknown)
        "has_booking_link": False,
        "facebook_url": "",
        "instagram_url": "",
        "html_text": "",
        "notes": [],
    }

    if not url:
        return r

    r["platform"] = detect_platform(url)

    try:
        resp = requests.get(url, timeout=15, headers={
            "User-Agent": "Mozilla/5.0 (Linux; Android 10) AppleWebKit/537.36"
        })
        r["website_status"] = "ok"
        r["ssl"] = resp.url.lower().startswith("https://")

        html = resp.text
        hl = html.lower()
        r["html_text"] = re.sub(r"<[^>]+>", " ", html)[:5000]  # for niche check
        r["has_cms_markers"] = _has_cms_markers(html)

        # Viewport
        r["mobile_friendly"] = ('name="viewport"' in hl or "name='viewport'" in hl)

        # --- WhatsApp hard links (wa.me / api.whatsapp.com / whatsapp://) ---
        for pat in [r'href=["\']https?://wa\.me/', r'href=["\']https?://api\.whatsapp\.com/',
                    r'href=["\']whatsapp://send']:
            if re.search(pat, hl):
                r["wa_hard"] = True
                break

        # WhatsApp soft signals (text/icon only — NOT confirmed)
        if not r["wa_hard"]:
            for pat in ["whatsapp", "וואטסאפ", "ווטסאפ", "fa-whatsapp"]:
                if pat in hl:
                    r["wa_soft"] = True
                    break

        # --- Contact form detection + lightweight validation ---
        r["has_form"] = "<form" in hl
        if r["has_form"]:
            # Check if form looks functional: has action or JS handler + inputs
            form_match = re.search(r'<form[^>]*>(.*?)</form>', hl, re.DOTALL)
            if form_match:
                form_html = form_match.group(0)
                has_action = 'action=' in form_html or 'onsubmit=' in form_html
                has_inputs = '<input' in form_html or '<textarea' in form_html
                r["form_looks_valid"] = has_action and has_inputs
            else:
                r["form_looks_valid"] = None  # unknown

        # --- Email (mailto:) ---
        mailto = re.search(r'href=["\']mailto:([^"\'?]+)', hl)
        if mailto:
            r["has_email"] = True
            r["email_address"] = mailto.group(1).strip()

        # --- Tel link (clickable phone) ---
        r["has_tel"] = "tel:" in hl

        # --- Booking links ---
        booking_patterns = [
            "calendly.com", "acuityscheduling.com", "cal.com",
            "booking", "לקביעת תור", "קבעו תור", "schedule",
        ]
        for bp in booking_patterns:
            if bp in hl:
                r["has_booking_link"] = True
                break

        # --- CTA above fold (first ~25k chars) ---
        above_fold = hl[:25000]
        cta_found = False
        for kw in CTA_KEYWORDS:
            if kw.lower() in above_fold:
                cta_found = True
                break
        r["cta_above_fold"] = cta_found

        # --- Has any contact action (at least one working path) ---
        r["has_contact_action"] = any([
            r["has_tel"],
            r["has_email"],
            r["wa_hard"],
            r["has_booking_link"],
            r["has_form"] and r["form_looks_valid"] is not False,
        ])

        # --- Social ---
        fb = re.search(r'href=["\']([^"\']*facebook\.com[^"\']*)', hl)
        if fb:
            r["facebook_url"] = fb.group(1)
        ig = re.search(r'href=["\']([^"\']*instagram\.com[^"\']*)', hl)
        if ig:
            r["instagram_url"] = ig.group(1)

        # --- Content length ---
        text_only = re.sub(r"\s+", " ", r["html_text"]).strip()
        if len(text_only) < 300:
            r["notes"].append("Very short content")

        if not r["ssl"]:
            r["notes"].append("No HTTPS")
        if not r["mobile_friendly"]:
            r["notes"].append("No viewport")

    except requests.RequestException as e:
        r["website_status"] = "broken"
        r["notes"].append("Fetch error")

    return r


# ============================================================
# CLASSIFY WEBSITE QUALITY
# ============================================================

def classify_website_quality(insp):
    """Returns: strong / basic / weak / outdated / none."""
    if insp["website_status"] == "none":
        return "none"
    if insp["website_status"] == "broken":
        return "weak"

    conv = sum([
        insp["wa_hard"],
        insp["has_form"] or insp["has_email"],
        insp["cta_above_fold"],
    ])
    infra = 0
    if not insp["ssl"]:
        infra += 1
    if insp["platform"] in ("Subdomain", "Wix", "Site123"):
        infra += 1
    if insp["mobile_friendly"] is False:
        infra += 1
    if any("Very short" in n for n in insp["notes"]):
        infra += 1

    if conv >= 2 and infra == 0:
        return "strong"
    if conv >= 2:
        return "basic"
    if conv == 1:
        return "basic"
    if infra >= 1:
        return "weak"
    return "outdated"


# ============================================================
# BUILD REACHABLE CHANNELS
# ============================================================

def build_reachable_channels(insp, phone_type):
    channels = []
    if insp["wa_hard"]:
        channels.append("whatsapp")
    if phone_type in ("mobile", "landline"):
        channels.append("phone")
    if insp["has_email"]:
        channels.append("email")
    if insp["has_form"]:
        channels.append("contact_form")
    if insp["facebook_url"]:
        channels.append("facebook")
    if insp["instagram_url"]:
        channels.append("instagram")
    return channels if channels else ["none"]


# ============================================================
# CTA ISSUE DETECTION + CONVERSION RISK SCORE
# ============================================================

def detect_cta_issue(insp):
    """Determine the primary CTA issue type.

    Returns one of:
      missing_cta, no_clickable_actions, form_broken, whatsapp_missing,
      phone_not_clickable, booking_missing, unknown, none
    """
    if insp["website_status"] != "ok":
        return "unknown"

    # Priority order: worst issues first
    if not insp["has_contact_action"]:
        return "no_clickable_actions"
    if insp["has_form"] and insp["form_looks_valid"] is False:
        return "form_broken"
    if not insp["cta_above_fold"]:
        return "missing_cta"
    if not insp["wa_hard"] and not insp["wa_soft"]:
        return "whatsapp_missing"
    if not insp["has_tel"]:
        return "phone_not_clickable"
    if not insp["has_booking_link"]:
        return "booking_missing"

    return "none"


def compute_conversion_risk(insp):
    """Compute conversion risk score 0-10. Higher = more broken/missing."""
    if insp["website_status"] == "none":
        return 10
    if insp["website_status"] == "broken":
        return 9

    score = 0

    # No CTA above fold (+3)
    if not insp["cta_above_fold"]:
        score += 3

    # No contact actions at all (+3)
    if not insp["has_contact_action"]:
        score += 3
    else:
        # Partial: missing individual actions
        if not insp["wa_hard"]:
            score += 1
        if not insp["has_tel"]:
            score += 1
        if not insp["has_form"] or insp["form_looks_valid"] is False:
            score += 1

    # Broken form specifically (+1 on top)
    if insp["has_form"] and insp["form_looks_valid"] is False:
        score += 1

    # No booking link (+1)
    if not insp["has_booking_link"]:
        score += 1

    # No email (+1)
    if not insp["has_email"]:
        score += 1

    return min(score, 10)


# ============================================================
# CLASSIFY LEAD STATE
# ============================================================

def classify_lead_state(lead):
    """
    ready = niche_confirmed + not institute + has phone +
            (website broken/none OR quality weak/outdated OR cta_issue != none)
    unqualified = institute OR not niche OR no phone
    needs_verify = everything else
    """
    if lead["institute_flag"]:
        return "unqualified"
    if not lead["niche_confirmed"]:
        return "unqualified"
    if not lead["phone_normalized"]:
        return "unqualified"

    ws = lead["website_status"]
    wq = lead["website_quality"]
    cta_issue = lead["cta_issue_type"]

    # Ready: broken/no website OR weak/outdated quality OR has CTA/conversion problems
    if ws in ("broken", "none"):
        return "ready"
    if wq in ("weak", "outdated"):
        return "ready"
    if cta_issue != "none":
        return "ready"

    # Has phone but only channel, or basic/strong with no conversion issues
    channels = lead["reachable_channels"]
    if channels == "phone" or channels == "none":
        return "needs_verify"

    if wq in ("basic", "strong"):
        return "needs_verify"

    return "needs_verify"


# ============================================================
# MAIN
# ============================================================

def main():
    print("=" * 60)
    print("FULL PIPELINE RE-RUN — MASTER DATASET")
    print("=" * 60)
    print()

    # --- STEP 1: Search all queries, collect raw results ---
    raw_results = []
    for i, query in enumerate(QUERIES, 1):
        print(f"[{i}/{len(QUERIES)}] {query}")
        try:
            results = search_businesses(query)
            raw_results.extend(results)
            print(f"  -> {len(results)} results")
        except Exception as e:
            print(f"  -> ERROR: {e}")
        time.sleep(1)

    print()
    print(f"Raw results (before dedup): {len(raw_results)}")

    # --- STEP 2: Deduplicate by website first, then by phone ---
    dedup_by_website = {}
    no_website = []

    for biz in raw_results:
        url = biz["website"]
        if not url:
            no_website.append(biz)
            continue
        key = normalize_url_for_dedup(url)
        if key not in dedup_by_website:
            dedup_by_website[key] = biz
        else:
            # Keep the one with more data (phone populated)
            existing = dedup_by_website[key]
            if not existing.get("phone_raw") and biz.get("phone_raw"):
                dedup_by_website[key] = biz

    # Dedup no-website entries by phone
    dedup_by_phone_nw = {}
    for biz in no_website:
        pn, _ = normalize_phone(biz.get("phone_raw"))
        if pn and pn not in dedup_by_phone_nw:
            dedup_by_phone_nw[pn] = biz
        elif not pn:
            # No website AND no phone = skip
            pass

    website_deduped = len(raw_results) - len(dedup_by_website) - len(no_website)

    # Merge: website-deduped + no-website-phone-deduped
    all_businesses = list(dedup_by_website.values()) + list(dedup_by_phone_nw.values())

    # Second pass: dedup across both sets by phone
    seen_phones = {}
    final_businesses = []
    phone_deduped = 0
    for biz in all_businesses:
        pn, _ = normalize_phone(biz.get("phone_raw"))
        if pn:
            if pn in seen_phones:
                phone_deduped += 1
                # Keep the one with a website
                idx = seen_phones[pn]
                if not final_businesses[idx]["website"] and biz["website"]:
                    final_businesses[idx] = biz
                continue
            seen_phones[pn] = len(final_businesses)
        final_businesses.append(biz)

    print(f"After website dedup: removed ~{website_deduped}")
    print(f"After phone dedup: removed {phone_deduped}")
    print(f"Unique leads to process: {len(final_businesses)}")
    print("-" * 60)

    # --- STEP 3: Inspect each lead ---
    leads = []
    for i, biz in enumerate(final_businesses, 1):
        name = biz["name"]
        url = biz["website"]
        print(f"[{i}/{len(final_businesses)}] {name[:60]}")

        # Phone
        phone_normalized, phone_type = normalize_phone(biz.get("phone_raw"))

        # Website inspection
        insp = inspect_website(url)

        # Niche check (name + website text)
        niche_confirmed = check_niche(name, insp.get("html_text", ""))

        # Institute check
        institute_flag = check_institute(name)

        # Website quality
        website_quality = classify_website_quality(insp)

        # WhatsApp possible (best proxy)
        whatsapp_possible = insp["wa_hard"] or (phone_type == "mobile" and insp["wa_soft"])

        # Reachable channels
        channels = build_reachable_channels(insp, phone_type)
        # Add whatsapp to channels if wa_soft + mobile (as possible, not confirmed)
        if not insp["wa_hard"] and insp["wa_soft"] and phone_type == "mobile" and "whatsapp" not in channels:
            channels.insert(0, "whatsapp")

        channels_str = ", ".join(channels)

        # Build notes
        notes_parts = []
        if insp["website_status"] == "broken":
            notes_parts.append("Site unreachable")
        elif insp["website_status"] == "none":
            notes_parts.append("No website listed")
        notes_parts.extend(insp["notes"])
        if not niche_confirmed:
            notes_parts.append("Niche not confirmed")
        if institute_flag:
            notes_parts.append("Institute/org detected")
        notes_str = "; ".join(notes_parts) if notes_parts else ""

        # CTA / conversion analysis
        cta_issue = detect_cta_issue(insp)
        conv_risk = compute_conversion_risk(insp)

        # --- Antiquated tech detection ---
        # Only run WHOIS when site is live, custom-hosted, and already has 1+ signal
        domain_age_years = None
        antiquated = False
        antiquated_reason = ""
        if insp["website_status"] == "ok" and url and insp["platform"] == "Custom":
            _ant_prelim, _reasons_prelim = check_antiquated_tech(insp)
            # Check domain age if we have at least 1 antiquated signal already
            if _reasons_prelim:
                domain_age_years = get_domain_age_years(url)
            _ant_final, _reasons_final = check_antiquated_tech(insp, domain_age_years)
            antiquated = _ant_final
            antiquated_reason = "; ".join(_reasons_final)

        # Contact form status for CSV
        if not insp["has_form"]:
            form_present = False
            form_works = "unknown"
        else:
            form_present = True
            if insp["form_looks_valid"] is True:
                form_works = True
            elif insp["form_looks_valid"] is False:
                form_works = False
            else:
                form_works = "unknown"

        # CTA above fold for CSV
        if insp["website_status"] != "ok":
            cta_above_fold_val = "unknown"
            has_contact_action_val = "unknown"
        else:
            cta_above_fold_val = insp["cta_above_fold"]
            has_contact_action_val = insp["has_contact_action"]

        lead = {
            "name": name,
            "city": extract_city(biz.get("address", "")),
            "website": url,
            "website_status": insp["website_status"],
            "website_quality": website_quality,
            "phone_raw": biz.get("phone_raw", ""),
            "phone_normalized": phone_normalized,
            "phone_type": phone_type,
            "whatsapp_possible": whatsapp_possible,
            "email": insp["email_address"],
            "reachable_channels": channels_str,
            # CTA / conversion columns
            "has_cta_above_fold": cta_above_fold_val,
            "has_contact_action": has_contact_action_val,
            "contact_form_present": form_present,
            "contact_form_works": form_works,
            "whatsapp_link_present": insp["wa_hard"],
            "phone_clickable": insp["has_tel"] if insp["website_status"] == "ok" else "unknown",
            "cta_issue_type": cta_issue,
            "conversion_risk_score": conv_risk,
            # Classification
            "niche_confirmed": niche_confirmed,
            "institute_flag": institute_flag,
            "dedupe_key_website": normalize_url_for_dedup(url) if url else "",
            "dedupe_key_phone": phone_normalized,
            "lead_state": "",  # computed next
            "notes": notes_str,
            # High-value build lead signals
            "domain_age_years": domain_age_years,
            "antiquated": antiquated,
            "antiquated_reason": antiquated_reason,
        }
        lead["lead_state"] = classify_lead_state(lead)

        leads.append(lead)

        state_icon = {"ready": ">>", "needs_verify": "??", "unqualified": "XX"}
        risk_bar = "!" * min(conv_risk, 10)
        print(f"  {state_icon.get(lead['lead_state'], '  ')} {lead['lead_state']} | "
              f"quality={website_quality} | cta={cta_issue} | risk={conv_risk} {risk_bar}")

        time.sleep(0.3)

    print()
    print("=" * 60)

    # --- STEP 4: Build DataFrames and export ---
    df = pd.DataFrame(leads)

    # Sort: ready first, then needs_verify, then unqualified
    state_order = {"ready": 0, "needs_verify": 1, "unqualified": 2}
    df["_sort"] = df["lead_state"].map(state_order)
    df = df.sort_values("_sort").drop(columns=["_sort"])

    # Master all
    df.to_csv("output/master_all_leads.csv", index=False, encoding="utf-8-sig")

    # Splits
    ready = df[df["lead_state"] == "ready"]
    needs_verify = df[df["lead_state"] == "needs_verify"]
    unqualified = df[df["lead_state"] == "unqualified"]

    ready.to_csv("output/master_ready.csv", index=False, encoding="utf-8-sig")
    if len(needs_verify):
        needs_verify.to_csv("output/master_needs_verify.csv", index=False, encoding="utf-8-sig")
    unqualified.to_csv("output/master_unqualified.csv", index=False, encoding="utf-8-sig")

    # --- STEP 5: Build high_value_build_leads.csv ---
    print()
    print("=" * 60)
    print("HIGH-VALUE BUILD LEADS")
    print("=" * 60)

    hv_rows = []
    seen_hv_phones = set()

    # Pass A: filter leads already captured by the main pipeline
    for lead in leads:
        if lead.get("institute_flag") or not lead.get("niche_confirmed"):
            continue
        phone = lead["phone_normalized"] or lead["phone_raw"]

        if lead["website_status"] == "none" or is_directory_url(lead.get("website", "")):
            dir_link = lead["website"] if is_directory_url(lead.get("website", "")) else ""
            status_col = "No website"
        elif lead.get("antiquated"):
            dir_link = lead["website"]
            status_col = f"Antiquated – {lead['antiquated_reason']}"
        else:
            continue

        if phone and phone in seen_hv_phones:
            continue
        seen_hv_phones.add(phone)
        hv_rows.append({
            "Name": lead["name"],
            "Phone": phone,
            "Directory Link": dir_link,
            "Website Status": status_col,
        })

    # Pass B: directory-specific Google search for profiles with no own domain
    print(f"[Pass A] {len(hv_rows)} leads from main pipeline")
    print("[Pass B] Scanning directories for additional no-website leads...")
    for query in DIRECTORY_SEARCH_QUERIES:
        print(f"  {query}")
        try:
            profile_links = search_google(query)
            added = 0
            for p in profile_links:
                prof = scrape_directory_profile(p["profile_url"])
                if not prof["name"]:
                    continue
                if prof["external_website"]:
                    continue  # Has own domain — not a no-website lead
                phone_norm, _ = normalize_phone(prof["phone"])
                key = phone_norm or prof["profile_url"]
                if key in seen_hv_phones:
                    continue
                seen_hv_phones.add(key)
                hv_rows.append({
                    "Name": prof["name"],
                    "Phone": phone_norm or prof["phone"],
                    "Directory Link": prof["profile_url"],
                    "Website Status": "No website",
                })
                added += 1
            print(f"    -> {len(profile_links)} profiles found, {added} new no-website leads")
            time.sleep(1)
        except Exception as e:
            print(f"    -> ERROR: {e}")

    if hv_rows:
        df_hv = pd.DataFrame(hv_rows, columns=["Name", "Phone", "Directory Link", "Website Status"])
        df_hv.to_csv("output/high_value_build_leads.csv", index=False, encoding="utf-8-sig")
        no_web = (df_hv["Website Status"] == "No website").sum()
        antiquated_count = df_hv["Website Status"].str.startswith("Antiquated").sum()
        print(f"\nTotal high-value build leads: {len(df_hv)}")
        print(f"  No website:  {no_web}")
        print(f"  Antiquated:  {antiquated_count}")
        print(f"  -> output/high_value_build_leads.csv")
    else:
        print("No high-value build leads found.")

    # --- STEP 7: Summary ---
    has_email = df["email"].astype(str).apply(lambda x: x.strip() not in ("", "nan")).sum()
    wa_possible = df["whatsapp_possible"].sum()
    cta_issues = df[df["cta_issue_type"] != "none"]
    avg_risk_ready = ready["conversion_risk_score"].mean() if len(ready) else 0

    print("SUMMARY")
    print("=" * 60)
    print(f"Total in master_all_leads:  {len(df)}")
    print()
    print("By lead_state:")
    print(f"  ready:         {len(ready)}")
    print(f"  needs_verify:  {len(needs_verify)}")
    print(f"  unqualified:   {len(unqualified)}")
    print()
    print(f"Deduped by website: ~{website_deduped}")
    print(f"Deduped by phone:   {phone_deduped}")
    print()
    print(f"Leads with email:             {has_email}")
    print(f"Leads with whatsapp_possible: {int(wa_possible)}")
    print()
    print(f"Leads with CTA issues:        {len(cta_issues)} ({len(cta_issues)}/{len(df)})")
    print()
    print("CTA issue breakdown:")
    for issue, count in df["cta_issue_type"].value_counts().items():
        print(f"  {issue}: {count}")
    print()
    print(f"Avg conversion_risk_score (master_ready): {avg_risk_ready:.1f}")
    print()
    print("Files written:")
    print(f"  output/master_all_leads.csv       ({len(df)} rows)")
    print(f"  output/master_ready.csv           ({len(ready)} rows)")
    if len(needs_verify):
        print(f"  output/master_needs_verify.csv    ({len(needs_verify)} rows)")
    print(f"  output/master_unqualified.csv     ({len(unqualified)} rows)")
    if hv_rows:
        print(f"  output/high_value_build_leads.csv ({len(hv_rows)} rows)")
    print()
    print("Legacy files archived to: output/archive_legacy/")


if __name__ == "__main__":
    main()
