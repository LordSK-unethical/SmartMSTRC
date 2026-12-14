import json
import os
import re
import time
import html as htmllib
import requests

BASE = "/run/media/lordsk/DriveX/Smart MSRTC/Data Collection/msrtc-maharashtra-dataset"
RAW_OFF = f"{BASE}/raw/official_msrtc"
SEARCH_DIR = f"{RAW_OFF}/npublic_searches"
os.makedirs(SEARCH_DIR, exist_ok=True)

TRAVEL_DATE = "03/12/2026"

def clean_text(s):
    s = re.sub(r"<[^>]+>", " ", s)
    s = htmllib.unescape(s)
    s = s.replace("\xa0", " ").replace("\ufeff", "")
    return re.sub(r"\s+", " ", s).strip()

def load_stops():
    stops = json.load(open(f"{RAW_OFF}/npublic_autocomplete_stops.json", encoding="utf-8"))["stops"]
    by_exact = {}
    by_id = {}
    for st in stops:
        by_id[st["portal_stop_id"]] = st
        lbl = st["portal_label"]
        parts = lbl.split("-")
        if len(parts) >= 4:
            stop_en = "-".join(parts[1:-2]).strip().upper()
            dist = parts[-1].strip().upper()
            by_exact.setdefault((stop_en, dist), st)
            by_exact.setdefault((stop_en, "*"), st)
    return by_exact, by_id

def resolve(by_exact, stop_en, dist=None):
    key_en = stop_en.upper()
    if dist:
        hit = by_exact.get((key_en, dist.upper()))
        if hit:
            return hit
    return by_exact.get((key_en, "*"))

def build_od_pairs(by_exact, by_id):
    def sid(stop_en, dist=None):
        st = resolve(by_exact, stop_en, dist)
        return st["portal_stop_id"] if st else None

    # Canonical primary IDs per district / hub
    H = {
        "MUMBAI_CENTRAL": "5443",
        "DADAR_EAST": "5335",
        "PAREL": "5528",
        "KURLA": "5427",
        "BORIVALI_NC": "5311",
        "BORIVALI_SWD": "5312",
        "THANE_CBS": "4472",
        "KALYAN": sid("KALYAN", "THANE"),
        "PALGHAR": "8236",
        "VASAI": "86381",
        "BOISAR": "8041",
        "DAHANU": "7114",
        "ALIBAG": "17",
        "PANVEL": "5842",
        "MAHAD": "601",
        "ROHA": "1560",
        "PEN": "1271",
        "RATNAGIRI": "16599",
        "CHIPLUN": "10379",
        "KHED": "77646",
        "DAPOLI": "11572",
        "RAJAPUR": "15006",
        "KUDAL": "6237",
        "SAWANTWADI": "8663",
        "MALVAN": "6915",
        "SINDHUDURGNAGARI": "6408",
        "SWARGATE": "8934",
        "PUNE_RLY": "8888",
        "SHIVAJINAGAR": "8922",
        "BARAMATI": "4803",
        "JUNNAR": "9968",
        "INDAPUR": "9395",
        "SHIRUR": "62438",
        "DAUND": "7318",
        "BHIMASHANKAR": "93419",
        "SATARA": "31298",
        "KARAD": "28184",
        "MAHABALESHWAR": "28758",
        "PHALTAN": "30199",
        "WAI": "33617",
        "SANGLI": "34093",
        "MIRAJ": sid("MIRAJ", "SANGLI"),
        "ISLAMPUR": sid("ISLAMPUR", "SANGLI"),
        "VITA": sid("VITA", "SANGLI"),
        "KOLHAPUR": "24359",
        "ICHALKARANJI": sid("ICHALKARANJI", "KOLHAPUR"),
        "GADHINGLAJ": sid("GADHINGLAJ", "KOLHAPUR"),
        "SOLAPUR": "48932",
        "PANDHARPUR": sid("PANDHARPUR", "SOLAPUR"),
        "BARSHI": sid("BARSHI", "SOLAPUR"),
        "AKKALKOT": "19910",
        "SANGOLA": sid("SANGOLA", "SOLAPUR"),
        "NASHIK_CBS": "70436",
        "MALEGAON": sid("MALEGAON", "NASHIK"),
        "MANMAD": sid("MANMAD", "NASHIK"),
        "SINNAR": sid("SINNAR", "NASHIK"),
        "TRIMBAKESHWAR": sid("TRIMBAKESHWAR", "NASHIK"),
        "AHILYA_MALIWADA": "16955",
        "TARAKPUR": "17330",
        "SANGAMNER": "21321",
        "SHIRDI": "20618",
        "KOPARGAON": sid("KOPARGAON", "AHMEDNAGAR"),
        "DHULE": "65093",
        "SHIRPUR": sid("SHIRPUR", "DHULE"),
        "SAKRI": sid("SAKRI", "DHULE"),
        "JALGAON": "66856",
        "BHUSAWAL": sid("BHUSAWAL", "JALGAON"),
        "CHALISGAON": sid("CHALISGAON", "JALGAON"),
        "AMALNER": sid("AMALNER", "JALGAON"),
        "NANDURBAR": "60272",
        "SHAHADA": "61336",
        "NAVAPUR": "60598",
        "CSN": "36367",
        "PAITHAN": sid("PAITHAN", "CHHATRAPATI SAMBHAJINAGAR"),
        "SILLOD": sid("SILLOD", "CHHATRAPATI SAMBHAJINAGAR"),
        "VAIJAPUR": sid("VAIJAPUR", "CHHATRAPATI SAMBHAJINAGAR"),
        "GANGAPUR": sid("GANGAPUR", "CHHATRAPATI SAMBHAJINAGAR"),
        "JALNA": "63418",
        "PARTUR": sid("PARTUR", "JALNA"),
        "AMBAD": sid("AMBAD", "JALNA"),
        "BEED": "47739",
        "AMBEJOGAI": sid("AMBEJOGAI", "BEED"),
        "PARLI": sid("PARLI", "BEED"),
        "MAJALGAON": sid("MAJALGAON", "BEED"),
        "DHARASHIV": "86352",
        "TULJAPUR": "76023",
        "UMERGA": sid("UMERGA", "DHARASHIV"),
        "LATUR": "40264",
        "UDGIR": sid("UDGIR", "LATUR"),
        "AHMEDPUR": sid("AHMEDPUR", "LATUR"),
        "PARBHANI": "80167",
        "JINTUR": sid("JINTUR", "PARBHANI"),
        "SAILU": sid("SAILU", "PARBHANI"),
        "HINGOLI": "78713",
        "BASMAT": sid("BASMAT", "HINGOLI"),
        "KALAMNURI": sid("KALAMNURI", "HINGOLI"),
        "NANDED": "83193",
        "KINWAT": sid("KINWAT", "NANDED"),
        "DEGLUR": sid("DEGLUR", "NANDED"),
        "AMRAVATI": "27083",
        "PARATWADA": sid("PARATWADA", "AMRAVATI"),
        "WARUD": sid("WARUD", "AMRAVATI"),
        "AKOLA": "85786",
        "AKOT": sid("AKOT", "AKOLA"),
        "MURTIZAPUR": sid("MURTIZAPUR", "AKOLA"),
        "BULDHANA": "54969",
        "KHAMGAON": sid("KHAMGAON", "BULDHANA"),
        "SHEGAON": sid("SHEGAON", "BULDHANA"),
        "MALKAPUR": sid("MALKAPUR", "BULDHANA"),
        "WASHIM": "86380",
        "KARANJA": "22620",
        "RISOD": "26661",
        "YAVATMAL": "59524",
        "PUSAD": "58652",
        "WANI": "59272",
        "NAGPUR": "85069",
        "KATOL": "84629",
        "RAMTEK": "85447",
        "UMRED": "85761",
        "WARDHA": "46319",
        "HINGANGHAT": "44870",
        "ARVI": "44086",
        "BHANDARA": "41503",
        "TUMSAR": "54943",
        "SAKOLI": "54323",
        "GONDIA": "53061",
        "TIRODA": "54689",
        "AMGAON": "40773",
        "CHANDRAPUR": "45817",
        "BALLARPUR": "40106",
        "WARORA": "84007",
        "GADCHIROLI": "48400",
        "AHERI": "46510",
        # Interstate
        "PANJIM": "71935",
        "MAPUSA": "71915",
        "BELGAUM": "73214",
        "BIJAPUR": "73235",
        "BANGALORE": "73262",
        "SURAT": "72946",
        "AHMEDABAD": "72363",
        "INDORE": "74760",
        "BHOPAL": "74581",
        "HYDERABAD": "71045",
        "ADILABAD": "70903",
        "RAIPUR": "75013",
    }

    pairs = [
        # 1. Popular routes & reverse
        ("DADAR_EAST", "PUNE_RLY"), ("PUNE_RLY", "DADAR_EAST"),
        ("DADAR_EAST", "SWARGATE"), ("SWARGATE", "DADAR_EAST"),
        ("MALKAPUR", "BORIVALI_NC"), ("BORIVALI_NC", "MALKAPUR"),
        ("GANGAPUR", "KURLA"), ("KURLA", "GANGAPUR"),
        ("PAREL", "JUNNAR"), ("JUNNAR", "PAREL"),
        ("BHIMASHANKAR", "KURLA"), ("KURLA", "BHIMASHANKAR"),
        ("THANE_CBS", "SWARGATE"), ("SWARGATE", "THANE_CBS"),
        ("BORIVALI_SWD", "SWARGATE"), ("SWARGATE", "BORIVALI_SWD"),

        # 2. Intra-district pairs across ALL 36 districts
        # Mumbai / Suburban / Thane / Palghar / Konkan
        ("MUMBAI_CENTRAL", "ALIBAG"), ("ALIBAG", "MUMBAI_CENTRAL"),
        ("MUMBAI_CENTRAL", "PANVEL"), ("MUMBAI_CENTRAL", "MAHAD"), ("MAHAD", "MUMBAI_CENTRAL"),
        ("BORIVALI_NC", "MAHAD"), ("BORIVALI_NC", "THANE_CBS"),
        ("THANE_CBS", "KALYAN"), ("THANE_CBS", "PALGHAR"), ("THANE_CBS", "DAHANU"),
        ("PALGHAR", "VASAI"), ("PALGHAR", "BOISAR"), ("PALGHAR", "DAHANU"), ("VASAI", "BOISAR"),
        ("ALIBAG", "PANVEL"), ("ALIBAG", "MAHAD"), ("ALIBAG", "ROHA"), ("PANVEL", "MAHAD"),
        ("RATNAGIRI", "CHIPLUN"), ("CHIPLUN", "RATNAGIRI"), ("RATNAGIRI", "DAPOLI"), ("RATNAGIRI", "RAJAPUR"), ("CHIPLUN", "KHED"),
        ("KUDAL", "SAWANTWADI"), ("SAWANTWADI", "KUDAL"), ("KUDAL", "MALVAN"), ("SAWANTWADI", "MALVAN"),
        # Western Maharashtra
        ("SWARGATE", "BARAMATI"), ("BARAMATI", "SWARGATE"), ("SWARGATE", "INDAPUR"), ("SHIVAJINAGAR", "JUNNAR"), ("SHIVAJINAGAR", "SHIRUR"), ("SWARGATE", "DAUND"),
        ("SATARA", "KARAD"), ("KARAD", "SATARA"), ("SATARA", "MAHABALESHWAR"), ("SATARA", "PHALTAN"), ("SATARA", "WAI"),
        ("SANGLI", "MIRAJ"), ("SANGLI", "ISLAMPUR"), ("SANGLI", "VITA"), ("MIRAJ", "ISLAMPUR"),
        ("KOLHAPUR", "ICHALKARANJI"), ("KOLHAPUR", "GADHINGLAJ"), ("ICHALKARANJI", "KOLHAPUR"),
        ("SOLAPUR", "PANDHARPUR"), ("PANDHARPUR", "SOLAPUR"), ("SOLAPUR", "BARSHI"), ("SOLAPUR", "AKKALKOT"), ("SOLAPUR", "SANGOLA"),
        # North Maharashtra / Khandesh
        ("NASHIK_CBS", "MALEGAON"), ("MALEGAON", "NASHIK_CBS"), ("NASHIK_CBS", "MANMAD"), ("NASHIK_CBS", "SINNAR"), ("NASHIK_CBS", "TRIMBAKESHWAR"),
        ("TARAKPUR", "SANGAMNER"), ("AHILYA_MALIWADA", "SHIRDI"), ("TARAKPUR", "KOPARGAON"), ("SANGAMNER", "SHIRDI"),
        ("DHULE", "SHIRPUR"), ("SHIRPUR", "DHULE"), ("DHULE", "SAKRI"),
        ("JALGAON", "BHUSAWAL"), ("JALGAON", "CHALISGAON"), ("JALGAON", "AMALNER"), ("CHALISGAON", "JALGAON"),
        ("NANDURBAR", "SHAHADA"), ("SHAHADA", "NANDURBAR"), ("NANDURBAR", "NAVAPUR"),
        # Marathwada
        ("CSN", "PAITHAN"), ("CSN", "SILLOD"), ("CSN", "VAIJAPUR"), ("PAITHAN", "CSN"),
        ("JALNA", "PARTUR"), ("JALNA", "AMBAD"),
        ("BEED", "AMBEJOGAI"), ("AMBEJOGAI", "BEED"), ("BEED", "PARLI"), ("BEED", "MAJALGAON"),
        ("DHARASHIV", "TULJAPUR"), ("TULJAPUR", "DHARASHIV"), ("DHARASHIV", "UMERGA"),
        ("LATUR", "UDGIR"), ("UDGIR", "LATUR"), ("LATUR", "AHMEDPUR"),
        ("PARBHANI", "JINTUR"), ("PARBHANI", "SAILU"),
        ("HINGOLI", "BASMAT"), ("HINGOLI", "KALAMNURI"),
        ("NANDED", "KINWAT"), ("NANDED", "DEGLUR"), ("KINWAT", "NANDED"),
        # Vidarbha
        ("AMRAVATI", "PARATWADA"), ("PARATWADA", "AMRAVATI"), ("AMRAVATI", "WARUD"),
        ("AKOLA", "AKOT"), ("AKOLA", "MURTIZAPUR"),
        ("BULDHANA", "KHAMGAON"), ("BULDHANA", "SHEGAON"), ("KHAMGAON", "SHEGAON"), ("BULDHANA", "MALKAPUR"),
        ("WASHIM", "KARANJA"), ("WASHIM", "RISOD"),
        ("YAVATMAL", "PUSAD"), ("PUSAD", "YAVATMAL"), ("YAVATMAL", "WANI"),
        ("NAGPUR", "KATOL"), ("NAGPUR", "RAMTEK"), ("NAGPUR", "UMRED"),
        ("WARDHA", "HINGANGHAT"), ("WARDHA", "ARVI"),
        ("BHANDARA", "TUMSAR"), ("BHANDARA", "SAKOLI"),
        ("GONDIA", "TIRODA"), ("GONDIA", "AMGAON"),
        ("CHANDRAPUR", "BALLARPUR"), ("CHANDRAPUR", "WARORA"),
        ("GADCHIROLI", "AHERI"), ("AHERI", "GADCHIROLI"),

        # 3. Inter-district major corridors across all 36 districts
        # Mumbai <-> statewide
        ("MUMBAI_CENTRAL", "RATNAGIRI"), ("RATNAGIRI", "MUMBAI_CENTRAL"),
        ("MUMBAI_CENTRAL", "SAWANTWADI"), ("SAWANTWADI", "MUMBAI_CENTRAL"),
        ("MUMBAI_CENTRAL", "KUDAL"), ("MUMBAI_CENTRAL", "KOLHAPUR"), ("KOLHAPUR", "MUMBAI_CENTRAL"),
        ("MUMBAI_CENTRAL", "SATARA"), ("MUMBAI_CENTRAL", "SANGLI"),
        ("MUMBAI_CENTRAL", "NASHIK_CBS"), ("NASHIK_CBS", "MUMBAI_CENTRAL"),
        ("MUMBAI_CENTRAL", "SHIRDI"), ("MUMBAI_CENTRAL", "SOLAPUR"),
        ("DADAR_EAST", "KOLHAPUR"), ("KOLHAPUR", "DADAR_EAST"),
        ("DADAR_EAST", "SOLAPUR"), ("DADAR_EAST", "SATARA"), ("DADAR_EAST", "SANGLI"),
        ("KURLA", "RATNAGIRI"), ("KURLA", "CHIPLUN"), ("KURLA", "CSN"), ("KURLA", "AHILYA_MALIWADA"),
        ("KURLA", "SOLAPUR"), ("KURLA", "LATUR"), ("KURLA", "NANDED"), ("KURLA", "DHARASHIV"),
        ("BORIVALI_NC", "NASHIK_CBS"), ("BORIVALI_NC", "DHULE"), ("BORIVALI_NC", "JALGAON"), ("BORIVALI_NC", "NANDURBAR"),
        ("BORIVALI_NC", "KOLHAPUR"), ("BORIVALI_NC", "RATNAGIRI"), ("BORIVALI_NC", "CSN"),
        ("THANE_CBS", "NASHIK_CBS"), ("THANE_CBS", "SHIRDI"), ("THANE_CBS", "KOLHAPUR"), ("THANE_CBS", "SATARA"),
        ("THANE_CBS", "RATNAGIRI"), ("THANE_CBS", "ALIBAG"), ("THANE_CBS", "CSN"), ("THANE_CBS", "DHULE"),

        # Pune <-> statewide
        ("SWARGATE", "KOLHAPUR"), ("KOLHAPUR", "SWARGATE"),
        ("SWARGATE", "SATARA"), ("SATARA", "SWARGATE"),
        ("SWARGATE", "SANGLI"), ("SANGLI", "SWARGATE"),
        ("SWARGATE", "SOLAPUR"), ("SOLAPUR", "SWARGATE"),
        ("SWARGATE", "PANDHARPUR"), ("PANDHARPUR", "SWARGATE"),
        ("SWARGATE", "RATNAGIRI"), ("SWARGATE", "CHIPLUN"), ("SWARGATE", "KUDAL"), ("SWARGATE", "ALIBAG"),
        ("SWARGATE", "MAHABALESHWAR"), ("SWARGATE", "PANVEL"),
        ("SHIVAJINAGAR", "NASHIK_CBS"), ("NASHIK_CBS", "SHIVAJINAGAR"),
        ("SHIVAJINAGAR", "TARAKPUR"), ("TARAKPUR", "SHIVAJINAGAR"),
        ("SHIVAJINAGAR", "SHIRDI"), ("SHIVAJINAGAR", "CSN"), ("CSN", "SHIVAJINAGAR"),
        ("SHIVAJINAGAR", "DHULE"), ("SHIVAJINAGAR", "JALGAON"), ("SHIVAJINAGAR", "NANDURBAR"),
        ("SHIVAJINAGAR", "JALNA"), ("SHIVAJINAGAR", "BEED"), ("SHIVAJINAGAR", "LATUR"),
        ("SHIVAJINAGAR", "DHARASHIV"), ("SHIVAJINAGAR", "PARBHANI"), ("SHIVAJINAGAR", "HINGOLI"), ("SHIVAJINAGAR", "NANDED"),
        ("SHIVAJINAGAR", "AMRAVATI"), ("AMRAVATI", "SHIVAJINAGAR"),
        ("SHIVAJINAGAR", "AKOLA"), ("SHIVAJINAGAR", "BULDHANA"), ("SHIVAJINAGAR", "WASHIM"), ("SHIVAJINAGAR", "YAVATMAL"),
        ("SHIVAJINAGAR", "NAGPUR"), ("NAGPUR", "SHIVAJINAGAR"),
        ("PUNE_RLY", "NASHIK_CBS"), ("PUNE_RLY", "KOLHAPUR"), ("PUNE_RLY", "SOLAPUR"), ("PUNE_RLY", "CSN"), ("PUNE_RLY", "NAGPUR"),

        # Nashik / Khandesh regional
        ("NASHIK_CBS", "DHULE"), ("DHULE", "NASHIK_CBS"),
        ("NASHIK_CBS", "JALGAON"), ("JALGAON", "NASHIK_CBS"),
        ("NASHIK_CBS", "NANDURBAR"), ("NANDURBAR", "NASHIK_CBS"),
        ("NASHIK_CBS", "CSN"), ("CSN", "NASHIK_CBS"),
        ("NASHIK_CBS", "SHIRDI"), ("NASHIK_CBS", "TARAKPUR"), ("NASHIK_CBS", "PALGHAR"), ("NASHIK_CBS", "VASAI"),
        ("DHULE", "JALGAON"), ("DHULE", "NANDURBAR"), ("JALGAON", "CSN"), ("JALGAON", "AKOLA"), ("JALGAON", "NAGPUR"),

        # Kolhapur / Sangli / Satara / Solapur / Konkan regional
        ("KOLHAPUR", "SANGLI"), ("KOLHAPUR", "SATARA"), ("KOLHAPUR", "SOLAPUR"), ("KOLHAPUR", "RATNAGIRI"), ("KOLHAPUR", "KUDAL"), ("KOLHAPUR", "SAWANTWADI"),
        ("SANGLI", "SOLAPUR"), ("SANGLI", "SATARA"), ("SANGLI", "PANDHARPUR"), ("SANGLI", "LATUR"),
        ("SOLAPUR", "DHARASHIV"), ("SOLAPUR", "LATUR"), ("SOLAPUR", "CSN"), ("SOLAPUR", "BEED"), ("SOLAPUR", "NANDED"), ("SOLAPUR", "AKOLA"),

        # Marathwada regional
        ("CSN", "JALNA"), ("JALNA", "CSN"),
        ("CSN", "BEED"), ("BEED", "CSN"),
        ("CSN", "LATUR"), ("LATUR", "CSN"),
        ("CSN", "NANDED"), ("NANDED", "CSN"),
        ("CSN", "PARBHANI"), ("PARBHANI", "CSN"),
        ("CSN", "HINGOLI"), ("HINGOLI", "CSN"),
        ("CSN", "DHARASHIV"), ("DHARASHIV", "CSN"),
        ("CSN", "NAGPUR"), ("NAGPUR", "CSN"),
        ("CSN", "AMRAVATI"), ("CSN", "AKOLA"), ("CSN", "TARAKPUR"),
        ("LATUR", "NANDED"), ("LATUR", "DHARASHIV"), ("LATUR", "BEED"), ("LATUR", "PARBHANI"),
        ("NANDED", "PARBHANI"), ("NANDED", "HINGOLI"), ("NANDED", "YAVATMAL"), ("NANDED", "NAGPUR"), ("NANDED", "AMRAVATI"),
        ("JALNA", "PARBHANI"), ("JALNA", "BULDHANA"), ("JALNA", "WASHIM"),

        # Vidarbha regional
        ("NAGPUR", "AMRAVATI"), ("AMRAVATI", "NAGPUR"),
        ("NAGPUR", "AKOLA"), ("AKOLA", "NAGPUR"),
        ("NAGPUR", "WARDHA"), ("WARDHA", "NAGPUR"),
        ("NAGPUR", "BHANDARA"), ("BHANDARA", "NAGPUR"),
        ("NAGPUR", "GONDIA"), ("GONDIA", "NAGPUR"),
        ("NAGPUR", "CHANDRAPUR"), ("CHANDRAPUR", "NAGPUR"),
        ("NAGPUR", "GADCHIROLI"), ("GADCHIROLI", "NAGPUR"),
        ("NAGPUR", "YAVATMAL"), ("YAVATMAL", "NAGPUR"),
        ("NAGPUR", "WASHIM"), ("NAGPUR", "BULDHANA"),
        ("AMRAVATI", "AKOLA"), ("AMRAVATI", "YAVATMAL"), ("AMRAVATI", "WARDHA"), ("AMRAVATI", "WASHIM"), ("AMRAVATI", "BULDHANA"),
        ("AKOLA", "BULDHANA"), ("AKOLA", "WASHIM"), ("AKOLA", "SHEGAON"), ("AKOLA", "YAVATMAL"),
        ("CHANDRAPUR", "GADCHIROLI"), ("CHANDRAPUR", "WARDHA"), ("CHANDRAPUR", "YAVATMAL"),
        ("BHANDARA", "GONDIA"), ("GONDIA", "BHANDARA"),

        # 4. Inter-state MSRTC routes
        ("MUMBAI_CENTRAL", "PANJIM"), ("PANJIM", "MUMBAI_CENTRAL"),
        ("SWARGATE", "PANJIM"), ("KOLHAPUR", "PANJIM"), ("SAWANTWADI", "PANJIM"), ("MUMBAI_CENTRAL", "MAPUSA"),
        ("SWARGATE", "BELGAUM"), ("KOLHAPUR", "BELGAUM"), ("BELGAUM", "KOLHAPUR"), ("SANGLI", "BELGAUM"),
        ("SOLAPUR", "BIJAPUR"), ("BIJAPUR", "SOLAPUR"), ("MUMBAI_CENTRAL", "BANGALORE"), ("SWARGATE", "BANGALORE"),
        ("MUMBAI_CENTRAL", "SURAT"), ("SURAT", "MUMBAI_CENTRAL"), ("BORIVALI_NC", "SURAT"), ("NASHIK_CBS", "SURAT"), ("DHULE", "SURAT"), ("SHIRDI", "SURAT"), ("MUMBAI_CENTRAL", "AHMEDABAD"),
        ("SHIVAJINAGAR", "INDORE"), ("INDORE", "SHIVAJINAGAR"), ("NASHIK_CBS", "INDORE"), ("DHULE", "INDORE"), ("JALGAON", "INDORE"), ("AMRAVATI", "INDORE"), ("NAGPUR", "INDORE"), ("NAGPUR", "BHOPAL"), ("AMRAVATI", "BHOPAL"),
        ("SHIVAJINAGAR", "HYDERABAD"), ("SOLAPUR", "HYDERABAD"), ("LATUR", "HYDERABAD"), ("NANDED", "HYDERABAD"), ("HYDERABAD", "NANDED"), ("NAGPUR", "HYDERABAD"), ("YAVATMAL", "ADILABAD"), ("CHANDRAPUR", "ADILABAD"),
        ("NAGPUR", "RAIPUR"), ("GONDIA", "RAIPUR"),
    ]

    resolved_pairs = []
    seen = set()
    for a, b in pairs:
        ida, idb = H.get(a), H.get(b)
        if ida and idb and ida != idb and (ida, idb) not in seen:
            seen.add((ida, idb))
            resolved_pairs.append((ida, idb, a, b))
    return resolved_pairs, by_id

def fetch_route_detail(session, res_url, vs, row_idx, btn_id):
    resp = session.post(
        res_url,
        data={
            "javax.faces.partial.ajax": "true",
            "javax.faces.source": btn_id,
            "javax.faces.partial.execute": "@all",
            "javax.faces.partial.render": "routeDetail",
            btn_id: btn_id,
            "javax.faces.ViewState": vs,
        },
        headers={"Faces-Request": "partial/ajax", "X-Requested-With": "XMLHttpRequest"},
        timeout=25,
    )
    if resp.status_code != 200 or "radioDT_data" not in resp.text:
        return []
    m = re.search(r'<tbody id="radioDT_data"[^>]*>(.*?)</tbody>', resp.text, re.S)
    if not m:
        return []
    rows = []
    for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", m.group(1), re.S):
        if "ui-datatable-empty-message" in tr:
            continue
        raw_tds = re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S)
        if len(raw_tds) < 12:
            continue
        tds = [clean_text(x) for x in raw_tds]
        # Boarding / alighting might have icons
        boarding = True if ("check" in raw_tds[8].lower() or tds[8].lower() in ("y", "yes", "true")) else (False if tds[8] == "" and "times" in raw_tds[8].lower() else None)
        alighting = True if ("check" in raw_tds[9].lower() or tds[9].lower() in ("y", "yes", "true")) else (False if tds[9] == "" and "times" in raw_tds[9].lower() else None)
        rows.append({
            "sr_no": tds[0],
            "stop_seq_no": int(tds[1]) if tds[1].isdigit() else None,
            "bus_stop_cd": tds[2],
            "bus_stop_name": tds[3],
            "stage_no": tds[4],
            "dist_km": float(tds[5]) if re.match(r"^\d+(?:\.\d+)?$", tds[5]) else None,
            "duration_mm_ss": tds[6],
            "halt_time_mm_ss": tds[7],
            "boarding_stop": boarding,
            "alighting_stop": alighting,
            "arrival_time": tds[10],
            "departure_time": tds[11],
        })
    return rows

def parse_services_table(html_text):
    m = re.search(r'<tbody id="datatable-avl-bus-services_data"[^>]*>(.*?)</tbody>', html_text, re.S)
    if not m:
        return []
    services = []
    for tr in re.findall(r'<tr data-ri="(\d+)" data-rk="([^"]*)"[^>]*>(.*?)</tr>', m.group(1), re.S):
        ri, rk, body = tr
        tds = re.findall(r"<td[^>]*>(.*?)</td>", body, re.S)
        if len(tds) < 15:
            continue
        btn_m = re.search(r'id="(datatable-avl-bus-services:\d+:j_idt\d+)"', tds[0])
        btn_id = btn_m.group(1) if btn_m else f"datatable-avl-bus-services:{ri}:j_idt210"
        service_no = clean_text(tds[0]) or rk
        bus_type = clean_text(tds[1])
        fare_txt = clean_text(tds[2]).replace("₹", "").replace(",", "").strip()
        fare_m = re.search(r"\d+(?:\.\d+)?", fare_txt)
        fare = float(fare_m.group(0)) if fare_m else None
        route_name = clean_text(tds[10])
        starting_point = clean_text(tds[11])
        timing = clean_text(tds[12])
        ending_point = clean_text(tds[13])
        duration = clean_text(tds[14]).replace("HRS", "").strip()
        dep_t, arr_t = None, None
        tm = re.search(r"(\d{2}:\d{2})\s*-\s*(\d{2}:\d{2})", timing)
        if tm:
            dep_t, arr_t = tm.group(1), tm.group(2)
        services.append({
            "row_index": int(ri),
            "btn_id": btn_id,
            "service_no": service_no,
            "bus_type": bus_type,
            "fare_inr": fare,
            "route_name": route_name,
            "starting_point": starting_point,
            "ending_point": ending_point,
            "departure_time": dep_t,
            "arrival_time": arr_t,
            "duration_raw": duration,
        })
    return services

def main():
    by_exact, by_id = load_stops()
    od_pairs, _ = build_od_pairs(by_exact, by_id)
    print(f"Prepared {len(od_pairs)} O-D pairs for reservation + routeDetail harvesting.")

    s = requests.Session()
    s.headers.update({"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36"})

    def init_home():
        r = s.get("https://npublic.msrtcors.com/reservation-home?faces-redirect=true&deviceType=browser", timeout=25)
        form_m = re.search(r'<form id="search"(.*?)</form>', r.text, re.S)
        vs = re.search(r'name="javax\.faces\.ViewState"[^>]*value="([^"]+)"', form_m.group(1)).group(1)
        return vs

    vs = init_home()
    done_svcs = 0
    done_routes = 0

    for idx, (from_id, to_id, label_a, label_b) in enumerate(od_pairs):
        out_path = f"{SEARCH_DIR}/{from_id}_{to_id}.json"
        if os.path.exists(out_path):
            continue
        from_lbl = by_id[from_id]["portal_label"]
        to_lbl = by_id[to_id]["portal_label"]
        try:
            resp = s.post(
                "https://npublic.msrtcors.com/reservation-home?deviceType=browser",
                data={
                    "search": "search",
                    "search:fromStopPojo_input": from_lbl,
                    "search:fromStopPojo_hinput": from_id,
                    "search:toStopPojo_input": to_lbl,
                    "search:toStopPojo_hinput": to_id,
                    "search:popup2_input": TRAVEL_DATE,
                    "search:j_idt174": "",
                    "javax.faces.ViewState": vs,
                },
                timeout=25,
                allow_redirects=True,
            )
            if "ViewExpiredException" in resp.text or "reservation-home" in resp.url and "datatable-avl-bus-services" not in resp.text and "not available" not in resp.text.lower():
                vs = init_home()
                resp = s.post(
                    "https://npublic.msrtcors.com/reservation-home?deviceType=browser",
                    data={
                        "search": "search",
                        "search:fromStopPojo_input": from_lbl,
                        "search:fromStopPojo_hinput": from_id,
                        "search:toStopPojo_input": to_lbl,
                        "search:toStopPojo_hinput": to_id,
                        "search:popup2_input": TRAVEL_DATE,
                        "search:j_idt174": "",
                        "javax.faces.ViewState": vs,
                    },
                    timeout=25,
                    allow_redirects=True,
                )

            services = parse_services_table(resp.text)
            route_details = {}
            if services:
                vs_m = re.search(r'name="javax\.faces\.ViewState"[^>]*value="([^"]+)"', resp.text)
                vs2 = vs_m.group(1) if vs_m else ""
                # Pick one representative row per distinct (route_name, starting_point, ending_point) up to 8 per O-D
                picked_keys = set()
                for svc in services:
                    vkey = (svc["route_name"], svc["starting_point"], svc["ending_point"])
                    if vkey in picked_keys:
                        continue
                    if len(picked_keys) >= 8:
                        break
                    picked_keys.add(vkey)
                    if vs2:
                        seq = fetch_route_detail(s, resp.url, vs2, svc["row_index"], svc["btn_id"])
                        route_details[svc["service_no"]] = {
                            "route_name": svc["route_name"],
                            "bus_type": svc["bus_type"],
                            "starting_point": svc["starting_point"],
                            "ending_point": svc["ending_point"],
                            "stops": seq,
                        }
                        if seq:
                            done_routes += 1
                        time.sleep(0.1)

            # Refresh home ViewState periodically / for next search
            vs = init_home()

            record = {
                "from_id": from_id,
                "to_id": to_id,
                "from_key": label_a,
                "to_key": label_b,
                "from_label": from_lbl,
                "to_label": to_lbl,
                "travel_date": TRAVEL_DATE,
                "accessed_date": "2026-12-02",
                "services_count": len(services),
                "services": services,
                "route_details": route_details,
                "no_services_message": ("not available" in resp.text.lower() and len(services) == 0),
            }
            with open(out_path, "w", encoding="utf-8") as f:
                json.dump(record, f, indent=2, ensure_ascii=False)
            done_svcs += len(services)
            if (idx + 1) % 20 == 0 or len(services) > 0:
                print(f"[{idx+1}/{len(od_pairs)}] {label_a} -> {label_b}: {len(services)} svcs, {len(route_details)} route sequences (cum svcs={done_svcs}, seqs={done_routes})")
            time.sleep(0.1)
        except Exception as e:
            print(f"[{idx+1}/{len(od_pairs)}] ERROR {label_a} -> {label_b}: {e}")
            try:
                vs = init_home()
            except Exception:
                pass

    print(f"Finished harvesting! Cumulative new services={done_svcs}, route sequences={done_routes}")

if __name__ == "__main__":
    main()
