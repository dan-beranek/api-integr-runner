#!/usr/bin/env python3
"""Read-only ORKG predicate/class discovery for edited volumes and book chapters."""
from __future__ import annotations
import json, time
from datetime import datetime, timezone
from urllib.parse import urlencode, quote
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

BASE = "https://orkg.org/api"

def get(path, params=None):
    url = BASE + path + (("?" + urlencode(params)) if params else "")
    req = Request(url, headers={"Accept":"application/json","User-Agent":"DIO-ODI-Bibliographic-Granularity-Audit/0.1"})
    try:
        with urlopen(req, timeout=40) as response:
            data = json.loads(response.read().decode("utf-8"))
        time.sleep(0.1)
        return data
    except HTTPError as exc:
        return {"error": f"HTTP {exc.code}", "body": exc.read(300).decode("utf-8","replace")}
    except (URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
        return {"error": type(exc).__name__, "detail": str(exc)[:200]}

def rows(data):
    if isinstance(data, list): return data
    if isinstance(data, dict):
        for key in ("content", "items", "results"):
            if isinstance(data.get(key), list): return data[key]
    return []

def brief(data):
    return [{"id":x.get("id"),"label":x.get("label"),"uri":x.get("uri")} for x in rows(data) if isinstance(x,dict)]

def main():
    terms = ["editor", "edited by", "has editor", "is editor of", "part of", "is part of",
             "has part", "contains", "book chapter", "chapter of", "is chapter of"]
    result = {"schema":"dio-orkg-bibliographic-granularity-audit/0.1.0",
              "retrieved_at":datetime.now(timezone.utc).isoformat(), "read_only":True,
              "predicate_searches":{}, "exact_predicate_reads":{},
              "class_searches":{}, "resource_reads":{}}
    ids = {"P98"}
    for term in terms:
        data = get("/predicates", {"q":term,"exact":"false","size":100})
        result["predicate_searches"][term] = brief(data) if "error" not in data else data
        for item in rows(data):
            if isinstance(item,dict) and item.get("id"): ids.add(item["id"])
    for pid in sorted(ids):
        data = get("/predicates/" + quote(pid,safe=""))
        if isinstance(data,dict) and "error" not in data:
            result["exact_predicate_reads"][pid] = {k:data.get(k) for k in ("id","label","uri","description","_class")}
        else:
            result["exact_predicate_reads"][pid] = data
    for term in ["Book Chapter","book chapter","Publication","Edited Book","Book"]:
        data = get("/classes", {"q":term,"exact":"false","size":100})
        result["class_searches"][term] = brief(data) if "error" not in data else data
    for rid in ["R2005083","R2005085","R2000447","R2005069"]:
        data = get("/resources/" + quote(rid,safe=""))
        if isinstance(data,dict) and "error" not in data:
            result["resource_reads"][rid] = {k:data.get(k) for k in ("id","label","uri","classes")}
        else:
            result["resource_reads"][rid] = data
    # Inspect existing modelling patterns and exact editor predicate usage.
    result["statement_reads"] = {}
    for rid in ["R2005083", "R2005085"]:
        data = get("/statements", {"subject_id":rid,"size":100})
        if isinstance(data, dict) and "error" not in data:
            result["statement_reads"][rid] = data
        else:
            result["statement_reads"][rid] = data
    result["editor_predicate_usage"] = {}
    for pid in ["P37146", "P186080", "P93001", "P74034"]:
        data = get("/statements", {"predicate_id":pid,"size":100})
        result["editor_predicate_usage"][pid] = data
    for term in ["Tony Jefferson", "Tony Jefferson editor"]:
        data = get("/resources", {"q":term,"exact":"true" if term=="Tony Jefferson" else "false","size":50})
        result.setdefault("person_searches", {})[term] = brief(data) if "error" not in data else data
    print("ORKG_BIBLIOGRAPHIC_GRANULARITY_AUDIT: SUCCESS")
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__ == "__main__":
    main()
