#!/usr/bin/env python3
"""Read-only ORKG discovery for the 2011 Rearticulation thesis and graph links."""
from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from urllib.parse import urlencode, quote
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

BASE="https://orkg.org/api"
TITLE="Reartikulace konceptů ideologie a hegemonie v rámci mediálních studií"
URIS=[
    "https://is.muni.cz/th/ajfb6/",
    "https://theses.cz/id/ii7gdr/",
    "https://is.muni.cz/th/ajfb6/BERANEK-Reartikulace-konceptu-ideologie-a-hegemonie_hz5pu_Archive.pdf",
]

CLASS_TERMS=[
    "thesis","master thesis","master's thesis","diploma thesis","dissertation",
    "academic thesis","paper","research output","publication","document",
]
PREDICATE_TERMS=[
    "cites","references","based on","is based on","builds on","develops from",
    "developed from","predecessor of","is predecessor of","followed by",
    "influenced by","influences","extends","is extended by","elaborates",
    "rearticulates","introduces","contribution","has contribution",
    "recommended further reading","describes","has author","author",
]
RESOURCE_TERMS=[
    TITLE,
    "ideological discourse",
    "hegemonic formation",
    "nodal point",
    "subject position",
    "discursive apparatus",
    "rearticulation",
    "ideology",
    "hegemony",
    "representation",
    "Karl Marx",
    "Karl Mannheim",
    "Louis Althusser",
    "Roland Barthes",
    "Antonio Gramsci",
    "Stuart Hall",
    "Ernesto Laclau",
    "Chantal Mouffe",
    "Michel Foucault",
    "Jean Baudrillard",
]
KNOWN_RESOURCE_IDS=[
    "R2000437","R2000442","R2000443","R2000444","R2000445","R2000446",
    "R2000447","R2000448","R2000449","R2000450","R2004570","R2005055",
    "R2005065","R2005066","R2005067","R2005068",
]


def get(path: str, params: dict | None=None):
    url=BASE+path
    if params:
        url+="?"+urlencode(params)
    req=Request(url,headers={
        "Accept":"application/json",
        "User-Agent":"DIO-ODI-Rearticulation-Thesis-Schema-Audit/0.1",
    })
    try:
        with urlopen(req,timeout=45) as response:
            payload=json.loads(response.read().decode("utf-8"))
        time.sleep(0.08)
        return payload
    except HTTPError as exc:
        body=exc.read(500).decode("utf-8","replace")
        return {"error":f"HTTP {exc.code}","context":body[:300]}
    except (URLError,TimeoutError,OSError,json.JSONDecodeError) as exc:
        return {"error":type(exc).__name__}


def rows(payload):
    if isinstance(payload,list):
        return payload
    if isinstance(payload,dict):
        for key in ("content","items","results"):
            if isinstance(payload.get(key),list):
                return payload[key]
    return []


def brief(rows_):
    return [
        {
            "id":x.get("id"),
            "label":x.get("label"),
            "uri":x.get("uri"),
            "classes":x.get("classes"),
        }
        for x in rows_ if isinstance(x,dict)
    ]


def main():
    result={
        "schema":"dio-orkg-rearticulation-thesis-audit/0.1.0",
        "retrieved_at":datetime.now(timezone.utc).isoformat(),
        "read_only":True,
        "work":{
            "title":TITLE,
            "canonical_uri":URIS[0],
            "alternate_uri":URIS[1],
            "archive_pdf_uri":URIS[2],
        },
        "class_queries":{},
        "predicate_queries":{},
        "resource_queries":{},
        "uri_queries":{},
        "known_resource_reads":{},
        "candidate_predicates_by_id":{},
    }

    for term in CLASS_TERMS:
        payload=get("/classes",{"q":term,"exact":"false","size":100})
        result["class_queries"][term]=brief(rows(payload)) if "error" not in payload else payload

    for term in PREDICATE_TERMS:
        payload=get("/predicates",{"q":term,"exact":"false","size":100})
        result["predicate_queries"][term]=brief(rows(payload)) if "error" not in payload else payload

    for term in RESOURCE_TERMS:
        payload=get("/resources",{"q":term,"exact":"true" if term==TITLE else "false","size":100})
        result["resource_queries"][term]=brief(rows(payload)) if "error" not in payload else payload

    for uri in URIS:
        payload=get("/resources",{"uri":uri,"size":100})
        result["uri_queries"][uri]=brief(rows(payload)) if "error" not in payload else payload

    for resource_id in KNOWN_RESOURCE_IDS:
        payload=get(f"/resources/{quote(resource_id,safe='')}")
        if isinstance(payload,dict) and not payload.get("error"):
            result["known_resource_reads"][resource_id]={
                "id":payload.get("id"),
                "label":payload.get("label"),
                "uri":payload.get("uri"),
                "classes":payload.get("classes"),
            }
        else:
            result["known_resource_reads"][resource_id]=payload

    # Resolve exact predicate identity and a limited sample of live statements
    # for possible predecessor/builds-on relations. No writes are made.
    candidate_ids=set()
    for payload in result["predicate_queries"].values():
        for row in payload if isinstance(payload,list) else []:
            pid=row.get("id")
            if pid:
                candidate_ids.add(pid)
    for pid in sorted(candidate_ids):
        payload=get(f"/predicates/{quote(pid,safe='')}")
        if isinstance(payload,dict) and not payload.get("error"):
            label=(payload.get("label") or "").casefold()
            if any(word in label for word in [
                "based","predecess","follow","influenc","extend","develop",
                "rearticul","introduc","cite","reference","contribution"
            ]):
                result["candidate_predicates_by_id"][pid]={
                    "label":payload.get("label"),
                    "uri":payload.get("uri"),
                }

    print("ORKG_REARTICULATION_THESIS_SCHEMA_AUDIT: SUCCESS")
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=="__main__":
    raise SystemExit(main())
