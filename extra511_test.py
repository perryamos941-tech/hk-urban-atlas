"""Offline tests for D and E. No access to live services needed."""
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import parse_qs, urlparse
import json
import extra511 as module


DAY = "2026-12-17"


def fixture(key):
    if key == "slope":
        fields = dict(LPMWORKS_SLOPE_NUM="10NE-B/C  314",
                      LPMWORKS_LOCATION="Tsing Yi", LPMWORKS_C_LOCATION="青衣",
                      LPMWORKS_D_CBOARD="葵青區", LPMWORKS_CONTRACT="GE/2025/10",
                      LPMWORKS_DATE_START_C="2025年第三季", LPMWORKS_DATE_COMP_C="2029年第二季")
        geom = dict(type="Polygon", coordinates=[[
            [114.12,22.32],[114.121,22.32],[114.121,22.321],[114.12,22.32]]])
    else:
        fields = dict(NAME_TC="地段第12號", ADDRESS_TC="測試路", SEARCH01_TC="北區",
                      NSEARCH01_TC="2026年9月23日")
        if key == "lease":
            fields.update(NSEARCH02_TC="住宅", NSEARCH03_TC="免地價", NSEARCH04_TC="2026年10月8日")
        else:
            fields.update(NSEARCH02_TC="0.1132", NSEARCH03_TC="住宅", NSEARCH04_TC="免地價",
                          NSEARCH05_TC="2026年10月8日")
        geom = dict(type="Point", coordinates=[114.12,22.31])
    return dict(properties=dict(fields, OBJECTID=1, secret="PRIVATE_CANARY"), geometry=geom)


def reject(fn):
    try:
        fn()
    except (ValueError, TypeError, KeyError):
        return
    raise AssertionError("unsafe input accepted")


def transfer(key, fault=""):
    """Force a second page and exercise transfer-limit, schema and ID checks."""
    def get(url):
        query = parse_qs(urlparse(url).query)
        if "where" not in query:
            fields = [{"name": name, "alias": alias, "type": "esriFieldTypeString"}
                      for name, alias in module.FIELDS[key].items()]
            fields.append({"name":"OBJECTID", "type":"esriFieldTypeOID"})
            if fault == "alias":
                fields[0]["alias"] = "drift"
            kind = "esriGeometryPolygon" if key == "slope" else "esriGeometryPoint"
            return dict(fields=fields, geometryType=kind, maxRecordCount=1)
        if "returnIdsOnly" in query:
            return {"objectIds": [4, 9]}
        if "returnCountOnly" in query:
            return {"count": 1 if fault == "count" else 2}
        assert "*" not in query["outFields"][0] and query["outSR"] == ["4326"]
        oid = int(query["objectIds"][0])
        return dict(features=[dict(properties=dict(OBJECTID=4 if fault == "object" else oid))],
                    exceededTransferLimit=fault == "overflow")
    return module.fetch(key, get)


def test():
    for key in module.SOURCES:
        assert len(transfer(key)) == 2
        for fault in ("alias", "object", "overflow", "count"):
            reject(lambda: transfer(key, fault))
        first = fixture(key)
        duplicate = deepcopy(first)
        duplicate["properties"]["OBJECTID"] = 900
        info, rows = module.build(key, [first, duplicate], {}, DAY)
        assert info["count"] == 2 and info["repeated"] == 1 and len({r["id"] for r in rows}) == 2
        assert module.build(key, [duplicate, first], {}, DAY) == (info, rows)
        reject(lambda: module.build(key, [first, first], {}, DAY))
        assert "PRIVATE_CANARY" not in module.encode(rows).decode()
        if key == "slope":
            assert rows[0]["start"] == "2025年第三季" and rows[0]["period"] == "2029年第二季"
            assert rows[0]["contract"] == "GE/2025/10"
            duplicate["properties"]["LPMWORKS_SLOPE_NUM"] = "10NE-B/C 315"
            info, both = module.build(key, [first, duplicate], {}, DAY)
            assert info["contracts"] == 1 and len(both) == 2
            duplicate["properties"]["LPMWORKS_DATE_COMP_C"] = "2024年第一季"
            reject(lambda: module.normalize(key, duplicate, DAY))
        else:
            assert rows[0]["day"] == "2026-09-23" and rows[0]["registered"] == "2026-10-08"
            assert rows[0]["use"] == "住宅"
            duplicate["properties"]["NSEARCH01_TC"] = "2026年9月20日"
            assert len(module.build(key, [first, duplicate], {}, DAY)[1]) == 2
            duplicate["properties"]["NSEARCH01_TC"] = "2027年1月1日"
            reject(lambda: module.normalize(key, duplicate, DAY))
            duplicate["properties"]["NSEARCH01_TC"] = "2026年2月31日"
            reject(lambda: module.normalize(key, duplicate, DAY))
            duplicate = deepcopy(first)
            duplicate["properties"]["ADDRESS_TC"] = "PRIVATE_CANARY"
            reject(lambda: module.normalize(key, duplicate, DAY))
            registration = "NSEARCH04_TC" if key == "lease" else "NSEARCH05_TC"
            duplicate = deepcopy(first)
            for bad in ("2026件10月6日", "2026年9月20日"):
                duplicate["properties"][registration] = bad
                flagged = module.normalize(key, duplicate, DAY)
                assert flagged["registrationNote"] == bad and not flagged["registered"]
            duplicate["properties"][registration] = "N/A"
            missing = module.normalize(key, duplicate, DAY)
            assert not missing["registered"] and "registrationNote" not in missing
        for bad in ([0, 0], [114, 120], [114, float("nan")], [22.45, 114.13]):
            invalid = deepcopy(first)
            if key == "slope":
                invalid["geometry"]["coordinates"][0][1] = bad
            else:
                invalid["geometry"]["coordinates"] = bad
            reject(lambda: module.build(key, [invalid], {}, DAY))
        reject(lambda: module.build(key, [first], {"count": 100}, DAY))
        reject(lambda: module.build(key, [], {}, DAY))

    with TemporaryDirectory() as tmp, redirect_stdout(StringIO()):
        db = Path(tmp) / "extra511.json"
        ok = lambda k: [fixture(k)]
        broken = lambda k: [] if k == "lease" else ok(k)
        reject(lambda: module.sync(db, broken, DAY))
        assert not db.exists()
        old = module.sync(db, ok, DAY)
        assert old == json.loads(db.read_bytes())
        reject(lambda: module.validate(dict(old, credit="")))
        reject(lambda: module.sync(db, broken, "2026-12-18", strict=True))
        assert old == json.loads(db.read_bytes())
        new = module.sync(db, broken, "2026-12-18")
        assert new["sources"]["lease"]["ok"] == DAY
        assert new["sources"]["lease"]["checked"] == "2026-12-18"
        assert new["sources"]["lease"]["status"] == "fallback"
        assert new["sources"]["exchange"]["ok"] == "2026-12-18"
        assert new["rows"] == old["rows"]
        reject(lambda: module.sync(db, ok, DAY))
        new["rows"][0]["address"] = "modified"
        reject(lambda: module.validate(new))
        recovered = module.sync(db, ok, "2026-12-19")
        assert all(t["status"] == "ok" for t in recovered["sources"].values())
    print("PASS contract and slope transfer, dates, identity, attribution, privacy and independent recovery")
    if module.DB.is_file():
        snapshot = module.validate(json.loads(module.DB.read_bytes()))
        print("PASS persisted data", {k: v["count"] for k,v in snapshot["sources"].items()})


if __name__ == "__main__":
    test()
