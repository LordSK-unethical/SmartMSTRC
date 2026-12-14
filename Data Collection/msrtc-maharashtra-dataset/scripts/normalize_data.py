import csv
import glob
import hashlib
import json
import os
import re
from collections import Counter, defaultdict

BASE = "/run/media/lordsk/DriveX/Smart MSRTC/Data Collection/msrtc-maharashtra-dataset"
SEED_DIR = "/run/media/lordsk/DriveX/Smart MSRTC/Data Collection/msrtc-route-data-repair/json"
RAW_OFF = f"{BASE}/raw/official_msrtc"
RAW_SUP = f"{BASE}/raw/supplementary"
JSON_DIR = f"{BASE}/json"
CSV_DIR = f"{BASE}/csv"
GEO_RAW = f"{BASE}/raw/geographic"
os.makedirs(JSON_DIR, exist_ok=True)
os.makedirs(CSV_DIR, exist_ok=True)
os.makedirs(GEO_RAW, exist_ok=True)

# 36 official Maharashtra districts with historical names, division, and region
MH_DISTRICTS = [
    ("Ahilyanagar", ["Ahmednagar", "Ahilya Nagar", "A.Nagar"], "Ahilyanagar", "Nashik"),
    ("Akola", [], "Akola", "Amravati"),
    ("Amravati", [], "Amravati", "Amravati"),
    ("Beed", ["Bid"], "Beed", "Chhatrapati Sambhajinagar"),
    ("Bhandara", [], "Bhandara", "Nagpur"),
    ("Buldhana", ["Buldana"], "Buldhana", "Amravati"),
    ("Chandrapur", [], "Chandrapur", "Nagpur"),
    ("Chhatrapati Sambhajinagar", ["Aurangabad", "Chatrapati Sambhajinagar", "Chh. Sambhajinagar", "Chatrapati Sambhaji Nagar"], "Chhatrapati Sambhajinagar", "Chhatrapati Sambhajinagar"),
    ("Dharashiv", ["Osmanabad"], "Dharashiv", "Chhatrapati Sambhajinagar"),
    ("Dhule", [], "Dhule", "Nashik"),
    ("Gadchiroli", [], "Gadchiroli", "Nagpur"),
    ("Gondia", ["Gondiya"], "Bhandara (covers Gondia)", "Nagpur"),
    ("Hingoli", [], "Parbhani / Nanded (covers Hingoli)", "Chhatrapati Sambhajinagar"),
    ("Jalgaon", [], "Jalgaon", "Nashik"),
    ("Jalna", [], "Jalna", "Chhatrapati Sambhajinagar"),
    ("Kolhapur", [], "Kolhapur", "Pune"),
    ("Latur", [], "Latur", "Chhatrapati Sambhajinagar"),
    ("Mumbai City", ["Mumbai"], "Mumbai", "Mumbai"),
    ("Mumbai Suburban", ["Mumbai"], "Mumbai", "Mumbai"),
    ("Nagpur", [], "Nagpur", "Nagpur"),
    ("Nanded", [], "Nanded", "Chhatrapati Sambhajinagar"),
    ("Nandurbar", [], "Dhule (covers Nandurbar)", "Nashik"),
    ("Nashik", ["Nasik"], "Nashik", "Nashik"),
    ("Palghar", [], "Palghar", "Mumbai"),
    ("Parbhani", [], "Parbhani", "Chhatrapati Sambhajinagar"),
    ("Pune", [], "Pune", "Pune"),
    ("Raigad", ["Raigarh"], "Raigad", "Mumbai"),
    ("Ratnagiri", [], "Ratnagiri", "Mumbai"),
    ("Sangli", [], "Sangli", "Pune"),
    ("Satara", [], "Satara", "Pune"),
    ("Sindhudurg", [], "Sindhudurg", "Mumbai"),
    ("Solapur", [], "Solapur", "Pune"),
    ("Thane", [], "Thane", "Mumbai"),
    ("Wardha", [], "Wardha", "Nagpur"),
    ("Washim", [], "Akola (covers Washim)", "Amravati"),
    ("Yavatmal", [], "Yavatmal", "Amravati"),
]

MUMBAI_CITY_KEYWORDS = {
    "MUMBAI CENTRAL", "DADAR", "PAREL", "SION", "WADALA", "BYCULLA", "CSMT", "MUMBAI",
    "LOWER PAREL", "MATUNGA", "PRABHADEVI", "WORLI", "COLABA", "FORT", "MAHIM", "KING CIRCLE",
    "SEWRI", "COTTON GREEN", "MAZGAON", "TARDEO", "GRANT ROAD", "CHARNI ROAD", "MARINE LINES",
    "CHURCHGATE", "ELPHINSTONE", "SHIVAJI PARK", "LALBAUG", "CHINCHPOKLI", "CURREY ROAD",
    "REAY ROAD", "SANDHURST ROAD", "DOCKYARD", "MASJID", "SANT MADKEBUWA", "BMCT"
}

MUMBAI_SUBURBAN_KEYWORDS = {
    "KURLA", "BORIVALI", "ANDHERI", "BANDRA", "CHEMBUR", "MAITRI PARK", "GHATKOPAR",
    "VIKHROLI", "MULUND", "DAHISAR", "KANDIVALI", "MALAD", "GOREGAON", "JOGESHWARI",
    "SANTACRUZ", "VILE PARLE", "KHAR", "BHANDUP", "KANJURMARG", "NAHUR", "POWAI",
    "MANKHURD", "GOVANDI", "TROMBAY", "DEONAR", "ANUSHAKTI", "VERSOVA", "SAKI NAKA",
    "MAROL", "CHANDIVALI", "SEEPZ", "AAREY", "BKC", "VIDYAVIHAR", "TILAK NAGAR", "CHUNABHATTI"
}

PALGHAR_TALUKAS = {"PALGHAR", "VASAI", "VIRAR", "NALASOPARA", "DAHANU", "BOISAR", "JAWHAR", "WADA", "VIKRAMGAD", "MOKHADA", "TALASARI", "ARNALLA"}

NON_MH_STATE_MAP = {
    "GOA": ("Goa", None),
    "KAR": ("Karnataka", None),
    "UTTARA KANNADA": ("Karnataka", "Uttara Kannada"),
    "GUJ": ("Gujarat", None),
    "MP": ("Madhya Pradesh", None),
    "BURHANPUR": ("Madhya Pradesh", "Burhanpur"),
    "BETUL": ("Madhya Pradesh", "Betul"),
    "KHANDWA": ("Madhya Pradesh", "Khandwa"),
    "CHATTISGARH": ("Chhattisgarh", None),
    "TELANGANA": ("Telangana", None),
    "ADILABAD": ("Telangana", "Adilabad"),
    "SIDDHIPETH": ("Telangana", "Siddipet"),
    "KARIMNAGAR": ("Telangana", "Karimnagar"),
    "KUMURAM BHIM ASIFABAD": ("Telangana", "Kumuram Bheem Asifabad"),
    "PEDDAPALLI": ("Telangana", "Peddapalli"),
}

DIV_MR_TO_DIST = {
    "मुंबई": "Mumbai City",
    "पालघर": "Palghar",
    "रायगड": "Raigad",
    "रत्नागिरी": "Ratnagiri",
    "सिंधुदूर्ग": "Sindhudurg",
    "सिंधुदुर्ग": "Sindhudurg",
    "ठाणे": "Thane",
    "पुणे": "Pune",
    "कोल्हापूर": "Kolhapur",
    "सोलापूर": "Solapur",
    "सातारा": "Satara",
    "सांगली": "Sangli",
    "अहमदनगर": "Ahilyanagar",
    "अहिल्यानगर": "Ahilyanagar",
    "धुळे": "Dhule",
    "जळगाव": "Jalgaon",
    "नाशिक": "Nashik",
    "छत्रपती संभाजी नगर": "Chhatrapati Sambhajinagar",
    "छत्रपती संभाजीनगर": "Chhatrapati Sambhajinagar",
    "नांदेड": "Nanded",
    "बीड": "Beed",
    "परभणी": "Parbhani",
    "धाराशिव": "Dharashiv",
    "जालना": "Jalna",
    "लातुर": "Latur",
    "लातूर": "Latur",
    "अमरावती": "Amravati",
    "यवतमाळ": "Yavatmal",
    "अकोला": "Akola",
    "बुलढाणा": "Buldhana",
    "नागपूर": "Nagpur",
    "वर्धा": "Wardha",
    "चंद्रपुर": "Chandrapur",
    "चंद्रपूर": "Chandrapur",
    "भंडारा": "Bhandara",
    "गडचिरोली": "Gadchiroli",
}

def slugify(text):
    s = re.sub(r"[^A-Za-z0-9]+", "_", str(text).upper()).strip("_")
    return s[:40] if s else "UNK"

def short_hash(text):
    return hashlib.md5(text.encode("utf-8")).hexdigest()[:6].upper()

def clean_service_no(sno):
    sno = re.sub(r"\$\(function\(\)\{.*?\}\);", "", sno or "", flags=re.S)
    return re.sub(r"\s+", " ", sno).strip()

def normalize_district_and_state(raw_dist, stop_name="", taluka=""):
    rd = (raw_dist or "").strip().upper()
    sn = (stop_name or "").strip().upper()
    tl = (taluka or "").strip().upper()

    if rd in NON_MH_STATE_MAP:
        st, dname = NON_MH_STATE_MAP[rd]
        return dname or rd.title(), st

    # Palghar talukas mislabeled as THANE in legacy portal data
    if rd == "THANE" and (tl in PALGHAR_TALUKAS or any(k in sn for k in ("DAHANU", "BOISAR", "PALGHAR", "VASAI", "VIRAR", "JAWHAR", "WADA", "TALASARI"))):
        return "Palghar", "Maharashtra"

    if rd in ("MUMBAI", "MUMBAI CITY", "MUMBAI SUBURBAN"):
        if any(k in sn for k in MUMBAI_SUBURBAN_KEYWORDS):
            return "Mumbai Suburban", "Maharashtra"
        return "Mumbai City", "Maharashtra"

    alias_map = {
        "AHMEDNAGAR": "Ahilyanagar",
        "AHILYA NAGAR": "Ahilyanagar",
        "CHATRAPATI SAMBHAJINAGAR": "Chhatrapati Sambhajinagar",
        "CHHATRAPATI SAMBHAJINAGAR": "Chhatrapati Sambhajinagar",
        "AURANGABAD": "Chhatrapati Sambhajinagar",
        "OSMANABAD": "Dharashiv",
        "DHARASHIV": "Dharashiv",
        "BID": "Beed",
        "BEED": "Beed",
        "BULDANA": "Buldhana",
        "BULDHANA": "Buldhana",
        "GONDIYA": "Gondia",
        "GONDIA": "Gondia",
        "NASIK": "Nashik",
        "NASHIK": "Nashik",
    }
    if rd in alias_map:
        return alias_map[rd], "Maharashtra"

    for dname, _, _, _ in MH_DISTRICTS:
        if rd == dname.upper():
            return dname, "Maharashtra"

    return (raw_dist.title() if raw_dist else None), "Maharashtra"

def parse_portal_label(lbl):
    parts = lbl.split("-")
    if len(parts) >= 4:
        left = parts[0].strip()
        tokens = left.split()
        stop_code = tokens[-1].strip() if tokens else ""
        name_mr = " ".join(tokens[:-1]).strip()
        name_en = "-".join(parts[1:-2]).strip()
        taluka = parts[-2].strip()
        raw_dist = parts[-1].strip()
        return name_mr, stop_code, name_en, taluka, raw_dist
    return "", "", lbl.strip(), "", ""

def build_sources():
    sources = [
        {
            "source_id": "SRC_SEED_REPAIRED",
            "source_name": "Repaired Pune MSRTC Seed Dataset",
            "source_type": "seed_dataset",
            "organization": "Internal Project Seed (verified from MSRTC & OSM)",
            "source_url": "file:///msrtc-route-data-repair/",
            "document_title": "MSRTC Pune District Route Dataset — Repaired Copy",
            "publication_date": "2026-12-02",
            "access_date": "2026-12-02",
            "page_number": None,
            "relevant_section": "stops.json, routes.json, route_stops.json, services.json",
            "license_or_usage_notes": "Preserved unchanged as seed baseline",
            "reliability_level": "tier_1_official",
            "access_status": "accessible_parsed",
            "notes": "51 stops, 3 routes, 7 route_stops, 4 date-specific services preserved.",
        },
        {
            "source_id": "SRC_MSRTC_BUS_STANDS_DEPOTS",
            "source_name": "MSRTC Official Bus Stands & Depots Directory",
            "source_type": "official_msrtc",
            "organization": "Maharashtra State Road Transport Corporation (MSRTC)",
            "source_url": "https://msrtc.maharashtra.gov.in/GeneralPages/Bus-Stands-Depots.aspx",
            "document_title": "Bus Stands and Depots Contact Lists (30 Divisions)",
            "publication_date": None,
            "access_date": "2026-12-02",
            "page_number": None,
            "relevant_section": "Division tables id1..id31",
            "license_or_usage_notes": "Public official government portal",
            "reliability_level": "tier_1_official",
            "access_status": "accessible_parsed",
            "notes": "696 rows extracted across 30 divisions (English & Marathi); Gadchiroli absent from dropdown.",
        },
        {
            "source_id": "SRC_MSRTC_DEPO_MANAGERS",
            "source_name": "MSRTC Official Depot Managers Directory (31 Divisions)",
            "source_type": "official_msrtc",
            "organization": "Maharashtra State Road Transport Corporation (MSRTC)",
            "source_url": "https://msrtc.maharashtra.gov.in/GeneralPages/Bus_Stands_Depo.aspx",
            "document_title": "आगार व्यवस्थापक पदावर कार्यरत असलेल्या अधिकाऱ्यांची माहिती",
            "publication_date": None,
            "access_date": "2026-12-02",
            "page_number": None,
            "relevant_section": "Complete 31-division depot roster",
            "license_or_usage_notes": "Public official government portal",
            "reliability_level": "tier_1_official",
            "access_status": "accessible_parsed",
            "notes": "249 official depot rows across all 31 MSRTC divisions including Gadchiroli.",
        },
        {
            "source_id": "SRC_MSRTC_SHIVSHAHI",
            "source_name": "MSRTC Official Air-Conditioned Shivshahi Bus Services",
            "source_type": "official_msrtc",
            "organization": "Maharashtra State Road Transport Corporation (MSRTC)",
            "source_url": "https://msrtc.maharashtra.gov.in/GeneralPages/AirConditioned_Shivshahi_BusServices.aspx",
            "document_title": "Shivshahi Bus Services Route & Daily Trip List",
            "publication_date": None,
            "access_date": "2026-12-02",
            "page_number": None,
            "relevant_section": "28 divisions route tables",
            "license_or_usage_notes": "Public official government portal",
            "reliability_level": "tier_1_official",
            "access_status": "accessible_parsed",
            "notes": "311 official Shivshahi route records with Marathi route names, via stops, and daily trip counts.",
        },
        {
            "source_id": "SRC_MSRTC_SHIVNERI",
            "source_name": "MSRTC Official Air-Conditioned Shivneri / E-Shivneri Bus Services",
            "source_type": "official_msrtc",
            "organization": "Maharashtra State Road Transport Corporation (MSRTC)",
            "source_url": "https://msrtc.maharashtra.gov.in/GeneralPages/AirConditioned_Shivneri_BusServices.aspx",
            "document_title": "Shivneri / E-Shivneri / Jan-Shivneri Route & Daily Trip List",
            "publication_date": None,
            "access_date": "2026-12-02",
            "page_number": None,
            "relevant_section": "Route table",
            "license_or_usage_notes": "Public official government portal",
            "reliability_level": "tier_1_official",
            "access_status": "accessible_parsed",
            "notes": "16 official Shivneri/E-Shivneri route records with daily trip counts.",
        },
        {
            "source_id": "SRC_MSRTC_TIMETABLE_INDEX",
            "source_name": "MSRTC Division Timetable PDF Index",
            "source_type": "official_msrtc",
            "organization": "Maharashtra State Road Transport Corporation (MSRTC)",
            "source_url": "https://msrtc.maharashtra.gov.in/GeneralPages/BusTimeTable_TermsandCondition.aspx",
            "document_title": "MSRTC Division-wise Timetable PDF Links (31 Divisions)",
            "publication_date": None,
            "access_date": "2026-12-02",
            "page_number": None,
            "relevant_section": "31 PDF links across 6 MSRTC regions",
            "license_or_usage_notes": "Public official government portal",
            "reliability_level": "tier_1_official",
            "access_status": "accessible_parsed",
            "notes": "Index parsed; 31 PDF URLs verified HTTP 200.",
        },
        {
            "source_id": "SRC_MSRTC_TIMETABLE_SEARCH",
            "source_name": "MSRTC Online Bus Timetable Search Form",
            "source_type": "official_msrtc",
            "organization": "Maharashtra State Road Transport Corporation (MSRTC)",
            "source_url": "https://msrtc.maharashtra.gov.in/GeneralPages/BusTimetable_SearchResult.aspx",
            "document_title": "Bus Timetable Search",
            "publication_date": None,
            "access_date": "2026-12-02",
            "page_number": None,
            "relevant_section": "rgBusTimeTable search grid",
            "license_or_usage_notes": "Public official government portal",
            "reliability_level": "tier_1_official",
            "access_status": "accessible_empty_query",
            "notes": "Page accessible (HTTP 200) but POST queries returned 'No records' for tested O-D pairs.",
        },
        {
            "source_id": "SRC_NPUBLIC_AUTOCOMPLETE",
            "source_name": "MSRTC Public Reservation Portal — Stop Autocomplete & Popular Routes",
            "source_type": "official_portal",
            "organization": "Maharashtra State Road Transport Corporation (MSRTC)",
            "source_url": "https://npublic.msrtcors.com/reservation-home?faces-redirect=true&deviceType=browser",
            "document_title": "MSRTC Online Reservation System Stop Registry",
            "publication_date": "2026-12-02",
            "access_date": "2026-12-02",
            "page_number": None,
            "relevant_section": "PrimeFaces AutoComplete search:fromStopPojo & Popular Routes",
            "license_or_usage_notes": "Public official reservation portal",
            "reliability_level": "tier_1_official",
            "access_status": "accessible_parsed",
            "notes": "5,888 unique official stop records with portal_stop_id, stop code, Marathi/English names, taluka, and district.",
        },
        {
            "source_id": "SRC_NPUBLIC_RESERVATION",
            "source_name": "MSRTC Public Reservation Portal — Service Search & Fares",
            "source_type": "official_portal",
            "organization": "Maharashtra State Road Transport Corporation (MSRTC)",
            "source_url": "https://npublic.msrtcors.com/view/secure/reservation.xhtml",
            "document_title": "MSRTC Available Bus Services Search Results (Travel Date 2026-12-03)",
            "publication_date": "2026-12-02",
            "access_date": "2026-12-02",
            "page_number": None,
            "relevant_section": "datatable-avl-bus-services",
            "license_or_usage_notes": "Public official reservation portal",
            "reliability_level": "tier_1_official",
            "access_status": "accessible_parsed",
            "notes": "380 O-D searches executed for travel date 2026-12-03; date-specific observed services and adult fares.",
        },
        {
            "source_id": "SRC_NPUBLIC_ROUTE_DETAIL",
            "source_name": "MSRTC Public Reservation Portal — Route Details Stop Sequences",
            "source_type": "official_portal",
            "organization": "Maharashtra State Road Transport Corporation (MSRTC)",
            "source_url": "https://npublic.msrtcors.com/view/secure/reservation.xhtml#routeDetail",
            "document_title": "Route Details Dialog (radioDT)",
            "publication_date": "2026-12-02",
            "access_date": "2026-12-02",
            "page_number": None,
            "relevant_section": "radioDT_data ordered stop table",
            "license_or_usage_notes": "Public official reservation portal",
            "reliability_level": "tier_1_official",
            "access_status": "accessible_parsed",
            "notes": "Complete ordered stop sequences, stop codes, stage numbers, distances (km), durations, halt times, arrival/departure offsets.",
        },
        {
            "source_id": "SRC_OSM_OVERPASS_SEED",
            "source_name": "OpenStreetMap Overpass Bus Station Extract (Seed Audit)",
            "source_type": "geographic_osm",
            "organization": "OpenStreetMap Contributors",
            "source_url": "https://overpass-api.de/api/interpreter",
            "document_title": "Pune District amenity=bus_station extract",
            "publication_date": "2026-12-02",
            "access_date": "2026-12-02",
            "page_number": None,
            "relevant_section": "Verified seed OSM nodes/ways",
            "license_or_usage_notes": "ODbL 1.0",
            "reliability_level": "tier_3_geographic",
            "access_status": "accessible_parsed",
            "notes": "Live Overpass API returned HTTP 502 during statewide run; seed OSM matches preserved.",
        },
        {
            "source_id": "SRC_PHOTON_OSM",
            "source_name": "Photon OpenStreetMap Geocoder",
            "source_type": "geographic_osm",
            "organization": "Komoot / OpenStreetMap Contributors",
            "source_url": "https://photon.komoot.io/api/",
            "document_title": "OSM-derived geocoding API",
            "publication_date": "2026-12-02",
            "access_date": "2026-12-02",
            "page_number": None,
            "relevant_section": "amenity=bus_station, highway=bus_stop, place centroids",
            "license_or_usage_notes": "ODbL 1.0 / OpenStreetMap",
            "reliability_level": "tier_3_geographic",
            "access_status": "accessible_parsed",
            "notes": "Used with strict name/state/district validation; bus station matches distinguished from settlement centroids.",
        },
        {
            "source_id": "SRC_OSRM_PUBLIC",
            "source_name": "OSRM Public Driving Router (Derived Road Geometry)",
            "source_type": "derived_routing",
            "organization": "Project OSRM / OpenStreetMap",
            "source_url": "https://router.project-osrm.org/route/v1/driving/",
            "document_title": "Derived road-network geometry between verified stop coordinates",
            "publication_date": "2026-12-02",
            "access_date": "2026-12-02",
            "page_number": None,
            "relevant_section": "LineString GeoJSON geometry",
            "license_or_usage_notes": "Derived road estimate, NOT an official MSRTC GPS trace",
            "reliability_level": "derived",
            "access_status": "accessible_parsed",
            "notes": "Generated strictly from verified ordered stop coordinates with >=2 geolocated stops.",
        },
        {
            "source_id": "SRC_SHIVRAJSINH",
            "source_name": "msrtc.shivrajsinh.in Supplementary Route Directory",
            "source_type": "third_party",
            "organization": "msrtc.shivrajsinh.in",
            "source_url": "https://msrtc.shivrajsinh.in/routes",
            "document_title": "MSRTC Bus Routes Index",
            "publication_date": None,
            "access_date": "2026-12-02",
            "page_number": None,
            "relevant_section": "136 listed route links",
            "license_or_usage_notes": "Third-party source; never treated as official MSRTC data",
            "reliability_level": "tier_4_supplementary",
            "access_status": "accessible_parsed",
            "notes": "Used only to catalog unverified third-party candidate routes not present in official searches.",
        },
    ]

    pdf_meta_path = f"{RAW_OFF}/division_timetable_pdfs_metadata.json"
    if os.path.exists(pdf_meta_path):
        pdf_meta = json.load(open(pdf_meta_path, encoding="utf-8"))
        for idx, pm in enumerate(pdf_meta, 1):
            fname = pm["url"].split("/")[-1]
            sources.append({
                "source_id": f"SRC_MSRTC_PDF_{idx:02d}",
                "source_name": f"MSRTC Official Division Timetable PDF — {fname.replace('.pdf','')}",
                "source_type": "official_timetable_pdf",
                "organization": "Maharashtra State Road Transport Corporation (MSRTC)",
                "source_url": pm["url"],
                "document_title": fname,
                "publication_date": None,
                "access_date": "2026-12-02",
                "page_number": None,
                "relevant_section": "Division bus station timetable (image-scanned PDF)",
                "license_or_usage_notes": "Public official government publication",
                "reliability_level": "tier_1_official",
                "access_status": "accessible_metadata_only_image_scan",
                "notes": f"HTTP {pm.get('status')}, size={pm.get('content_length')} bytes. Sampled PDFs (Pune, Nagpur, Chh. Sambhajinagar, Amravati, Nashik) yielded 0 text chars via pdftotext (image scan requiring OCR).",
            })
    return sources

def write_csv(path, rows, fieldnames):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for r in rows:
            out = {}
            for k in fieldnames:
                v = r.get(k)
                if isinstance(v, (list, dict)):
                    out[k] = json.dumps(v, ensure_ascii=False)
                else:
                    out[k] = v
            w.writerow(out)

def main():
    change_log_entries = []
    sources = build_sources()

    # 1. Load Seed Stops, Routes, Route_Stops, Services
    seed_stops = json.load(open(f"{SEED_DIR}/stops.json", encoding="utf-8"))
    seed_routes = json.load(open(f"{SEED_DIR}/routes.json", encoding="utf-8"))
    seed_rs = json.load(open(f"{SEED_DIR}/route_stops.json", encoding="utf-8"))
    seed_svcs = json.load(open(f"{SEED_DIR}/services.json", encoding="utf-8"))

    # Preserve existing geo cache if present
    geo_cache_path = f"{GEO_RAW}/geocoded_cache.json"
    geo_cache = json.load(open(geo_cache_path, encoding="utf-8")) if os.path.exists(geo_cache_path) else {}

    stops_by_id = {}
    portal_id_to_stop_id = {}
    code_to_stop_ids = defaultdict(list)
    en_dist_to_stop_id = {}
    en_to_stop_ids = defaultdict(list)

    # Ingest seed stops first (preserving exact IDs)
    for st in seed_stops:
        sid = st["stop_id"]
        is_dep = (st.get("stop_type") == "depot")
        raw_d = st.get("district")
        norm_d, state = normalize_district_and_state(raw_d, st.get("stop_name", ""), st.get("city_or_village", ""))
        rec = {
            "stop_id": sid,
            "official_name": st["stop_name"],
            "name_en": st["stop_name"],
            "name_mr": next((a for a in st.get("alternative_names", []) if any('\u0900' <= c <= '\u097f' for c in a)), None),
            "stop_code": None,
            "aliases": list(st.get("alternative_names") or []),
            "merged_from": list(st.get("merged_from") or []),
            "stop_type": st.get("stop_type", "unknown"),
            "district": norm_d,
            "raw_district_name": raw_d,
            "taluka": st.get("city_or_village"),
            "city_or_town": st.get("city_or_village"),
            "state": state,
            "latitude": st.get("latitude"),
            "longitude": st.get("longitude"),
            "coordinate_source": "SRC_OSM_OVERPASS_SEED" if st.get("latitude") is not None else None,
            "coordinate_accuracy": st.get("coordinate_accuracy"),
            "coordinate_verification_status": st.get("coordinate_verification_status") or "no_sourced_coordinate",
            "osm_id": st.get("osm_ref"),
            "address": None,
            "phone": st.get("phone"),
            "std_code": st.get("std_code"),
            "portal_stop_id": st.get("portal_stop_id"),
            "portal_label": st.get("portal_label"),
            "source_ids": ["SRC_SEED_REPAIRED"],
            "verification_status": "official_verified" if "official" in (st.get("verification_status") or "") else "unverified",
            "is_passenger_stop": not is_dep,
            "is_depot": is_dep,
            "is_seed_record": True,
            "manual_review": bool(st.get("manual_review", False)),
            "notes": st.get("notes"),
        }
        if rec["portal_label"]:
            mr, cd, en, tal, rdist = parse_portal_label(rec["portal_label"])
            if mr and not rec["name_mr"]:
                rec["name_mr"] = mr
            if cd:
                rec["stop_code"] = cd
                code_to_stop_ids[cd.upper()].append(sid)
            if en:
                en_dist_to_stop_id[(en.upper(), (norm_d or "").upper())] = sid
                en_to_stop_ids[en.upper()].append(sid)
        if rec["portal_stop_id"]:
            portal_id_to_stop_id[str(rec["portal_stop_id"])] = sid
        en_dist_to_stop_id[(rec["name_en"].upper(), (norm_d or "").upper())] = sid
        en_to_stop_ids[rec["name_en"].upper()].append(sid)
        stops_by_id[sid] = rec

    # 2. Ingest all 5,888 npublic portal autocomplete stops
    ac_stops = json.load(open(f"{RAW_OFF}/npublic_autocomplete_stops.json", encoding="utf-8"))["stops"]
    for pst in ac_stops:
        pid = str(pst["portal_stop_id"])
        lbl = pst["portal_label"]
        mr, cd, en, tal, rdist = parse_portal_label(lbl)
        norm_d, state = normalize_district_and_state(rdist, en, tal)

        if pid in portal_id_to_stop_id:
            sid = portal_id_to_stop_id[pid]
            rec = stops_by_id[sid]
            if "SRC_NPUBLIC_AUTOCOMPLETE" not in rec["source_ids"]:
                rec["source_ids"].append("SRC_NPUBLIC_AUTOCOMPLETE")
            if mr and mr not in rec["aliases"]:
                rec["aliases"].append(mr)
            if not rec["name_mr"] and mr:
                rec["name_mr"] = mr
            if not rec["stop_code"] and cd:
                rec["stop_code"] = cd
            continue

        # Check if an existing seed stop without portal_stop_id matches same (name_en, district)
        matched_seed_sid = None
        for cand_sid in en_to_stop_ids.get(en.upper(), []):
            if cand_sid in stops_by_id and stops_by_id[cand_sid]["is_seed_record"] and not stops_by_id[cand_sid]["portal_stop_id"]:
                if (stops_by_id[cand_sid]["district"] or "").upper() == (norm_d or "").upper():
                    matched_seed_sid = cand_sid
                    break

        if matched_seed_sid:
            sid = matched_seed_sid
            rec = stops_by_id[sid]
            rec["portal_stop_id"] = pid
            rec["portal_label"] = lbl
            if cd:
                rec["stop_code"] = cd
                code_to_stop_ids[cd.upper()].append(sid)
            if mr:
                rec["name_mr"] = rec["name_mr"] or mr
                if mr not in rec["aliases"]:
                    rec["aliases"].append(mr)
            if "SRC_NPUBLIC_AUTOCOMPLETE" not in rec["source_ids"]:
                rec["source_ids"].append("SRC_NPUBLIC_AUTOCOMPLETE")
            portal_id_to_stop_id[pid] = sid
            change_log_entries.append(f"Enriched seed stop `{sid}` with official portal_stop_id `{pid}` (`{lbl}`)")
            continue

        sid = f"STOP_NP_{pid}_{slugify(en)[:22]}"
        if sid in stops_by_id:
            sid = f"STOP_NP_{pid}_{short_hash(lbl)}"
        stype = "bus_station" if any(k in en.upper() for k in ("CBS", "BUS STAND", "CENTRAL", "SWARGATE", "RLY. STN", "AGAR")) else "bus_stand"
        # Heuristic: small village / fata stops -> boarding_stop
        if any(k in en.upper() for k in ("FATA", "PHATA", "CHOWK", "GATE", "CROSS", "X RD", "BYPASS", "CORNER", "COLONY", "NGR", "NAGAR", "STOP", "NAKA", "BRIDGE", "POOL", "MANDIR", "SCHOOL", "COLLEGE", "HOSPITAL", "FACTORY", "MIDC")):
            if "NAGAR" not in en.upper() or "FATA" in en.upper() or "CHOWK" in en.upper():
                stype = "boarding_stop"
        rec = {
            "stop_id": sid,
            "official_name": en or lbl,
            "name_en": en or lbl,
            "name_mr": mr or None,
            "stop_code": cd or None,
            "aliases": [x for x in [mr, cd, lbl] if x],
            "merged_from": [],
            "stop_type": stype,
            "district": norm_d,
            "raw_district_name": rdist or None,
            "taluka": tal.title() if tal else None,
            "city_or_town": tal.title() if tal else None,
            "state": state,
            "latitude": None,
            "longitude": None,
            "coordinate_source": None,
            "coordinate_accuracy": None,
            "coordinate_verification_status": "no_sourced_coordinate",
            "osm_id": None,
            "address": None,
            "phone": None,
            "std_code": None,
            "portal_stop_id": pid,
            "portal_label": lbl,
            "source_ids": ["SRC_NPUBLIC_AUTOCOMPLETE"],
            "verification_status": "official_verified",
            "is_passenger_stop": True,
            "is_depot": False,
            "is_seed_record": False,
            "manual_review": False,
            "notes": None,
        }
        stops_by_id[sid] = rec
        portal_id_to_stop_id[pid] = sid
        if cd:
            code_to_stop_ids[cd.upper()].append(sid)
        if en:
            en_dist_to_stop_id.setdefault((en.upper(), (norm_d or "").upper()), sid)
            en_to_stop_ids[en.upper()].append(sid)

    # 3. Ingest Bus-Stands-Depots & Bus_Stands_Depo (Depots + Bus Stations)
    bsd_rows = json.load(open(f"{RAW_OFF}/parsed_bus_stands_depots.json", encoding="utf-8"))
    dep_mgr_rows = json.load(open(f"{RAW_OFF}/parsed_depot_managers.json", encoding="utf-8"))

    depots_by_key = {}
    # Seed depots first
    for st in stops_by_id.values():
        if st["is_depot"]:
            norm_nm = re.sub(r"\s*(depot|agar|आगार)\s*", "", st["name_en"], flags=re.I).strip().upper()
            dkey = ((st["district"] or "").upper(), norm_nm)
            dep_id = f"DEPOT_{slugify(st['district'] or 'MH')}_{slugify(norm_nm)}"
            depots_by_key[dkey] = {
                "depot_id": dep_id,
                "depot_name_en": st["name_en"],
                "depot_name_mr": st["name_mr"],
                "division": st["district"],
                "district": st["district"],
                "state": st["state"],
                "std_code": st["std_code"],
                "phone": st["phone"],
                "mobile": None,
                "latitude": st["latitude"],
                "longitude": st["longitude"],
                "coordinate_source": st["coordinate_source"],
                "coordinate_accuracy": st["coordinate_accuracy"],
                "osm_id": st["osm_id"],
                "linked_stop_id": st["stop_id"],
                "historical_stop_ids": [st["stop_id"]],
                "source_ids": ["SRC_SEED_REPAIRED"],
                "verification_status": st["verification_status"],
                "manual_review": st["manual_review"],
                "notes": st["notes"],
            }

    # Add depots & bus stations from Bus-Stands-Depots.aspx
    SHARED_DIV_DEPOT_DISTRICT = {
        "गोंदिया": "Gondia", "GONDIA": "Gondia",
        "तिरोडा": "Gondia", "TIRODA": "Gondia",
        "हिंगोली": "Hingoli", "HINGOLI": "Hingoli",
        "कळमनुरी": "Hingoli", "KALAMNURI": "Hingoli",
        "बसमत": "Hingoli", "BASMAT": "Hingoli",
        "वसमत": "Hingoli",
        "नंदुरबार": "Nandurbar", "NANDURBAR": "Nandurbar",
        "शहादा": "Nandurbar", "SHAHADA": "Nandurbar",
        "नवापूर": "Nandurbar", "NAVAPUR": "Nandurbar",
        "नवापुर": "Nandurbar",
        "अक्कलकुवा": "Nandurbar", "AKKALKUWA": "Nandurbar",
        "वाशिम": "Washim", "WASHIM": "Washim",
        "वाशीम": "Washim",
        "कारंजा": "Washim", "KARANJA": "Washim",
        "मंगरुळपीर": "Washim", "MANGRULPIR": "Washim",
        "मंगळूरपीर": "Washim",
        "रिसोड": "Washim", "RISOD": "Washim",
        "बोरीवली": "Mumbai Suburban", "BORIVALI": "Mumbai Suburban",
        "कुर्ला": "Mumbai Suburban", "KURLA": "Mumbai Suburban",
        "अंधेरी": "Mumbai Suburban", "ANDHERI": "Mumbai Suburban",
    }

    def refine_depot_district(default_dist, dep_name):
        up = (dep_name or "").upper()
        for kw, target_d in SHARED_DIV_DEPOT_DISTRICT.items():
            if kw in dep_name or kw in up:
                return target_d
        return default_dist

    def phone_tail(p):
        digits = re.sub(r"\D", "", p or "")
        return digits[-6:] if len(digits) >= 6 else ""

    for r in bsd_rows:
        div = r["division"]
        dist, state = normalize_district_and_state(div, r["name"], "")
        nm = r["name"]
        if not nm:
            continue
        is_mr = any('\u0900' <= c <= '\u097f' for c in nm)
        if r["kind"] == "depot":
            dist = refine_depot_district(dist, nm)
            clean_nm = re.sub(r"\s*(depot|agar|आगार)\s*", "", nm, flags=re.I).strip()
            dkey = ((dist or "").upper(), clean_nm.upper())
            pt = phone_tail(r.get("phone"))
            matched = depots_by_key.get(dkey)
            if not matched and pt:
                for ev in depots_by_key.values():
                    if ev["division"] == div and phone_tail(ev.get("phone")) == pt:
                        matched = ev
                        break
            if not matched and not is_mr:
                for ek, ev in depots_by_key.items():
                    if ek[0] == (dist or "").upper() and (ek[1] in clean_nm.upper() or clean_nm.upper() in ek[1]):
                        matched = ev
                        break
            if matched:
                if "SRC_MSRTC_BUS_STANDS_DEPOTS" not in matched["source_ids"]:
                    matched["source_ids"].append("SRC_MSRTC_BUS_STANDS_DEPOTS")
                if is_mr and not matched["depot_name_mr"]:
                    matched["depot_name_mr"] = nm
                if not is_mr and matched["depot_name_en"].startswith(f"{div} - "):
                    matched["depot_name_en"] = nm
                if not matched["phone"] and r.get("phone"):
                    matched["phone"] = r["phone"]
                if not matched["std_code"] and r.get("std"):
                    matched["std_code"] = r["std"]
            else:
                dep_id = f"DEPOT_{slugify(div)}_{slugify(clean_nm) if not is_mr else short_hash(div + nm)}"
                while any(v["depot_id"] == dep_id for v in depots_by_key.values()):
                    dep_id = f"{dep_id}_{short_hash(nm)}"
                depots_by_key[dkey] = {
                    "depot_id": dep_id,
                    "depot_name_en": nm if not is_mr else f"{div} - {nm}",
                    "depot_name_mr": nm if is_mr else None,
                    "division": div,
                    "district": dist,
                    "state": state,
                    "std_code": r.get("std") or None,
                    "phone": r.get("phone") or None,
                    "mobile": r.get("mobile") or None,
                    "latitude": None,
                    "longitude": None,
                    "coordinate_source": None,
                    "coordinate_accuracy": None,
                    "osm_id": None,
                    "linked_stop_id": None,
                    "historical_stop_ids": [],
                    "source_ids": ["SRC_MSRTC_BUS_STANDS_DEPOTS"],
                    "verification_status": "official_verified",
                    "manual_review": False,
                    "notes": f"Extracted from MSRTC Bus-Stands-Depots division table ({div}).",
                }
        else:
            # Bus station / Traffic control center -> match or add stop
            clean_nm = nm.strip()
            matched_sid = None
            if not is_mr:
                matched_sid = en_dist_to_stop_id.get((clean_nm.upper(), (dist or "").upper()))
            if matched_sid:
                st = stops_by_id[matched_sid]
                if "SRC_MSRTC_BUS_STANDS_DEPOTS" not in st["source_ids"]:
                    st["source_ids"].append("SRC_MSRTC_BUS_STANDS_DEPOTS")
                if not st["phone"] and r.get("phone"):
                    st["phone"] = r["phone"]
                if not st["std_code"] and r.get("std"):
                    st["std_code"] = r["std"]
            else:
                # Check Marathi alias match
                if is_mr:
                    for st in stops_by_id.values():
                        if st["district"] == dist and st["name_mr"] and st["name_mr"] == clean_nm:
                            matched_sid = st["stop_id"]
                            if "SRC_MSRTC_BUS_STANDS_DEPOTS" not in st["source_ids"]:
                                st["source_ids"].append("SRC_MSRTC_BUS_STANDS_DEPOTS")
                            if not st["phone"] and r.get("phone"):
                                st["phone"] = r["phone"]
                            if not st["std_code"] and r.get("std"):
                                st["std_code"] = r["std"]
                            break
                if not matched_sid:
                    sid = f"STOP_BSD_{slugify(div)}_{slugify(clean_nm) if not is_mr else short_hash(div + clean_nm)}"
                    if sid in stops_by_id:
                        sid = f"{sid}_{short_hash(clean_nm)}"
                    note_txt = f"Official MSRTC bus station / control center from Bus-Stands-Depots ({div})."
                    aliases = [clean_nm]
                    manual_rev = False
                    if clean_nm.lower() == "reduce" and div == "Solapur":
                        note_txt += " Source webpage typo for Madha (माढा, STD 02183); preserved verbatim and flagged."
                        aliases.append("Madha")
                        manual_rev = True
                    stops_by_id[sid] = {
                        "stop_id": sid,
                        "official_name": clean_nm,
                        "name_en": clean_nm if not is_mr else f"{div} ({clean_nm})",
                        "name_mr": clean_nm if is_mr else None,
                        "stop_code": None,
                        "aliases": aliases,
                        "merged_from": [],
                        "stop_type": "bus_station",
                        "district": dist,
                        "raw_district_name": div,
                        "taluka": None,
                        "city_or_town": clean_nm if not is_mr else None,
                        "state": state,
                        "latitude": None,
                        "longitude": None,
                        "coordinate_source": None,
                        "coordinate_accuracy": None,
                        "coordinate_verification_status": "no_sourced_coordinate",
                        "osm_id": None,
                        "address": None,
                        "phone": r.get("phone") or None,
                        "std_code": r.get("std") or None,
                        "portal_stop_id": None,
                        "portal_label": None,
                        "source_ids": ["SRC_MSRTC_BUS_STANDS_DEPOTS"],
                        "verification_status": "official_verified",
                        "is_passenger_stop": True,
                        "is_depot": False,
                        "is_seed_record": False,
                        "manual_review": manual_rev,
                        "notes": note_txt,
                    }

    # Add/enrich depots from Bus_Stands_Depo.aspx (31 divisions incl. Gadchiroli!)
    for dm in dep_mgr_rows:
        div_mr = dm["division_mr"]
        div_en = DIV_MR_TO_DIST.get(div_mr, div_mr)
        dist, state = normalize_district_and_state(div_en, dm["depot_name_mr"], "")
        dep_mr = dm["depot_name_mr"]
        dist = refine_depot_district(dist, dep_mr)
        clean_dep_mr = re.sub(r"\s*(आगार|ब\.?आ\.?|\(वा/व\))\s*", "", dep_mr).strip()
        pt = phone_tail(dm.get("phone"))
        matched = None
        # Match by phone tail in same division OR Marathi name match
        for dk, dv in depots_by_key.items():
            if pt and (dv["division"] == div_en or dv["district"] == dist) and phone_tail(dv.get("phone")) == pt:
                matched = dv
                break
        if not matched:
            for dk, dv in depots_by_key.items():
                if dv["district"] == dist and dv["depot_name_mr"] and (clean_dep_mr in dv["depot_name_mr"] or dv["depot_name_mr"] in clean_dep_mr):
                    matched = dv
                    break
        if matched:
            if "SRC_MSRTC_DEPO_MANAGERS" not in matched["source_ids"]:
                matched["source_ids"].append("SRC_MSRTC_DEPO_MANAGERS")
            if not matched["depot_name_mr"]:
                matched["depot_name_mr"] = dep_mr
            if not matched["mobile"] and dm.get("mobile"):
                matched["mobile"] = dm["mobile"]
            if not matched["phone"] and dm.get("phone"):
                matched["phone"] = dm["phone"]
        else:
            dep_id = f"DEPOT_{slugify(div_en)}_{short_hash(div_mr + dep_mr)}"
            depots_by_key[((dist or "").upper(), dep_mr)] = {
                "depot_id": dep_id,
                "depot_name_en": f"{div_en} - {dep_mr}",
                "depot_name_mr": dep_mr,
                "division": div_en,
                "district": dist,
                "state": state,
                "std_code": None,
                "phone": dm.get("phone") or None,
                "mobile": dm.get("mobile") or None,
                "latitude": None,
                "longitude": None,
                "coordinate_source": None,
                "coordinate_accuracy": None,
                "osm_id": None,
                "linked_stop_id": None,
                "historical_stop_ids": [],
                "source_ids": ["SRC_MSRTC_DEPO_MANAGERS"],
                "verification_status": "official_verified",
                "manual_review": False,
                "notes": f"Official MSRTC depot from Bus_Stands_Depo.aspx ({div_mr}).",
            }

    # Helper to resolve or create a canonical stop from routeDetail/service stop code + name
    def resolve_or_create_stop(stop_cd, stop_name, hint_dist=None, hint_state=None, source_id="SRC_NPUBLIC_ROUTE_DETAIL"):
        cd = (stop_cd or "").strip().upper()
        nm = (stop_name or "").strip()
        nm_up = nm.upper()
        # 1. Exact stop_code match (prefer matching district if multiple)
        cands = code_to_stop_ids.get(cd, []) if cd else []
        if len(cands) == 1:
            return cands[0]
        if len(cands) > 1:
            for csid in cands:
                if (stops_by_id[csid]["name_en"] or "").upper() == nm_up:
                    return csid
            if hint_dist:
                for csid in cands:
                    if (stops_by_id[csid]["district"] or "").upper() == hint_dist.upper():
                        return csid
            return cands[0]
        # 2. Exact (name_en, hint_dist)
        if hint_dist and (nm_up, hint_dist.upper()) in en_dist_to_stop_id:
            return en_dist_to_stop_id[(nm_up, hint_dist.upper())]
        # 3. Exact name_en if unique
        ens = en_to_stop_ids.get(nm_up, [])
        if len(ens) == 1:
            return ens[0]
        if len(ens) > 1 and hint_dist:
            for esid in ens:
                if (stops_by_id[esid]["district"] or "").upper() == hint_dist.upper():
                    return esid
            return ens[0]
        # 4. Create new canonical intermediate/observed stop
        sid = f"STOP_OBS_{slugify(cd or nm)}_{short_hash(cd + '|' + nm)}"
        if sid not in stops_by_id:
            stops_by_id[sid] = {
                "stop_id": sid,
                "official_name": nm or cd,
                "name_en": nm or cd,
                "name_mr": None,
                "stop_code": cd or None,
                "aliases": [x for x in [nm, cd] if x],
                "merged_from": [],
                "stop_type": "boarding_stop",
                "district": hint_dist,
                "raw_district_name": None,
                "taluka": None,
                "city_or_town": nm or None,
                "state": hint_state or "Maharashtra",
                "latitude": None,
                "longitude": None,
                "coordinate_source": None,
                "coordinate_accuracy": None,
                "coordinate_verification_status": "no_sourced_coordinate",
                "osm_id": None,
                "address": None,
                "phone": None,
                "std_code": None,
                "portal_stop_id": None,
                "portal_label": None,
                "source_ids": [source_id],
                "verification_status": "official_observed",
                "is_passenger_stop": True,
                "is_depot": False,
                "is_seed_record": False,
                "manual_review": False,
                "notes": f"Observed in official MSRTC route stop sequence / service result (code={cd}).",
            }
            if cd:
                code_to_stop_ids[cd].append(sid)
            if nm_up:
                en_to_stop_ids[nm_up].append(sid)
        return sid

    # 4. Ingest Routes, Route_Stops, Services, Fares from npublic_searches + seed
    routes_by_id = {}
    route_stops_list = []
    services_list = []
    fares_map = {}

    # Track unique route signatures from npublic searches
    # Key: (route_name, start_pt, end_pt, seq_signature)
    npublic_route_map = {}  # (route_name, start_pt, end_pt, seq_sig) -> route_id
    npublic_base_map = {}   # (route_name, start_pt, end_pt) -> list of route_ids

    search_files = sorted(glob.glob(f"{RAW_OFF}/npublic_searches/*.json"))
    # First pass: ingest all complete route_details sequences
    for fp in search_files:
        d = json.load(open(fp, encoding="utf-8"))
        from_pid = str(d["from_id"])
        to_pid = str(d["to_id"])
        from_sid = portal_id_to_stop_id.get(from_pid)
        to_sid = portal_id_to_stop_id.get(to_pid)
        from_dist = stops_by_id[from_sid]["district"] if from_sid else None
        to_dist = stops_by_id[to_sid]["district"] if to_sid else None

        for raw_sno, rd in d.get("route_details", {}).items():
            seq = rd.get("stops") or []
            if len(seq) < 2:
                continue
            rname = rd["route_name"].strip()
            sp = rd["starting_point"].strip()
            ep = rd["ending_point"].strip()
            seq_sig = "|".join(f"{x['bus_stop_cd']}:{x['bus_stop_name']}" for x in seq)
            rkey = (rname, sp, ep, seq_sig)
            if rkey in npublic_route_map:
                continue

            # Check if this corresponds to seed route RTE_DADAR_EAST_PUNE_RLY_STN (via Breman Chowk or Chinchwad)
            rid = f"RTE_NP_{slugify(sp)[:14]}_{slugify(ep)[:14]}_{short_hash('|'.join(rkey))}"
            if rname == "DADAR EAST TO PUNE RLY. STN." and sp == "DADAR EAST" and ep == "PUNE RLY. STN." and "RTE_DADAR_EAST_PUNE_RLY_STN" not in routes_by_id:
                rid = "RTE_DADAR_EAST_PUNE_RLY_STN"
                change_log_entries.append("Upgraded seed route `RTE_DADAR_EAST_PUNE_RLY_STN` from partial (3 stops) to complete_verified (14 stops, 152.6 km) using official `npublic.msrtcors.com` routeDetail observation.")

            # Resolve all stops in sequence
            seq_sorted = sorted(seq, key=lambda x: x["stop_seq_no"] if x["stop_seq_no"] is not None else 9999)
            orig_item = seq_sorted[0]
            dest_item = seq_sorted[-1]
            # Anchor endpoints to search from_sid / to_sid if names match
            orig_sid = from_sid if (from_sid and orig_item["bus_stop_name"].upper() == (stops_by_id[from_sid]["name_en"] or "").upper()) else resolve_or_create_stop(orig_item["bus_stop_cd"], orig_item["bus_stop_name"], from_dist)
            dest_sid = to_sid if (to_sid and dest_item["bus_stop_name"].upper() == (stops_by_id[to_sid]["name_en"] or "").upper()) else resolve_or_create_stop(dest_item["bus_stop_cd"], dest_item["bus_stop_name"], to_dist)

            resolved_seq = []
            districts_trav = []
            states_trav = set()
            for idx_s, item in enumerate(seq_sorted, 1):
                if idx_s == 1:
                    ssid = orig_sid
                elif idx_s == len(seq_sorted):
                    ssid = dest_sid
                else:
                    ssid = resolve_or_create_stop(item["bus_stop_cd"], item["bus_stop_name"])
                s_obj = stops_by_id[ssid]
                if s_obj["district"] and s_obj["district"] not in districts_trav:
                    districts_trav.append(s_obj["district"])
                if s_obj["state"]:
                    states_trav.add(s_obj["state"])
                resolved_seq.append((idx_s, item, ssid, s_obj))

            last_dist_km = seq_sorted[-1].get("dist_km")
            # Parse duration from matching service
            dur_str = None
            for svc in d.get("services", []):
                if svc["route_name"].strip() == rname and svc["starting_point"].strip() == sp and svc["ending_point"].strip() == ep:
                    dur_str = svc.get("duration_raw")
                    break

            via_stops = [x[1]["bus_stop_name"] for x in resolved_seq[1:-1]]
            crosses_state = any(st != "Maharashtra" for st in states_trav)
            routes_by_id[rid] = {
                "route_id": rid,
                "route_name": rname,
                "origin_name": sp,
                "destination_name": ep,
                "origin_stop_id": orig_sid,
                "destination_stop_id": dest_sid,
                "origin_district": stops_by_id[orig_sid]["district"],
                "destination_district": stops_by_id[dest_sid]["district"],
                "origin_state": stops_by_id[orig_sid]["state"],
                "destination_state": stops_by_id[dest_sid]["state"],
                "direction": f"{sp} -> {ep}",
                "districts_traversed": districts_trav,
                "crosses_state_boundary": crosses_state,
                "via_stops_text": via_stops,
                "stop_count": len(resolved_seq),
                "route_distance_km": last_dist_km,
                "estimated_duration": dur_str,
                "route_type": "interstate" if crosses_state else ("intradistrict" if len(districts_trav) == 1 else "interdistrict"),
                "operating_status": "active_observed",
                "operator": "MSRTC",
                "completeness_status": "complete_verified",
                "stop_sequence_complete": True,
                "geometry_status": "unavailable",
                "geometry_source": None,
                "source_ids": ["SRC_NPUBLIC_ROUTE_DETAIL", "SRC_NPUBLIC_RESERVATION"],
                "verification_status": "official_verified",
                "notes": f"Complete {len(resolved_seq)}-stop ordered sequence captured from official MSRTC routeDetail dialog on 2026-12-02.",
            }
            npublic_route_map[rkey] = rid
            npublic_base_map.setdefault((rname, sp, ep), []).append(rid)

            for seq_num, item, ssid, s_obj in resolved_seq:
                route_stops_list.append({
                    "route_stop_id": f"RS_{rid}_{seq_num:03d}",
                    "route_id": rid,
                    "stop_id": ssid,
                    "stop_name": s_obj["name_en"],
                    "stop_code": item["bus_stop_cd"] or s_obj["stop_code"],
                    "stop_sequence": seq_num,
                    "direction": f"{sp} -> {ep}",
                    "district": s_obj["district"],
                    "state": s_obj["state"],
                    "stage_no": item["stage_no"],
                    "distance_from_origin_km": item["dist_km"],
                    "duration_from_prev": item["duration_mm_ss"],
                    "halt_time": item["halt_time_mm_ss"],
                    "arrival_time_offset": item["arrival_time"],
                    "departure_time_offset": item["departure_time"],
                    "boarding_allowed": item["boarding_stop"],
                    "alighting_allowed": item["alighting_stop"],
                    "source_id": "SRC_NPUBLIC_ROUTE_DETAIL",
                    "verification_status": "official_verified",
                    "sequence_complete": True,
                    "is_origin": (seq_num == 1),
                    "is_destination": (seq_num == len(resolved_seq)),
                    "notes": None,
                })

    # Second pass: ingest remaining routes (where routeDetail was empty) AND all services + fares
    seen_svcs = set()
    for fp in search_files:
        d = json.load(open(fp, encoding="utf-8"))
        from_pid = str(d["from_id"])
        to_pid = str(d["to_id"])
        from_sid = portal_id_to_stop_id.get(from_pid)
        to_sid = portal_id_to_stop_id.get(to_pid)

        for svc in d.get("services", []):
            rname = svc["route_name"].strip()
            sp = svc["starting_point"].strip()
            ep = svc["ending_point"].strip()
            bkey = (rname, sp, ep)

            if bkey in npublic_base_map:
                rid = npublic_base_map[bkey][0]
            else:
                # Create endpoint_only or partial_verified route
                orig_sid = from_sid if (from_sid and sp.upper() == (stops_by_id[from_sid]["name_en"] or "").upper()) else resolve_or_create_stop("", sp, stops_by_id[from_sid]["district"] if from_sid else None, source_id="SRC_NPUBLIC_RESERVATION")
                dest_sid = to_sid if (to_sid and ep.upper() == (stops_by_id[to_sid]["name_en"] or "").upper()) else resolve_or_create_stop("", ep, stops_by_id[to_sid]["district"] if to_sid else None, source_id="SRC_NPUBLIC_RESERVATION")

                rid = f"RTE_NP_{slugify(sp)[:14]}_{slugify(ep)[:14]}_{short_hash('|'.join(bkey))}"
                via_m = re.search(r"\bVIA\s+(.+)$", rname, re.I)
                via_txt = [x.strip() for x in re.split(r"[,/]", via_m.group(1))] if via_m else []

                o_obj = stops_by_id[orig_sid]
                d_obj = stops_by_id[dest_sid]
                dists = [x for x in [o_obj["district"], d_obj["district"]] if x]
                dists = list(dict.fromkeys(dists))
                crosses = (o_obj["state"] != "Maharashtra") or (d_obj["state"] != "Maharashtra")

                # Build endpoint (+ via if resolvable? Keep endpoint_only unless verified sequence)
                routes_by_id[rid] = {
                    "route_id": rid,
                    "route_name": rname,
                    "origin_name": sp,
                    "destination_name": ep,
                    "origin_stop_id": orig_sid,
                    "destination_stop_id": dest_sid,
                    "origin_district": o_obj["district"],
                    "destination_district": d_obj["district"],
                    "origin_state": o_obj["state"],
                    "destination_state": d_obj["state"],
                    "direction": f"{sp} -> {ep}",
                    "districts_traversed": dists,
                    "crosses_state_boundary": crosses,
                    "via_stops_text": via_txt,
                    "stop_count": 2,
                    "route_distance_km": None,
                    "estimated_duration": svc.get("duration_raw"),
                    "route_type": "interstate" if crosses else ("intradistrict" if len(dists) == 1 else "interdistrict"),
                    "operating_status": "active_observed",
                    "operator": "MSRTC",
                    "completeness_status": "partial_verified" if via_txt else "endpoint_only",
                    "stop_sequence_complete": False,
                    "geometry_status": "unavailable",
                    "geometry_source": None,
                    "source_ids": ["SRC_NPUBLIC_RESERVATION"],
                    "verification_status": "official_observed",
                    "notes": "Observed in official MSRTC reservation search; routeDetail returned no intermediate stop table, so stop sequence is incomplete." + (f" Route label mentions VIA: {', '.join(via_txt)}." if via_txt else ""),
                }
                npublic_base_map[bkey] = [rid]
                for seq_num, s_obj in [(1, o_obj), (2, d_obj)]:
                    route_stops_list.append({
                        "route_stop_id": f"RS_{rid}_{seq_num:03d}",
                        "route_id": rid,
                        "stop_id": s_obj["stop_id"],
                        "stop_name": s_obj["name_en"],
                        "stop_code": s_obj["stop_code"],
                        "stop_sequence": seq_num,
                        "direction": f"{sp} -> {ep}",
                        "district": s_obj["district"],
                        "state": s_obj["state"],
                        "stage_no": None,
                        "distance_from_origin_km": None,
                        "duration_from_prev": None,
                        "halt_time": None,
                        "arrival_time_offset": None,
                        "departure_time_offset": None,
                        "boarding_allowed": None,
                        "alighting_allowed": None,
                        "source_id": "SRC_NPUBLIC_RESERVATION",
                        "verification_status": "official_observed",
                        "sequence_complete": False,
                        "is_origin": (seq_num == 1),
                        "is_destination": (seq_num == 2),
                        "notes": "Endpoints only; intermediate stops not exposed in portal routeDetail.",
                    })

            # Add service record
            sno_clean = clean_service_no(svc["service_no"])
            dep_t = svc.get("departure_time")
            arr_t = svc.get("arrival_time")
            svc_key = (sno_clean, rid, dep_t, d["travel_date"])
            if svc_key not in seen_svcs:
                seen_svcs.add(svc_key)
                svc_id = f"SVC_NP_{slugify(sno_clean)}_{short_hash('|'.join(str(x) for x in svc_key))}"
                r_obj = routes_by_id[rid]
                services_list.append({
                    "service_id": svc_id,
                    "route_id": rid,
                    "service_no": sno_clean,
                    "service_name": rname,
                    "service_category": svc["bus_type"],
                    "bus_type": svc["bus_type"],
                    "departure_stop_id": r_obj["origin_stop_id"],
                    "departure_time": dep_t,
                    "arrival_stop_id": r_obj["destination_stop_id"],
                    "arrival_time": arr_t,
                    "duration": svc.get("duration_raw"),
                    "operating_days": None,
                    "schedule_type": "date_specific_observed",
                    "valid_from": None,
                    "valid_until": None,
                    "fare": svc.get("fare_inr"),
                    "currency": "INR" if svc.get("fare_inr") is not None else None,
                    "service_status": "observed_available",
                    "source_id": "SRC_NPUBLIC_RESERVATION",
                    "observation_date": "2026-12-03",
                    "verification_status": "official_observed",
                    "notes": f"Observed for travel date 2026-12-03 (accessed 2026-12-02) on npublic.msrtcors.com; not established as a permanent daily schedule.",
                })

            # Add fare observation
            if svc.get("fare_inr") is not None:
                r_obj = routes_by_id[rid]
                fkey = (rid, svc["bus_type"], svc["fare_inr"])
                if fkey not in fares_map:
                    fares_map[fkey] = {
                        "fare_id": f"FARE_{short_hash('|'.join(str(x) for x in fkey))}",
                        "route_id": rid,
                        "origin_stop_id": r_obj["origin_stop_id"],
                        "origin_name": r_obj["origin_name"],
                        "destination_stop_id": r_obj["destination_stop_id"],
                        "destination_name": r_obj["destination_name"],
                        "service_category": svc["bus_type"],
                        "bus_type": svc["bus_type"],
                        "adult_fare": svc["fare_inr"],
                        "child_fare": None,
                        "concession_category": "standard_adult",
                        "reservation_charges": None,
                        "other_surcharges": None,
                        "currency": "INR",
                        "source_id": "SRC_NPUBLIC_RESERVATION",
                        "observation_date": "2026-12-03",
                        "validity_period": "date_specific_observation",
                        "verification_status": "official_observed",
                        "notes": "Adult fare observed on MSRTC reservation portal for 2026-12-03.",
                    }

    # 5. Preserve remaining seed routes (PAREL TO JUNNAR, BHIMASHANKAR TO KURLA NEHRU NAGAR) & seed services
    for sr in seed_routes:
        rid = sr["route_id"]
        if rid not in routes_by_id:
            o_obj = stops_by_id[sr["origin_stop_id"]]
            d_obj = stops_by_id[sr["destination_stop_id"]]
            dists = list(dict.fromkeys([x for x in [o_obj["district"], d_obj["district"]] if x]))
            routes_by_id[rid] = {
                "route_id": rid,
                "route_name": sr["route_name"],
                "origin_name": sr["origin_name"],
                "destination_name": sr["destination_name"],
                "origin_stop_id": sr["origin_stop_id"],
                "destination_stop_id": sr["destination_stop_id"],
                "origin_district": o_obj["district"],
                "destination_district": d_obj["district"],
                "origin_state": o_obj["state"],
                "destination_state": d_obj["state"],
                "direction": f"{sr['origin_name']} -> {sr['destination_name']}",
                "districts_traversed": dists,
                "crosses_state_boundary": False,
                "via_stops_text": list(sr.get("via_stops_text") or []),
                "stop_count": 2,
                "route_distance_km": None,
                "estimated_duration": None,
                "route_type": "interdistrict",
                "operating_status": "popular_route_listed",
                "operator": "MSRTC",
                "completeness_status": "endpoint_only",
                "stop_sequence_complete": False,
                "geometry_status": "unavailable",
                "geometry_source": None,
                "source_ids": ["SRC_SEED_REPAIRED"],
                "verification_status": "official_observed",
                "notes": sr.get("notes"),
            }
            for rs in seed_rs:
                if rs["route_id"] == rid:
                    s_obj = stops_by_id[rs["stop_id"]]
                    route_stops_list.append({
                        "route_stop_id": rs["route_stop_id"],
                        "route_id": rid,
                        "stop_id": rs["stop_id"],
                        "stop_name": s_obj["name_en"],
                        "stop_code": s_obj["stop_code"],
                        "stop_sequence": rs["stop_sequence"],
                        "direction": f"{sr['origin_name']} -> {sr['destination_name']}",
                        "district": s_obj["district"],
                        "state": s_obj["state"],
                        "stage_no": None,
                        "distance_from_origin_km": rs.get("distance_from_origin_km"),
                        "duration_from_prev": None,
                        "halt_time": None,
                        "arrival_time_offset": None,
                        "departure_time_offset": None,
                        "boarding_allowed": None,
                        "alighting_allowed": None,
                        "source_id": "SRC_SEED_REPAIRED",
                        "verification_status": "official_observed",
                        "sequence_complete": False,
                        "is_origin": (rs["stop_sequence"] == 1),
                        "is_destination": (rs["stop_sequence"] == 2),
                        "notes": rs.get("notes") or rs.get("sequence_note"),
                    })

    for ssvc in seed_svcs:
        r_obj = routes_by_id[ssvc["route_id"]]
        services_list.append({
            "service_id": ssvc["service_id"],
            "route_id": ssvc["route_id"],
            "service_no": ssvc["service_no"],
            "service_name": r_obj["route_name"],
            "service_category": ssvc["bus_type"],
            "bus_type": ssvc["bus_type"],
            "departure_stop_id": r_obj["origin_stop_id"],
            "departure_time": ssvc["departure_time"],
            "arrival_stop_id": r_obj["destination_stop_id"],
            "arrival_time": ssvc["arrival_time"],
            "duration": ssvc.get("duration"),
            "operating_days": ssvc.get("days_of_operation"),
            "schedule_type": ssvc.get("schedule_type", "date_specific_observed"),
            "valid_from": None,
            "valid_until": None,
            "fare": ssvc.get("fare_inr"),
            "currency": ssvc.get("fare_currency", "INR"),
            "service_status": "observed_available",
            "source_id": "SRC_SEED_REPAIRED",
            "observation_date": ssvc.get("service_date", "2026-12-02"),
            "verification_status": "official_observed",
            "notes": ssvc.get("notes"),
        })

    # 6. Ingest Official Shivshahi & Shivneri routes (explicitly marked official_verified, endpoint_only / partial_verified)
    def split_mr_route(route_mr):
        via = []
        txt = route_mr
        if "मार्गे" in txt:
            idx = txt.find("मार्गे")
            via_part = txt[idx + len("मार्गे"):].strip(" ,.-:")
            if via_part:
                via = [via_part]
            txt = txt[:idx].strip(" ,.-")
        if " ते " in txt:
            parts = txt.split(" ते ", 1)
            return parts[0].strip(), parts[1].strip(), via
        if "-" in txt:
            parts = txt.split("-", 1)
            return parts[0].strip(), parts[1].strip(), via
        return txt, "", via

    for fname, src_id, cat in [
        ("parsed_shivshahi_routes.json", "SRC_MSRTC_SHIVSHAHI", "SHIVSHAHI"),
        ("parsed_shivneri_routes.json", "SRC_MSRTC_SHIVNERI", "AC-SHIVNERI"),
    ]:
        ac_rows = json.load(open(f"{RAW_OFF}/{fname}", encoding="utf-8"))
        for ar in ac_rows:
            div_mr = ar["division_mr"]
            div_en = DIV_MR_TO_DIST.get(div_mr, div_mr)
            dist, state = normalize_district_and_state(div_en, "", "")
            orig_mr, dest_mr, via_mr = split_mr_route(ar["route_mr"])
            if not dest_mr:
                continue
            rid = f"RTE_{cat[:4]}_{short_hash(div_mr + '|' + ar['route_mr'])}"
            if rid in routes_by_id:
                continue
            # Match or create stop records cleanly
            def find_mr_stop(nm_mr, hint_d):
                for st in stops_by_id.values():
                    if st["name_mr"] and st["name_mr"].strip() == nm_mr.strip():
                        return st["stop_id"]
                sid = f"STOP_ACMR_{short_hash(nm_mr)}"
                if sid not in stops_by_id:
                    stops_by_id[sid] = {
                        "stop_id": sid,
                        "official_name": nm_mr,
                        "name_en": nm_mr,
                        "name_mr": nm_mr,
                        "stop_code": None,
                        "aliases": [nm_mr],
                        "merged_from": [],
                        "stop_type": "bus_stand",
                        "district": hint_d,
                        "raw_district_name": div_mr,
                        "taluka": None,
                        "city_or_town": None,
                        "state": "Maharashtra",
                        "latitude": None,
                        "longitude": None,
                        "coordinate_source": None,
                        "coordinate_accuracy": None,
                        "coordinate_verification_status": "no_sourced_coordinate",
                        "osm_id": None,
                        "address": None,
                        "phone": None,
                        "std_code": None,
                        "portal_stop_id": None,
                        "portal_label": None,
                        "source_ids": [src_id],
                        "verification_status": "official_verified",
                        "is_passenger_stop": True,
                        "is_depot": False,
                        "is_seed_record": False,
                        "manual_review": True,
                        "notes": f"Marathi stop name from official MSRTC {cat} service table ({div_mr}); English transliteration/coordinates pending.",
                    }
                return sid

            o_sid = find_mr_stop(orig_mr, dist)
            d_sid = find_mr_stop(dest_mr, None)
            o_obj = stops_by_id[o_sid]
            d_obj = stops_by_id[d_sid]
            dists = list(dict.fromkeys([x for x in [o_obj["district"], d_obj["district"]] if x]))

            routes_by_id[rid] = {
                "route_id": rid,
                "route_name": ar["route_mr"],
                "origin_name": orig_mr,
                "destination_name": dest_mr,
                "origin_stop_id": o_sid,
                "destination_stop_id": d_sid,
                "origin_district": o_obj["district"],
                "destination_district": d_obj["district"],
                "origin_state": o_obj["state"],
                "destination_state": d_obj["state"],
                "direction": f"{orig_mr} -> {dest_mr}",
                "districts_traversed": dists,
                "crosses_state_boundary": False,
                "via_stops_text": via_mr,
                "stop_count": 2,
                "route_distance_km": None,
                "estimated_duration": None,
                "route_type": "ac_express",
                "operating_status": f"official_listed ({ar['daily_trips']} daily trips)" if ar.get("daily_trips") else "official_listed",
                "operator": "MSRTC",
                "completeness_status": "partial_verified" if via_mr else "endpoint_only",
                "stop_sequence_complete": False,
                "geometry_status": "unavailable",
                "geometry_source": None,
                "source_ids": [src_id],
                "verification_status": "official_verified",
                "notes": f"Official MSRTC {cat} route listed under {div_mr} division (daily trips: {ar.get('daily_trips')}). Intermediate stop sequence not listed in source table.",
            }
            for seq_num, s_obj in [(1, o_obj), (2, d_obj)]:
                route_stops_list.append({
                    "route_stop_id": f"RS_{rid}_{seq_num:03d}",
                    "route_id": rid,
                    "stop_id": s_obj["stop_id"],
                    "stop_name": s_obj["name_en"],
                    "stop_code": s_obj["stop_code"],
                    "stop_sequence": seq_num,
                    "direction": f"{orig_mr} -> {dest_mr}",
                    "district": s_obj["district"],
                    "state": s_obj["state"],
                    "stage_no": None,
                    "distance_from_origin_km": None,
                    "duration_from_prev": None,
                    "halt_time": None,
                    "arrival_time_offset": None,
                    "departure_time_offset": None,
                    "boarding_allowed": None,
                    "alighting_allowed": None,
                    "source_id": src_id,
                    "verification_status": "official_verified",
                    "sequence_complete": False,
                    "is_origin": (seq_num == 1),
                    "is_destination": (seq_num == 2),
                    "notes": "Endpoints from official AC service summary table.",
                })

    # 7. Ingest Third-Party Supplementary Routes (clearly marked candidate_unverified / third_party_verified, ONLY if not already present by origin/dest)
    sup_routes = json.load(open(f"{RAW_SUP}/parsed_shivrajsinh_routes.json", encoding="utf-8"))
    existing_od_names = set()
    for r in routes_by_id.values():
        existing_od_names.add((r["origin_name"].upper(), r["destination_name"].upper()))
    for sr in sup_routes:
        orig_u = sr["origin_slug"].upper()
        dest_u = sr["destination_slug"].upper()
        if (orig_u, dest_u) in existing_od_names:
            continue
        o_sid = resolve_or_create_stop("", sr["origin_slug"], source_id="SRC_SHIVRAJSINH")
        d_sid = resolve_or_create_stop("", sr["destination_slug"], source_id="SRC_SHIVRAJSINH")
        o_obj, d_obj = stops_by_id[o_sid], stops_by_id[d_sid]
        rid = f"RTE_SUP_{slugify(orig_u)[:12]}_{slugify(dest_u)[:12]}_{short_hash(sr['slug'])}"
        dists = list(dict.fromkeys([x for x in [o_obj["district"], d_obj["district"]] if x]))
        routes_by_id[rid] = {
            "route_id": rid,
            "route_name": f"{sr['origin_slug']} TO {sr['destination_slug']}",
            "origin_name": sr["origin_slug"],
            "destination_name": sr["destination_slug"],
            "origin_stop_id": o_sid,
            "destination_stop_id": d_sid,
            "origin_district": o_obj["district"],
            "destination_district": d_obj["district"],
            "origin_state": o_obj["state"],
            "destination_state": d_obj["state"],
            "direction": f"{sr['origin_slug']} -> {sr['destination_slug']}",
            "districts_traversed": dists,
            "crosses_state_boundary": (o_obj["state"] != "Maharashtra" or d_obj["state"] != "Maharashtra"),
            "via_stops_text": [],
            "stop_count": 2,
            "route_distance_km": None,
            "estimated_duration": None,
            "route_type": "candidate_third_party",
            "operating_status": "unverified_third_party_listing",
            "operator": "MSRTC (third-party listed)",
            "completeness_status": "candidate_unverified",
            "stop_sequence_complete": False,
            "geometry_status": "unavailable",
            "geometry_source": None,
            "source_ids": ["SRC_SHIVRAJSINH"],
            "verification_status": "third_party_verified",
            "notes": f"Third-party route link from {sr['url']}; not verified against official MSRTC timetable.",
        }
        for seq_num, s_obj in [(1, o_obj), (2, d_obj)]:
            route_stops_list.append({
                "route_stop_id": f"RS_{rid}_{seq_num:03d}",
                "route_id": rid,
                "stop_id": s_obj["stop_id"],
                "stop_name": s_obj["name_en"],
                "stop_code": s_obj["stop_code"],
                "stop_sequence": seq_num,
                "direction": f"{sr['origin_slug']} -> {sr['destination_slug']}",
                "district": s_obj["district"],
                "state": s_obj["state"],
                "stage_no": None,
                "distance_from_origin_km": None,
                "duration_from_prev": None,
                "halt_time": None,
                "arrival_time_offset": None,
                "departure_time_offset": None,
                "boarding_allowed": None,
                "alighting_allowed": None,
                "source_id": "SRC_SHIVRAJSINH",
                "verification_status": "third_party_verified",
                "sequence_complete": False,
                "is_origin": (seq_num == 1),
                "is_destination": (seq_num == 2),
                "notes": "Third-party endpoint candidate only.",
            })

    # Apply any cached coordinates from geocoder (never overwriting seed verified coords)
    for st in stops_by_id.values():
        if st["latitude"] is None and st["stop_id"] in geo_cache:
            gc = geo_cache[st["stop_id"]]
            if gc.get("latitude") is not None:
                st["latitude"] = gc["latitude"]
                st["longitude"] = gc["longitude"]
                st["coordinate_source"] = gc["coordinate_source"]
                st["coordinate_accuracy"] = gc["coordinate_accuracy"]
                st["coordinate_verification_status"] = gc["coordinate_verification_status"]
                st["osm_id"] = gc.get("osm_id")

    for dep in depots_by_key.values():
        if dep["latitude"] is None and dep["depot_id"] in geo_cache:
            gc = geo_cache[dep["depot_id"]]
            if gc.get("latitude") is not None:
                dep["latitude"] = gc["latitude"]
                dep["longitude"] = gc["longitude"]
                dep["coordinate_source"] = gc["coordinate_source"]
                dep["coordinate_accuracy"] = gc["coordinate_accuracy"]
                dep["osm_id"] = gc.get("osm_id")

    # 8. Build Districts coverage table (all 36 Maharashtra districts)
    stops_list = list(stops_by_id.values())
    depots_list = list(depots_by_key.values())
    routes_list = list(routes_by_id.values())
    fares_list = list(fares_map.values())

    # Map route_id -> services count
    svcs_per_route = Counter(s["route_id"] for s in services_list)

    districts_list = []
    for idx, (dname, hist, div, reg) in enumerate(MH_DISTRICTS, 1):
        d_stops = [s for s in stops_list if s["district"] == dname]
        d_deps = [dp for dp in depots_list if dp["district"] == dname]
        d_orig = [r for r in routes_list if r["origin_district"] == dname]
        d_dest = [r for r in routes_list if r["destination_district"] == dname]
        d_trav = [r for r in routes_list if dname in (r["districts_traversed"] or [])]
        d_comp = [r for r in d_trav if r["completeness_status"] == "complete_verified"]
        d_part = [r for r in d_trav if r["completeness_status"] in ("partial_verified", "endpoint_only")]
        d_svcs = sum(svcs_per_route[r["route_id"]] for r in d_trav)
        d_coords = sum(1 for s in d_stops if s["latitude"] is not None)

        cov_status = "substantial_verified" if len(d_comp) >= 10 else ("moderate_verified" if len(d_comp) >= 1 else "partial")
        districts_list.append({
            "district_id": f"DIST_{idx:02d}_{slugify(dname)}",
            "district_name": dname,
            "historical_names": hist,
            "msrtc_division": div,
            "msrtc_region": reg,
            "state": "Maharashtra",
            "depot_count": len(d_deps),
            "stop_count": len(d_stops),
            "stops_with_coords_count": d_coords,
            "routes_originating_count": len(d_orig),
            "routes_terminating_count": len(d_dest),
            "routes_traversing_count": len(d_trav),
            "complete_routes_count": len(d_comp),
            "partial_or_endpoint_routes_count": len(d_part),
            "services_count": d_svcs,
            "coverage_status": cov_status,
            "last_research_date": "2026-12-02",
            "source_ids": ["SRC_NPUBLIC_AUTOCOMPLETE", "SRC_NPUBLIC_RESERVATION", "SRC_NPUBLIC_ROUTE_DETAIL", "SRC_MSRTC_DEPO_MANAGERS"],
            "notes": f"Verified {len(d_deps)} depots, {len(d_stops)} stops, {len(d_trav)} traversing routes ({len(d_comp)} with complete ordered stop sequences).",
        })

    # Write JSON files
    outputs = {
        "stops": stops_list,
        "depots": depots_list,
        "routes": routes_list,
        "route_stops": route_stops_list,
        "services": services_list,
        "fares": fares_list,
        "districts": districts_list,
        "sources": sources,
    }
    for name, data in outputs.items():
        with open(f"{JSON_DIR}/{name}.json", "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        if data:
            write_csv(f"{CSV_DIR}/{name}.csv", data, list(data[0].keys()))

    with open(f"{BASE}/raw/normalization_changelog_notes.json", "w", encoding="utf-8") as f:
        json.dump(change_log_entries, f, indent=2, ensure_ascii=False)

    print("=== Normalization Summary ===")
    for k, v in outputs.items():
        print(f"  {k:12s}: {len(v)} records")
    comp_cnt = Counter(r["completeness_status"] for r in routes_list)
    print("  Route completeness:", dict(comp_cnt))

if __name__ == "__main__":
    main()
