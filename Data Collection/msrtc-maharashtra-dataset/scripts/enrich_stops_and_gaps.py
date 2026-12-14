import glob
import html as htmllib
import json
import os
import re
import time
import requests

BASE = "/run/media/lordsk/DriveX/Smart MSRTC/Data Collection/msrtc-maharashtra-dataset"
RAW_OFF = f"{BASE}/raw/official_msrtc"
SEARCH_DIR = f"{RAW_OFF}/npublic_searches"
TRAVEL_DATE = "03/12/2026"

def clean_text(s):
    s = re.sub(r"<script[^>]*>.*?</script>", " ", s, flags=re.S | re.I)
    s = re.sub(r"<[^>]+>", " ", s)
    s = htmllib.unescape(s)
    s = s.replace("\xa0", " ").replace("\ufeff", "")
    return re.sub(r"\s+", " ", s).strip()

def main():
    ac_path = f"{RAW_OFF}/npublic_autocomplete_stops.json"
    ac_data = json.load(open(ac_path, encoding="utf-8"))
    stops_by_id = {s["portal_stop_id"]: s for s in ac_data["stops"]}

    ac_cds, ac_ens = set(), set()
    for st in stops_by_id.values():
        parts = st["portal_label"].split("-")
        if len(parts) >= 4:
            left = parts[0].strip().split()
            if left:
                ac_cds.add(left[-1].strip().upper())
            ac_ens.add("-".join(parts[1:-2]).strip().upper())

    unmatched_names = set()
    for fp in sorted(glob.glob(f"{SEARCH_DIR}/*.json")):
        d = json.load(open(fp, encoding="utf-8"))
        for svc in d.get("services", []):
            for k in ("starting_point", "ending_point"):
                nm = svc[k].strip().upper()
                if nm and nm not in ac_ens:
                    unmatched_names.add(nm)
        for sno, rd in d.get("route_details", {}).items():
            for st in rd.get("stops", []):
                cd = st["bus_stop_cd"].strip().upper()
                nm = st["bus_stop_name"].strip().upper()
                if cd not in ac_cds and nm not in ac_ens:
                    unmatched_names.add(nm)

    extra_kws = {"KANKAVALI", "SAONER", "PAVNI", "WADSA", "DESAIGANJ", "ARMORI", "VADODARA", "BARODA", "JAWHAR", "WADA", "SHAHAPUR", "MURBAD", "KALYAN", "ULHASNAGAR", "BHIWANDI"}
    queries = sorted(unmatched_names | extra_kws)
    print(f"Enriching autocomplete with {len(queries)} unmatched/extra names...")

    s = requests.Session()
    s.headers.update({"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36"})

    def init_home():
        r = s.get("https://npublic.msrtcors.com/reservation-home?faces-redirect=true&deviceType=browser", timeout=25)
        form_m = re.search(r'<form id="search"(.*?)</form>', r.text, re.S)
        return re.search(r'name="javax\.faces\.ViewState"[^>]*value="([^"]+)"', form_m.group(1)).group(1)

    vs = init_home()
    added = 0
    for idx, q in enumerate(queries):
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
                vs = init_home()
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
                    added += 1
            if (idx + 1) % 300 == 0:
                print(f"  [{idx+1}/{len(queries)}] newly added stops: {added} (total={len(stops_by_id)})")
            time.sleep(0.03)
        except Exception as e:
            print(f"  Warn {q}: {e}")
            try:
                vs = init_home()
            except Exception:
                pass

    ac_data["total_unique_stops"] = len(stops_by_id)
    ac_data["stops"] = sorted(stops_by_id.values(), key=lambda x: int(x["portal_stop_id"]) if x["portal_stop_id"].isdigit() else 99999999)
    with open(ac_path, "w", encoding="utf-8") as f:
        json.dump(ac_data, f, indent=2, ensure_ascii=False)
    print(f"Autocomplete enrichment complete! Added {added} stops; total={len(stops_by_id)}")

    # Now harvest targeted gap O-D pairs for Palghar, Sindhudurg, Hingoli, Dharashiv, Nandurbar, Thane
    from harvest_npublic_routes import parse_services_table, fetch_route_detail
    by_exact = {}
    for st in stops_by_id.values():
        parts = st["portal_label"].split("-")
        if len(parts) >= 4:
            en = "-".join(parts[1:-2]).strip().upper()
            dist = parts[-1].strip().upper()
            by_exact.setdefault((en, dist), st)
            by_exact.setdefault((en, "*"), st)

    def get_id(en, dist=None):
        if dist and (en.upper(), dist.upper()) in by_exact:
            return by_exact[(en.upper(), dist.upper())]["portal_stop_id"]
        if (en.upper(), "*") in by_exact:
            return by_exact[(en.upper(), "*")]["portal_stop_id"]
        return None

    extra_pairs = [
        (get_id("VASAI", "PALGHAR"), "8934", "VASAI", "SWARGATE"),
        ("8934", get_id("VASAI", "PALGHAR"), "SWARGATE", "VASAI"),
        (get_id("BOISAR", "PALGHAR"), "8934", "BOISAR", "SWARGATE"),
        ("8934", get_id("BOISAR", "PALGHAR"), "SWARGATE", "BOISAR"),
        (get_id("PALGHAR", "PALGHAR"), "8934", "PALGHAR", "SWARGATE"),
        (get_id("PALGHAR", "PALGHAR"), "70436", "PALGHAR", "NASHIK_CBS"),
        (get_id("KANKAVALI", "SINDHUDURG"), "5443", "KANKAVALI", "MUMBAI_CENTRAL"),
        ("5443", get_id("KANKAVALI", "SINDHUDURG"), "MUMBAI_CENTRAL", "KANKAVALI"),
        (get_id("KANKAVALI", "SINDHUDURG"), "8934", "KANKAVALI", "SWARGATE"),
        ("8934", get_id("KANKAVALI", "SINDHUDURG"), "SWARGATE", "KANKAVALI"),
        ("8663", "8934", "SAWANTWADI", "SWARGATE"),
        ("8934", "8663", "SWARGATE", "SAWANTWADI"),
        ("6237", "5443", "KUDAL", "MUMBAI_CENTRAL"),
        ("78713", "80167", "HINGOLI", "PARBHANI"),
        ("80167", "78713", "PARBHANI", "HINGOLI"),
        ("78713", "85786", "HINGOLI", "AKOLA"),
        ("85786", "78713", "AKOLA", "HINGOLI"),
        ("78713", "86380", "HINGOLI", "WASHIM"),
        ("78713", "83193", "HINGOLI", "NANDED"),
        ("83193", "78713", "NANDED", "HINGOLI"),
        ("86352", "8934", "DHARASHIV", "SWARGATE"),
        ("8934", "86352", "SWARGATE", "DHARASHIV"),
        ("86352", "48932", "DHARASHIV", "SOLAPUR"),
        ("76023", "8934", "TULJAPUR", "SWARGATE"),
        ("76023", "48932", "TULJAPUR", "SOLAPUR"),
        ("61336", "8922", "SHAHADA", "SHIVAJINAGAR"),
        ("8922", "61336", "SHIVAJINAGAR", "SHAHADA"),
        ("60272", "72946", "NANDURBAR", "SURAT"),
        ("72946", "60272", "SURAT", "NANDURBAR"),
        ("4472", "8922", "THANE_CBS", "SHIVAJINAGAR"),
        ("5427", "8934", "KURLA", "SWARGATE"),
        ("8934", "5427", "SWARGATE", "KURLA"),
        ("5312", "8888", "BORIVALI_SWD", "PUNE_RLY"),
        ("8888", "5312", "PUNE_RLY", "BORIVALI_SWD"),
    ]

    vs = init_home()
    new_svcs, new_seqs = 0, 0
    for fid, tid, la, lb in extra_pairs:
        if not fid or not tid:
            continue
        out_path = f"{SEARCH_DIR}/{fid}_{tid}.json"
        if os.path.exists(out_path):
            continue
        try:
            flbl = stops_by_id[fid]["portal_label"]
            tlbl = stops_by_id[tid]["portal_label"]
            resp = s.post(
                "https://npublic.msrtcors.com/reservation-home?deviceType=browser",
                data={
                    "search": "search",
                    "search:fromStopPojo_input": flbl,
                    "search:fromStopPojo_hinput": fid,
                    "search:toStopPojo_input": tlbl,
                    "search:toStopPojo_hinput": tid,
                    "search:popup2_input": TRAVEL_DATE,
                    "search:j_idt174": "",
                    "javax.faces.ViewState": vs,
                },
                timeout=25, allow_redirects=True,
            )
            services = parse_services_table(resp.text)
            route_details = {}
            if services:
                vs_m = re.search(r'name="javax\.faces\.ViewState"[^>]*value="([^"]+)"', resp.text)
                vs2 = vs_m.group(1) if vs_m else ""
                picked = set()
                for svc in services:
                    vk = (svc["route_name"], svc["starting_point"], svc["ending_point"])
                    if vk in picked or len(picked) >= 8:
                        continue
                    picked.add(vk)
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
                            new_seqs += 1
                        time.sleep(0.08)
            vs = init_home()
            rec = {
                "from_id": fid, "to_id": tid, "from_key": la, "to_key": lb,
                "from_label": flbl, "to_label": tlbl, "travel_date": TRAVEL_DATE,
                "accessed_date": "2026-12-02", "services_count": len(services),
                "services": services, "route_details": route_details,
                "no_services_message": ("not available" in resp.text.lower() and len(services) == 0),
            }
            with open(out_path, "w", encoding="utf-8") as f:
                json.dump(rec, f, indent=2, ensure_ascii=False)
            new_svcs += len(services)
            print(f"  Gap {la} -> {lb}: {len(services)} svcs, {sum(1 for r in route_details.values() if r['stops'])} seqs")
        except Exception as e:
            print(f"  Gap err {la} -> {lb}: {e}")
            vs = init_home()

    print(f"Gap harvest done: +{new_svcs} svcs, +{new_seqs} complete sequences")

if __name__ == "__main__":
    main()
