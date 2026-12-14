import json
import os
import re
import time
import html as htmllib
import requests

BASE = "/run/media/lordsk/DriveX/Smart MSRTC/Data Collection/msrtc-maharashtra-dataset"
RAW_OFF = f"{BASE}/raw/official_msrtc"
RAW_SUP = f"{BASE}/raw/supplementary"

DEVANAGARI_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")

def clean_text(s):
    s = re.sub(r"<[^>]+>", " ", s)
    s = htmllib.unescape(s)
    s = s.replace("\xa0", " ").replace("\ufeff", "")
    return re.sub(r"\s+", " ", s).strip()

def norm_digits(s):
    return s.translate(DEVANAGARI_DIGITS) if s else s

# 1. Parse bus_stands_depots_full.html
def parse_bus_stands_depots():
    txt = open(f"{RAW_OFF}/bus_stands_depots_full.html", encoding="utf-8", errors="ignore").read()
    # Map option values
    opts = [(v, clean_text(lbl)) for v, lbl in re.findall(r'<option[^>]*value="(id\d+)"[^>]*>(.*?)</option>', txt, re.S)]
    # Parse each table in bus_stands_depots_tables.json (which came from bus_stands_depots_full.html)
    tables = json.load(open(f"{RAW_OFF}/bus_stands_depots_tables.json", encoding="utf-8"))
    div_names = [
        "Mumbai", "Palghar", "Raigad", "Ratnagiri", "Sindhudurg", "Thane",
        "Pune", "Kolhapur", "Solapur", "Satara", "Sangli",
        "Ahilyanagar", "Dhule", "Jalgaon", "Nashik",
        "Chhatrapati Sambhajinagar", "Dharashiv", "Beed", "Parbhani", "Nanded", "Jalna", "Latur",
        "Amravati", "Yavatmal", "Akola", "Buldhana",
        "Nagpur", "Wardha", "Chandrapur", "Bhandara"
    ]
    records = []
    for idx, tbl in enumerate(tables):
        div = div_names[idx] if idx < len(div_names) else f"Division_{idx}"
        rows = tbl["rows"]
        # Table 25 in bus_stands_depots_tables.json is actually the depot managers table accidentally embedded inside Buldhana or similar; handle generically
        section = "unknown"
        for row in rows:
            joined = " ".join(row).lower()
            if any(k in joined for k in ["bus station / traffic control", "बस स्थानक", "वाहतूक नियंत्रण"]):
                section = "bus_station"
                continue
            if any(k in joined for k in ["bus agar", "bus depot", "बस आगार", "बस आगारे"]):
                section = "depot"
                continue
            if any(k in joined for k in ["std number", "telephone number", "एस.टी.डी.", "अधिका-याचे नाव", "bus station / traffic control center name", "bus depot name"]):
                continue
            if len(row) >= 6 and ("बुलढाणा" in row[1] or row[0].strip().translate(DEVANAGARI_DIGITS).isdigit()):
                # Depot manager table row
                name = clean_text(row[2])
                phone = norm_digits(clean_text(row[5]))
                mobile = norm_digits(clean_text(row[4]))
                if name:
                    records.append({"division": div, "kind": "depot", "name": name, "std": "", "phone": phone, "mobile": mobile, "source_table": idx})
                continue
            if len(row) >= 2:
                name = clean_text(row[0]).strip("|").strip()
                std = norm_digits(clean_text(row[1])).strip("|").strip()
                phone = norm_digits(clean_text(row[2])).strip("|").strip() if len(row) > 2 else ""
                if not name and not phone:
                    continue
                if name or phone:
                    records.append({"division": div, "kind": section, "name": name, "std": std, "phone": phone, "mobile": "", "source_table": idx})
    with open(f"{RAW_OFF}/parsed_bus_stands_depots.json", "w", encoding="utf-8") as f:
        json.dump(records, f, indent=2, ensure_ascii=False)
    print(f"Parsed bus_stands_depots: {len(records)} rows across {len(tables)} division tables")
    return records

# 2. Parse bus_stands_depo_managers.html (Bus_Stands_Depo.aspx)
def parse_depot_managers():
    txt = open(f"{RAW_OFF}/bus_stands_depo_managers.html", encoding="utf-8", errors="ignore").read()
    trs = re.findall(r"<tr[^>]*>(.*?)</tr>", txt, re.S | re.I)
    records = []
    cur_div = ""
    for tr in trs:
        tds = [clean_text(td) for td in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", tr, re.S | re.I)]
        if len(tds) >= 6 and tds[0] not in ("अ. क्रं", "आगार व्यवस्थापक पदावर कार्यरत असलेल्या अधिकाऱ्यांची माहिती"):
            sr, div, depot, officer, mobile, phone = [tds[i] for i in range(6)]
            if div:
                cur_div = div
            if depot:
                records.append({
                    "sr_no": norm_digits(sr),
                    "division_mr": cur_div,
                    "depot_name_mr": depot,
                    "officer": officer,
                    "mobile": norm_digits(mobile),
                    "phone": norm_digits(phone),
                })
    with open(f"{RAW_OFF}/parsed_depot_managers.json", "w", encoding="utf-8") as f:
        json.dump(records, f, indent=2, ensure_ascii=False)
    print(f"Parsed Bus_Stands_Depo.aspx: {len(records)} depot/control rows")
    return records

# 3. Parse shivshahi_services.html and shivneri_services.html
def parse_ac_services(filename, category, outname):
    txt = open(f"{RAW_OFF}/{filename}", encoding="utf-8", errors="ignore").read()
    trs = re.findall(r"<tr[^>]*>(.*?)</tr>", txt, re.S | re.I)
    records = []
    cur_div = ""
    for tr in trs:
        tds = [clean_text(td) for td in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", tr, re.S | re.I)]
        if not tds:
            continue
        joined = " ".join(tds)
        if "विभाग" in joined and "मार्ग" in joined:
            continue
        if "शिवनेरी/ई-शिवनेरी" in joined:
            continue
        # Handle 3 cols [div, route, trips] or 2 cols [route, trips]
        if len(tds) >= 3 and tds[0] and not ("ते" in tds[0] or "-" in tds[0]):
            cur_div = tds[0]
            route_mr = tds[1]
            trips = norm_digits(tds[2])
        elif len(tds) >= 3 and not tds[0]:
            route_mr = tds[1]
            trips = norm_digits(tds[2])
        elif len(tds) >= 2:
            # Check if tds[0] is actually route
            if len(tds) == 3 and ("ते" in tds[0] or "-" in tds[0]):
                route_mr = tds[0]
                trips = norm_digits(tds[1])
            elif len(tds) == 2:
                route_mr = tds[0]
                trips = norm_digits(tds[1])
            else:
                cur_div = tds[0]
                route_mr = tds[1]
                trips = norm_digits(tds[2]) if len(tds) > 2 else ""
        else:
            continue
        if route_mr and route_mr not in ("मार्ग", ""):
            records.append({
                "division_mr": cur_div,
                "route_mr": route_mr,
                "daily_trips": trips,
                "category": category,
            })
    with open(f"{RAW_OFF}/{outname}", "w", encoding="utf-8") as f:
        json.dump(records, f, indent=2, ensure_ascii=False)
    print(f"Parsed {filename}: {len(records)} {category} routes")
    return records

# 4. Parse shivrajsinh_routes.html
def parse_shivrajsinh():
    txt = open(f"{RAW_SUP}/shivrajsinh_routes.html", encoding="utf-8", errors="ignore").read()
    links = sorted(set(re.findall(r'href="(/routes/[^"]+)"', txt)))
    routes = []
    for l in links:
        slug = l.replace("/routes/", "").replace("-bus-time-table", "")
        if "-to-" in slug:
            orig, dest = slug.split("-to-", 1)
            routes.append({
                "url": f"https://msrtc.shivrajsinh.in{l}",
                "slug": slug,
                "origin_slug": orig.replace("-", " ").title(),
                "destination_slug": dest.replace("-", " ").title(),
            })
    with open(f"{RAW_SUP}/parsed_shivrajsinh_routes.json", "w", encoding="utf-8") as f:
        json.dump(routes, f, indent=2, ensure_ascii=False)
    print(f"Parsed shivrajsinh_routes.html: {len(routes)} third-party route links")
    return routes

# 5. Harvest npublic.msrtcors.com stops via autocomplete across all 36 districts + depots + neighbors
def harvest_npublic_stops(bsd_records):
    out_file = f"{RAW_OFF}/npublic_autocomplete_stops.json"
    s = requests.Session()
    s.headers.update({"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36"})
    r = s.get("https://npublic.msrtcors.com/reservation-home?faces-redirect=true&deviceType=browser", timeout=25)
    form_m = re.search(r'<form id="search"(.*?)</form>', r.text, re.S)
    vs = re.search(r'name="javax\.faces\.ViewState"[^>]*value="([^"]+)"', form_m.group(1)).group(1)

    # Also capture popular routes from homepage
    pop_links = re.findall(r'id="(form:j_idt193:\d+:j_idt195)"[^>]*>(.*?)</a>', r.text, re.S)
    pop_routes = []
    for cid, body in pop_links:
        txt = clean_text(body)
        if txt:
            pop_routes.append({"component_id": cid, "label": txt})
    with open(f"{RAW_OFF}/npublic_popular_routes.json", "w", encoding="utf-8") as f:
        json.dump(pop_routes, f, indent=2, ensure_ascii=False)
    print(f"Captured {len(pop_routes)} popular routes from npublic home")

    queries = [
        # All 36 Maharashtra districts + legacy names + major towns
        "AHMEDNAGAR", "AHILYA NAGAR", "SANGAMNER", "SHIRDI", "KOPARGAON", "SHRIRAMPUR", "RAHURI", "NEVASA", "SHEVGAON", "PATHARDI", "JAMKHED", "KARJAT", "SHRIGONDA", "PARNER", "AKOLE",
        "AKOLA", "AKOT", "TELHARA", "BALAPUR", "PATUR", "MURTIZAPUR", "BARSHITAKLI",
        "AMRAVATI", "ACHALPUR", "PARATWADA", "MORSHI", "WARUD", "CHANDUR", "DARYAPUR", "ANJANGAON", "DHARNI", "CHIKHALDARA",
        "BEED", "GEORAI", "MAJALGAON", "PARLI", "AMBEJOGAI", "KAIJ", "ASHTI", "PATODA", "SHIRUR KASAR", "DHARUR",
        "BHANDARA", "TUMSAR", "SAKOLI", "LAKHANI", "PAUNI", "MOHADI", "LAKHANDUR",
        "BULDHANA", "CHIKHLI", "KHAMGAON", "SHEGAON", "MALKAPUR", "MEHKAR", "JALGAON JAMOD", "LONAR", "DEULGAON RAJA", "SINDKHED RAJA", "NANDURA",
        "CHANDRAPUR", "BALLARPUR", "WARORA", "BHADRAWATI", "BRAMHAPURI", "MUL", "CHIMUR", "RAJURA", "NAGBHID", "SINDEWAHI", "GADCHANDUR",
        "SAMBHAJINAGAR", "CHATRAPATI SAMBHAJI", "PAITHAN", "SILLOD", "KANNAD", "VAIJAPUR", "GANGAPUR", "SOYGAON", "KHULTABAD", "PHULAMBRI",
        "DHARASHIV", "TULJAPUR", "UMERGA", "KALLAMB", "PARANDA", "BHOOM", "LOHARA", "WASHI",
        "DHULE", "SHIRPUR", "SINDKHEDA", "SAKRI", "DONDAICHA",
        "GADCHIROLI", "AHERI", "ARMORI", "DESAIGANJ", "CHAMORSHI", "KURKHEDA", "ETAPALLI", "SIRONCHA",
        "GONDIA", "TIRODA", "AMGAON", "DEORI", "ARJUNI MORGAON", "SADAK ARJUNI", "GOREGAON", "SALEKASA",
        "HINGOLI", "BASMAT", "KALAMNURI", "AUNDHA", "SENGAON",
        "JALGAON", "BHUSAWAL", "CHALISGAON", "AMALNER", "CHOPDA", "PACHORA", "JAMNER", "RAVER", "YAWAL", "PAROLA", "ERANDOL", "MUKTAINAGAR", "BODWAD",
        "JALNA", "PARTUR", "AMBAD", "BHOKARDAN", "GHANSAWANGI", "JAFRABAD", "MANTHA", "BADNAPUR",
        "KOLHAPUR", "ICHALKARANJI", "KAGAL", "GADHINGLAJ", "JAYSINGPUR", "RADHANAGARI", "MALKAPUR KOLHAPUR", "GARGOTI", "AJARA", "CHANDGAD", "PANHALA", "KURUNDWAD",
        "LATUR", "UDGIR", "AHMEDPUR", "NILANGA", "AUSA", "CHAKUR", "RENAPUR",
        "MUMBAI", "DADAR", "PAREL", "KURLA", "BORIVALI", "ANDHERI", "BANDRA", "CHEMBUR", "SION", "MULUND", "GHATKOPAR", "VIKHROLI", "DAHISAR",
        "NAGPUR", "KAMPTEE", "KATOL", "NARKHED", "SAVNER", "RAMTEK", "UMRED", "HINGNA", "KUHI", "MAUDA", "BHIWAPUR", "KALMESHWAR",
        "NANDED", "KINWAT", "BHOKAR", "HADGAON", "DEGLUR", "KANDHAR", "MUKHED", "BILOLI", "LOHA", "MAHUR", "DHARMABAD",
        "NANDURBAR", "SHAHADA", "TALODA", "NAVAPUR", "AKKALKUWA", "DHADGAON",
        "NASHIK", "MALEGAON", "MANMAD", "SINNAR", "NIPHAD", "YEOLA", "SATANA", "KALWAN", "IGATPURI", "TRIMBAKESHWAR", "PETH", "SURGANA", "CHANDWAD", "NANDGAON", "LASALGAON",
        "PALGHAR", "VASAI", "VIRAR", "NALASOPARA", "DAHANU", "BOISAR", "JAWHAR", "WADA", "VIKRAMGAD", "MOKHADA", "TALASARI", "ARNALLA", "SAFWALE",
        "PARBHANI", "JINTUR", "SAILU", "GANGAKHED", "PATHRI", "PURNA", "MANWATH", "SONPETH", "PALAM",
        "PUNE", "SWARGATE", "SHIVAJINAGAR", "WAKADEWADI", "CHINCHWAD", "PIMPRI", "BARAMATI", "JUNNAR", "MANCHAR", "NARAYANGAON", "RAJGURUNAGAR", "SHIRUR", "DAUND", "INDAPUR", "BHOR", "SASWAD", "TALEGAON", "LONAVALA", "CHAKAN", "ALEPHATA", "BHIMASHANKAR", "LAVASA", "JEJURI", "NIRA",
        "RAIGAD", "ALIBAG", "PANVEL", "PEN", "ROHA", "MAHAD", "MANGAON", "MURUD", "KARJAT RAIGAD", "KHOPOLI", "URAN", "SHIRWARDHAN", "MHASLA", "PALI", "POLADPUR",
        "RATNAGIRI", "CHIPLUN", "KHED", "DAPOLI", "GUHAGAR", "SANGAMESHWAR", "LANJA", "RAJAPUR", "MANDANGAD", "DEVRUKH", "GANPATIPULE",
        "SANGLI", "MIRAJ", "ISLAMPUR", "VITA", "TASGAON", "JAT", "KAVATHE MAHANKAL", "ATPADI", "PALUS", "SHIRALA", "ASHTA",
        "SATARA", "KARAD", "WAI", "MAHABALESHWAR", "PANCHGANI", "PHALTAN", "KOREGAON", "PATAN", "DAHIWADI", "VADUJ", "MEDHA", "SHIRWAL", "KHANDALA", "LONAND",
        "SINDHUDURG", "KUDAL", "SAWANTWADI", "MALVAN", "KANKAVLI", "VENGURLA", "DEVGAD", "VIJAYDURG", "DODAMARG", "VAIBHAVWADI", "OROS",
        "SOLAPUR", "PANDHARPUR", "BARSHI", "AKKALKOT", "SANGOLA", "MANGALWEDHA", "KARMALA", "MADHA", "KURDUWADI", "MOHOL", "MALSHIRAS", "AKLUJ",
        "THANE", "KALYAN", "BHIWANDI", "ULHASNAGAR", "AMBARNATH", "BADLAPUR", "SHAHAPUR", "MURBAD", "VASHI", "NERUL", "BELAPUR", "KHARGHAR", "KALAMBOLI", "MIRA", "BHAYANDAR",
        "WARDHA", "HINGANGHAT", "ARVI", "PULGAON", "DEOLI", "SAMUDRAPUR", "KARANJA WARDHA",
        "WASHIM", "KARANJA", "MANGRULPIR", "RISOD", "MALEGAON WASHIM", "MANORA",
        "YAVATMAL", "PUSAD", "WANI", "DIGRAS", "DARWHA", "UMARKHED", "PANDHARKAWADA", "ARNI", "RALÉGAON", "RALEGAON", "NER", "GHATANJI", "MAREGAON",
        # Neighboring states served by MSRTC
        "PANAJI", "MAPUSA", "MARGAO", "PONDA", "VASCO",
        "BELGAUM", "BELAGAVI", "BIJAPUR", "VIJAYAPURA", "HUBLI", "DHARWAD", "GULBARGA", "KALABURAGI", "BIDAR", "BENGALURU", "BANGALORE", "NIPANI", "SANKESHWAR", "CHIKODI", "ATHANI", "SOLAPUR", "INDI", "KARWAR",
        "SURAT", "VADODARA", "AHMEDABAD", "VAPI", "VALSAD", "NAVSARI", "BHARUCH", "ANKLESHWAR", "SAPUTARA", "SONGADH", "BARDOLI", "DAMAN", "SILVASSA",
        "INDORE", "BHOPAL", "BURHANPUR", "KHANDWA", "KHARGONE", "SENDHWA", "BETUL", "CHHINDWARA", "SEONI", "BALAGHAT", "PANDHURNA", "MULTAI", "OMKARESHWAR", "UJJAIN",
        "HYDERABAD", "NIZAMABAD", "ADILABAD", "NIRMAL", "BHINSA", "BHAINSA", "KARIMNAGAR", "WARANGAL", "ZAHEERABAD", "BODHAN", "KAMAREDDY",
        "RAIPUR", "RAJNANDGAON", "DONGARGARH", "JAGDALPUR",
    ]
    # Add English names from Bus-Stands-Depots tables 0..10
    for rec in bsd_records:
        nm = rec.get("name", "")
        if nm and all(ord(c) < 128 for c in nm):
            tok = re.sub(r"\(.*?\)", "", nm).replace("Agar", "").replace("Bus station", "").replace("Bus Stand", "").replace("Depot", "").strip()
            if len(tok) >= 3:
                queries.append(tok.upper())

    seen_q = set()
    uniq_queries = []
    for q in queries:
        qn = re.sub(r"\s+", " ", q.strip().upper())
        if len(qn) >= 3 and qn not in seen_q:
            seen_q.add(qn)
            uniq_queries.append(qn)

    stops_by_id = {}
    if os.path.exists(out_file):
        existing = json.load(open(out_file, encoding="utf-8"))
        for item in existing.get("stops", []):
            stops_by_id[item["portal_stop_id"]] = item

    print(f"Querying npublic autocomplete for {len(uniq_queries)} unique keywords...")
    queried_count = 0
    for idx, q in enumerate(uniq_queries):
        try:
            resp = s.post(
                "https://npublic.msrtcors.com/reservation-home?deviceType=browser",
                data={
                    "javax.faces.partial.ajax": "true",
                    "javax.faces.source": "search:fromStopPojo",
                    "javax.faces.partial.execute": "search:fromStopPojo",
                    "javax.faces.partial.render": "search:fromStopPojo",
                    "search": "search",
                    "search:fromStopPojo_query": q,
                    "javax.faces.ViewState": vs,
                },
                headers={"Faces-Request": "partial/ajax", "X-Requested-With": "XMLHttpRequest"},
                timeout=20,
            )
            if resp.status_code != 200 or "ViewExpiredException" in resp.text:
                # Refresh session & ViewState
                r = s.get("https://npublic.msrtcors.com/reservation-home?faces-redirect=true&deviceType=browser", timeout=25)
                form_m = re.search(r'<form id="search"(.*?)</form>', r.text, re.S)
                vs = re.search(r'name="javax\.faces\.ViewState"[^>]*value="([^"]+)"', form_m.group(1)).group(1)
                resp = s.post(
                    "https://npublic.msrtcors.com/reservation-home?deviceType=browser",
                    data={
                        "javax.faces.partial.ajax": "true",
                        "javax.faces.source": "search:fromStopPojo",
                        "javax.faces.partial.execute": "search:fromStopPojo",
                        "javax.faces.partial.render": "search:fromStopPojo",
                        "search": "search",
                        "search:fromStopPojo_query": q,
                        "javax.faces.ViewState": vs,
                    },
                    headers={"Faces-Request": "partial/ajax", "X-Requested-With": "XMLHttpRequest"},
                    timeout=20,
                )
            items = re.findall(r'data-item-value="([^"]+)"\s+data-item-label="([^"]+)"', resp.text)
            for val, lbl in items:
                lbl_clean = re.sub(r"\s+", " ", htmllib.unescape(lbl)).strip()
                if val not in stops_by_id:
                    stops_by_id[val] = {
                        "portal_stop_id": val,
                        "portal_label": lbl_clean,
                        "matched_queries": [q],
                    }
                else:
                    if q not in stops_by_id[val]["matched_queries"]:
                        stops_by_id[val]["matched_queries"].append(q)
            queried_count += 1
            if (idx + 1) % 50 == 0:
                print(f"  [{idx+1}/{len(uniq_queries)}] unique portal stops so far: {len(stops_by_id)}")
            time.sleep(0.08)
        except Exception as e:
            print(f"  Warn query {q}: {e}")

    payload = {
        "accessed_date": "2026-12-02",
        "source_url": "https://npublic.msrtcors.com/reservation-home?faces-redirect=true&deviceType=browser",
        "total_queries": queried_count,
        "total_unique_stops": len(stops_by_id),
        "stops": sorted(stops_by_id.values(), key=lambda x: int(x["portal_stop_id"]) if x["portal_stop_id"].isdigit() else 99999999),
    }
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)
    print(f"Saved {len(stops_by_id)} unique portal stops to {out_file}")

if __name__ == "__main__":
    bsd = parse_bus_stands_depots()
    parse_depot_managers()
    parse_ac_services("shivshahi_services.html", "SHIVSHAHI", "parsed_shivshahi_routes.json")
    parse_ac_services("shivneri_services.html", "AC-SHIVNERI", "parsed_shivneri_routes.json")
    parse_shivrajsinh()
    harvest_npublic_stops(bsd)
