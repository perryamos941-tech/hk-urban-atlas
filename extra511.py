"""Public lease, land exchange and government slope records. No parcel inference."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from shapely import set_precision
from shapely.geometry import shape, mapping
import hashlib
import json
import math
import re
import sys
import recovery513 as rec


DB = Path("extra511.json")
HK = timezone(timedelta(hours=8))
TERMS = ["https://data.gov.hk/tc/terms-and-conditions",
         "https://portal.csdi.gov.hk/csdi-webpage/doc/TNC"]
CREDIT = ("資料來源及知識產權歸屬：香港特別行政區政府、地政總署、土木工程拓展署及相關機構"
          " · DATA.GOV.HK、空間數據共享平台 CSDI。本站整理。")
SOURCES = {
    "lease": ("landsd_rcd_1637225104335_55505", "hk-landsd-openmap-lao-lmc", "已簽立契約修訂"),
    "exchange": ("landsd_rcd_1637224372675_83413", "hk-landsd-openmap-lao-lec", "已簽立換地"),
    "slope": ("cedd_rcd_1636520198665_14775", "hk-cedd-csu-cedd-slope-contracts", "政府斜坡加固工程"),
}
LAND = {"NAME_TC": "地段編號", "ADDRESS_TC": "地點", "SEARCH01_TC": "所屬區議會",
        "NSEARCH01_TC": "簽立日期"}
FIELDS = {
    "lease": {**LAND, "NSEARCH02_TC": "用途", "NSEARCH03_TC": "地價(港幣)", "NSEARCH04_TC": "註冊日期"},
    "exchange": {**LAND, "NSEARCH02_TC": "新批地段面積 (公頃)(約)", "NSEARCH03_TC": "用途",
                 "NSEARCH04_TC": "地價(港幣)", "NSEARCH05_TC": "註冊日期"},
    "slope": {k: k for k in (
        "LPMWORKS_SLOPE_NUM", "LPMWORKS_LOCATION", "LPMWORKS_C_LOCATION",
        "LPMWORKS_D_CBOARD", "LPMWORKS_CONTRACT", "LPMWORKS_DATE_START_C",
        "LPMWORKS_DATE_COMP_C")},
}


def catalogue():
    return {
        key: dict(
            provider="土木工程拓展署" if key == "slope" else "地政總署",
            url="https://data.gov.hk/tc-data/dataset/" + slug, terms=TERMS,
            scope=name + (" · 斜坡範圍及合約日期" if key == "slope" else " · 代表位置及簽立日期"),
        ) for key, (_, slug, name) in SOURCES.items()
    }


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def encode(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False,
                      separators=(",", ":"), allow_nan=False).encode()


def digest(value):
    return hashlib.sha256(encode(value)).hexdigest()


def clean(value):
    v = re.sub(r"<br\s*/?>", " ", value or "", flags=re.I)
    v = " ".join(v.split())
    require(len(v) < 1600 and not re.search(
        r"[@<>]|PRIVATE_CANARY|javascript:|https?://|(?<!\d)[25679]\d{3}[ -]?\d{4}(?!\d)", v, re.I), "text")
    return v


def point(g):
    require(g["type"] == "Point", "geometry")
    x, y = g["coordinates"]
    require(math.isfinite(x) and math.isfinite(y)
            and 113.7 < x < 114.6 and 22.1 < y < 22.62, "coordinates")
    return {"type": "Point", "coordinates": [round(x, 7), round(y, 7)]}


def polygon(geom):
    # GeoJSON never permits NaN/Infinity, even before topology checks.
    encode(geom)
    g = shape(geom)
    require(g.geom_type in ("Polygon", "MultiPolygon") and not g.is_empty, "slope geometry")
    w, s, e, n = g.bounds
    require(113.7 < w < e < 114.6 and 22.1 < s < n < 22.62, "slope bounds")
    if not g.is_valid:
        fixed = g.buffer(0)
        require(abs(fixed.area - g.area) <= g.area * .01, "slope topology")
        g = fixed
    require(g.is_valid and g.area > 0, "invalid slope")
    rounded = set_precision(g, 1e-7)
    if (not rounded.is_empty and rounded.is_valid and rounded.geom_type == g.geom_type
            and abs(rounded.area - g.area) < g.area * .001):
        g = rounded
    return json.loads(encode(mapping(g)))


def schema(key, layer):
    expected = "esriGeometryPolygon" if key == "slope" else "esriGeometryPoint"
    require(layer["geometryType"] == expected, "geometry drift")
    fields = {r["name"]: r for r in layer["fields"]}
    require(fields["OBJECTID"]["type"] == "esriFieldTypeOID", "identifier drift")
    for name, alias in FIELDS[key].items():
        require(fields[name]["alias"] == alias and fields[name]["type"] == "esriFieldTypeString",
                "field drift")


def event(v, optional=False):
    if optional and v in ("", "-", "N.A.", "N/A", "不適用"):
        return ""
    m = re.fullmatch(r"(\d{4})年(\d{1,2})月(\d{1,2})\s*日", v)
    require(m, "invalid event date")
    return date(*map(int, m.groups())).isoformat()


def quarter(v):
    m = re.fullmatch(r"(20\d{2})年第([一二三四])季", v)
    require(m, "invalid contract quarter")
    return int(m[1]), "一二三四".index(m[2])


def check_row(key, row, today):
    allowed = {"source", "title", "address", "district", "g"}
    require(row["source"] == key and row["title"] and row["address"], "incomplete location")
    if key == "slope":
        allowed.update(("contract", "start", "period"))
        require(row["contract"] and quarter(row["start"]) <= quarter(row["period"]), "contract")
        polygon(row["g"])
    else:
        allowed.update(("lot", "day", "use", "registered", "premium"))
        if key == "exchange":
            allowed.add("area")
        if "registrationNote" in row:
            allowed.add("registrationNote")
        point(row["g"])
        require(row["lot"] == row["title"] and
                date.fromisoformat(row["day"]) <= date.fromisoformat(today), "execution date")
        if row["registered"]:
            require("registrationNote" not in row and
                    date.fromisoformat(row["day"]) <= date.fromisoformat(row["registered"]) <= date.fromisoformat(today),
                    "registration date")
    if "occurrence" in row:
        require(type(row["occurrence"]) is int and row["occurrence"] > 1, "duplicate ordinal")
    require(set(row) - {"id", "occurrence"} == allowed, "unexpected columns")
    for field in allowed - {"g"}:
        require(clean(row[field]) == row[field], "invalid label")


def normalize(key, feature, today):
    values = {k: clean(feature["properties"][k]) for k in FIELDS[key]}
    if key == "slope":
        row = dict(source=key, title=values["LPMWORKS_SLOPE_NUM"],
                   address=values["LPMWORKS_C_LOCATION"] or values["LPMWORKS_LOCATION"],
                   district=values["LPMWORKS_D_CBOARD"], contract=values["LPMWORKS_CONTRACT"],
                   start=values["LPMWORKS_DATE_START_C"], period=values["LPMWORKS_DATE_COMP_C"],
                   g=polygon(feature["geometry"]))
    else:
        day = event(values["NSEARCH01_TC"])
        row = dict(source=key, title=values["NAME_TC"], lot=values["NAME_TC"],
                   address=values["ADDRESS_TC"], district=values["SEARCH01_TC"],
                   day=day,
                   use=values["NSEARCH02_TC" if key == "lease" else "NSEARCH03_TC"],
                   premium=values["NSEARCH03_TC" if key == "lease" else "NSEARCH04_TC"],
                   g=point(feature["geometry"]))
        if key == "exchange":
            row["area"] = values["NSEARCH02_TC"]
        raw = values["NSEARCH04_TC" if key == "lease" else "NSEARCH05_TC"]
        try:
            registered = event(raw, True)
            require(not registered or day <= registered <= today, "registration chronology")
            row["registered"] = registered
        except ValueError:
            # Preserve questionable registration dates verbatim outside the ISO date index.
            row.update(registered="", registrationNote=raw)
    check_row(key, row, today)
    return row


def fetch(key, get=None):
    """Avoid incomplete transfers and checksums over unrelated or private fields."""
    def read(url, stage):
        if get is not None:
            return get(url)
        result = json.loads(rec.fetch(url, key, stage, timeout=45, limit=16000000, fmt="json"))
        require(isinstance(result, dict) and "error" not in result, "service response")
        return result

    base = "https://portal.csdi.gov.hk/server/rest/services/common/" + SOURCES[key][0] + "/FeatureServer/0"
    layer = read(base + "?f=json", "metadata")
    schema(key, layer)
    query = base + "/query?where=1%3D1&"
    ids = sorted(read(query + "returnIdsOnly=true&f=json", "ids")["objectIds"])
    require(ids and all(type(i) is int for i in ids) and len(set(ids)) == len(ids), "object IDs")
    fields = ",".join(["OBJECTID", *FIELDS[key]])
    size = min(300, layer["maxRecordCount"])
    require(0 < size, "page size")
    features = []
    for offset in range(0, len(ids), size):
        page = ids[offset:offset + size]
        reply = read(query + "objectIds=" + ",".join(map(str, page)) +
                     "&outFields=" + fields + "&outSR=4326&f=geojson", "page")
        rows = reply["features"]
        require(not reply.get("exceededTransferLimit") and
                sorted(r["properties"]["OBJECTID"] for r in rows) == page, "partial page")
        features.extend(rows)
    require(read(query + "returnCountOnly=true&f=json", "count")["count"] == len(ids), "partial layer")
    require(sorted(read(query + "returnIdsOnly=true&f=json", "ids")["objectIds"]) == ids,
            "layer changed while fetching")
    return features


def source_info(key):
    return dict(catalogue()[key], name=SOURCES[key][2],
                csdi="https://portal.csdi.gov.hk/csdi-webpage/dataset/" + SOURCES[key][0])


def build(key, features, prior, today):
    """Source rows can share every visible fact, yet have distinct feature IDs."""
    records = {}
    repeats = Counter()
    require(len({f["properties"]["OBJECTID"] for f in features}) == len(features), "duplicate source ID")
    for feature in features:
        row = normalize(key, feature, today)
        fingerprint = digest(row)
        repeats[fingerprint] += 1
        occurrence = repeats[fingerprint]
        if occurrence > 1:
            row["occurrence"] = occurrence
        uid = digest(row)[:24]
        record = dict(row, id=uid)
        require(uid not in records, "collision")
        records[uid] = record
    rows = sorted(records.values(), key=lambda r: r["id"])
    require(rows and len(rows) >= .8 * prior.get("count", 0), "count drop")
    require(sum("registrationNote" in r for r in rows) <= max(1, .02 * len(rows)),
            "registration field drift")
    latest = max(row.get("day", "") for row in rows)
    require(latest >= prior.get("latest", ""), "date rollback")
    info = dict(source_info(key), count=len(rows), checked=today, ok=today, status="ok",
                latest=latest, received=len(features), repeated=len(features)-len(repeats),
                review=sum("registrationNote" in r for r in rows),
                sha256=digest(rows))
    if key == "slope":
        info["contracts"] = len({r["contract"] for r in rows if r["contract"]})
    return info, rows


def validate(db):
    require(db["credit"] == CREDIT and db["terms"] == TERMS and db["source"] == "sources52.json",
            "attribution")
    require(set(db["sources"]) == SOURCES.keys(), "missing sources")
    rows = db["rows"]
    require(len({r["id"] for r in rows}) == len(rows) and
            {r["source"] for r in rows} == SOURCES.keys(), "row identity")
    for key, info in db["sources"].items():
        require(all(info[k] == v for k, v in source_info(key).items()), "source credit")
        require(info["status"] in ("ok", "fallback") and
                date.fromisoformat(info["checked"]) >= date.fromisoformat(info["ok"]) and
                (info["status"] != "ok" or info["checked"] == info["ok"]), "source date")
        part = [row for row in rows if row["source"] == key]
        require(len(part) == info["count"] > 0 and digest(part) == info["sha256"] and
                info["received"] == len(part), "incomplete data")
        require(info["review"] == sum("registrationNote" in r for r in part)
                and info["repeated"] == sum("occurrence" in r for r in part)
                and info["latest"] == max(r.get("day", "") for r in part), "inconsistent counts")
        if key == "slope":
            require(info["contracts"] == len({r["contract"] for r in part}), "contract count")
        for r in part:
            check_row(key, r, info["ok"])
            require(r["id"] == digest({k: v for k, v in r.items() if k != "id"})[:24], "id")
    return db


def refresh(old, get, today, strict=False, only=None):
    if old:
        validate(old)
        require(all(v["checked"] <= today for v in old["sources"].values()), "clock rollback")

    def update(key):
        prior = old.get("sources", {}).get(key, {})
        if only is not None and key not in only:
            require(prior, "missing prior for unselected source")
            return prior, [r for r in old["rows"] if r["source"] == key]
        try:
            result = build(key, get(key), prior, today)
            if not prior and get is fetch:
                require(build(key, get(key), prior, today) == result, "unstable initial read")
        except Exception as exc:
            rec.note(key, exc)
            if not prior or strict:
                raise
            print("::warning::Retained verified", key, prior["ok"], type(exc).__name__)
            return dict(prior, status="fallback", checked=today), [
                r for r in old["rows"] if r["source"] == key]
        rec.note(key)
        return result

    db = dict(credit=CREDIT, source="sources52.json", terms=TERMS, sources={}, rows=[])
    with ThreadPoolExecutor(max_workers=3) as pool:
        for key, (info, part) in zip(SOURCES, pool.map(update, SOURCES)):
            if only is None or key in only:
                print(key, info["status"], info["count"], "records,", info["repeated"],
                      "repeated facts retained,", info["review"], "dates pending review, last verified", info["ok"])
            db["sources"][key] = info
            db["rows"].extend(part)
    return validate(db)


def sync(path=DB, get=fetch, today=None, strict=False, only=None):
    previous = json.loads(path.read_bytes()) if path.exists() else {}
    if only is not None and SOURCES.keys().isdisjoint(only):
        return validate(previous) if previous else previous
    today = today or datetime.now(HK).date().isoformat()
    db = refresh(previous, get, today, strict, only)
    payload = encode(db)
    require(len(payload) < 16000000, "budget")
    tmp = path.with_suffix(".tmp")
    tmp.write_bytes(payload)
    tmp.replace(path)
    return db


def pack(put):
    put("extra511", validate(json.loads(DB.read_bytes())))


if __name__ == "__main__":
    sync(strict="--strict" in sys.argv)
