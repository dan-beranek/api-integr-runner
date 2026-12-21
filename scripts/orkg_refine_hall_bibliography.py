#!/usr/bin/env python3
"""Refine Hall chapter citations and edited-volume roles in the 2011 thesis graph."""
from __future__ import annotations
import json, sys
from urllib.parse import urlencode
import orkg_publish_manifest_dataset as common
from orkg_enrich_rearticulation_thesis_citations import (
    get_all_statements, exact_object_ids, ensure_edge, ensure_description
)

BASE = common.ORKG_BASE
THESIS = "R2005069"
DIO_PAPER = "R2000437"
DIO_CONCEPT = "R2000483"
THESIS_CONTRIBUTION = "R2005070"
CITES = "P121000"
AUTHOR = "wikidata:P50"
EDITOR = "P37146"
IS_PART_OF = "P49028"
PUBLICATION = "C42000"
PERSON = "C11003"
HALL = "R2000447"
HALL_URI = "http://www.wikidata.org/entity/Q450741"
JEFFERSON_LABEL = "Tony Jefferson"
JEFFERSON_URI = "https://orcid.org/0009-0003-5482-5593"
VOLUME_REPRESENTATION = "R2005083"
VOLUME_RESISTANCE = "R2005085"
EXPECTED_DIO_CITES = 16
EXPECTED_DIO_CONTRIBUTIONS = 5

CHAPTERS = [
    {
        "key":"hall-representation-introduction",
        "label":"Hall (1997a) — Introduction",
        "evidence":"Daniel Beránek (2011), formal bibliography entry 28: Stuart Hall, ‘Introduction’, in Representation: Cultural Representations and Signifying Practices (1997), pp. 1–11. Chapter-level resource created to represent the cited contribution rather than only its containing edited volume.",
    },
    {
        "key":"hall-work-of-representation",
        "label":"Hall (1997b) — The Work of Representation",
        "evidence":"Daniel Beránek (2011), formal bibliography entry 29: Stuart Hall, ‘The Work of Representation’, in Representation: Cultural Representations and Signifying Practices (1997), pp. 13–64. Chapter-level resource created to represent the cited contribution rather than only its containing edited volume.",
    },
    {
        "key":"hall-spectacle-of-other",
        "label":"Hall (1997c) — The Spectacle of the Other",
        "evidence":"Daniel Beránek (2011), formal bibliography entry 30: Stuart Hall, ‘The Spectacle of the Other’, in Representation: Cultural Representations and Signifying Practices (1997), pp. 223–277. Chapter-level resource created to represent the cited contribution rather than only its containing edited volume.",
    },
]

def resolve_person(token, label, uri, fixed_id=None):
    if fixed_id:
        e=common.verify_entity(token,"resources",fixed_id,label,expected_class=PERSON)
        if e.get("uri") != uri: raise common.SafeFailure(f"Person URI mismatch: {label}")
        return fixed_id, False
    matches=common.find_resources_by_uri(token,uri)
    if len(matches)>1: raise common.SafeFailure(f"Multiple ORKG people share URI: {uri}")
    if matches:
        pid=matches[0].get("id")
        e=common.verify_entity(token,"resources",pid,label,expected_class=PERSON)
        if e.get("uri") != uri: raise common.SafeFailure(f"Person URI mismatch: {label}")
        return pid, False
    labels=common.find_resources_by_exact_label(token,label)
    if len(labels)>1: raise common.SafeFailure(f"Ambiguous exact-name person: {label}")
    if labels: raise common.SafeFailure(f"Existing person name has no matching URI: {label}")
    pid=common.post_entity(token,"resources",{"label":label,"classes":[PERSON],"uri":uri},"R",f"Create person {label}")
    e=common.get_json(f"{BASE}/api/resources/{pid}",headers=common.api_headers(token))
    if e.get("id")!=pid or e.get("label")!=label or e.get("uri")!=uri or PERSON not in (e.get("classes") or []):
        raise common.SafeFailure(f"Person read-back failed: {label}")
    return pid, True

def ensure_chapter(token,item):
    matches=common.find_resources_by_exact_label(token,item["label"])
    if len(matches)>1: raise common.SafeFailure(f"Duplicate chapter label: {item['label']}")
    if matches:
        rid=matches[0].get("id")
        e=common.verify_entity(token,"resources",rid,item["label"],expected_class=PUBLICATION)
        return rid,False
    rid=common.post_entity(token,"resources",{"label":item["label"],"classes":[PUBLICATION]},"R",f"Create chapter {item['key']}")
    e=common.get_json(f"{BASE}/api/resources/{rid}",headers=common.api_headers(token))
    if e.get("id")!=rid or e.get("label")!=item["label"] or PUBLICATION not in (e.get("classes") or []):
        raise common.SafeFailure(f"Chapter resource read-back failed: {item['key']}")
    return rid,True

def main():
    write_started=False
    try:
        token=common.obtain_token()
        user=common.get_json(f"{BASE}/api/user",headers=common.api_headers(token))
        if not user.get("id"): raise common.SafeFailure("Authenticated ORKG profile could not be verified.")
        common.verify_entity(token,"resources",THESIS,"Beránek (2011) — Reartikulace konceptů ideologie a hegemonie v rámci mediálních studií",expected_class=PUBLICATION)
        common.verify_entity(token,"resources",VOLUME_REPRESENTATION,"Hall (ed.) (1997) — Representation: Cultural Representations and Signifying Practices",expected_class=PUBLICATION)
        common.verify_entity(token,"resources",VOLUME_RESISTANCE,"Hall & Jefferson (eds.) (2006) — Resistance Through Rituals: Youth Subcultures in Post-war Britain",expected_class=PUBLICATION)
        common.verify_entity(token,"resources",HALL,"Stuart Hall",expected_class=PERSON)
        common.verify_entity(token,"predicates",CITES,"Cites")
        common.verify_entity(token,"predicates",AUTHOR,"author")
        common.verify_entity(token,"predicates",EDITOR,"Editor")
        common.verify_entity(token,"predicates",IS_PART_OF,"is part of")

        dio_cites_before=exact_object_ids(get_all_statements(token,subject_id=DIO_PAPER,predicate_id=CITES))
        dio_contrib_before=exact_object_ids(get_all_statements(token,subject_id=DIO_PAPER,predicate_id="P31"))
        if len(dio_cites_before)!=EXPECTED_DIO_CITES or len(dio_contrib_before)!=EXPECTED_DIO_CONTRIBUTIONS:
            raise common.SafeFailure("Protected DIO Paper graph guard failed.")
        if THESIS_CONTRIBUTION not in exact_object_ids(get_all_statements(token,subject_id=THESIS,predicate_id="P31")):
            raise common.SafeFailure("Thesis Contribution edge is missing.")
        if DIO_CONCEPT not in exact_object_ids(get_all_statements(token,subject_id=THESIS_CONTRIBUTION,predicate_id="P234001")):
            raise common.SafeFailure("Thesis conceptual precursor edge is missing.")

        volume_cites=[x for x in get_all_statements(token,subject_id=THESIS,predicate_id=CITES) if (x.get("object") or {}).get("id")==VOLUME_REPRESENTATION]
        if len(volume_cites)!=1: raise common.SafeFailure(f"Expected exactly one thesis Cites edge to Representation volume; found {len(volume_cites)}.")

        jefferson_id, jefferson_created=resolve_person(token,JEFFERSON_LABEL,JEFFERSON_URI)
        chapter_ids={}
        created=[]
        for item in CHAPTERS:
            rid,new=ensure_chapter(token,item)
            chapter_ids[item["key"]]=rid
            if new: created.append({"id":rid,"label":item["label"]})
        if len(set(chapter_ids.values()))!=3: raise common.SafeFailure("Chapter resource IDs are not unique.")

        write_started=True
        editor_edges=[]
        for volume,editors in [
            (VOLUME_REPRESENTATION,[HALL]),
            (VOLUME_RESISTANCE,[HALL,jefferson_id]),
        ]:
            for person in editors:
                editor_edges.append(ensure_edge(token,volume,EDITOR,person,"Record edited-volume editor role"))
        chapter_edges=[]
        for item in CHAPTERS:
            rid=chapter_ids[item["key"]]
            chapter_edges.append(ensure_edge(token,THESIS,CITES,rid,f"Thesis cites Hall chapter {item['key']}"))
            ensure_edge(token,rid,AUTHOR,HALL,f"Hall chapter author {item['key']}")
            ensure_edge(token,rid,IS_PART_OF,VOLUME_REPRESENTATION,f"Chapter part-of Representation volume {item['key']}")
            ensure_description(token,rid,item["evidence"])

        # Only after all three chapter citations and their provenance have been read-back verified,
        # replace the coarser thesis->volume Cites edge with the three chapter-level citations.
        old_statement_id=volume_cites[0].get("id")
        status,_,body=common.request_bytes(
            f"{BASE}/api/statements/{old_statement_id}",
            method="DELETE",
            headers=common.api_headers(token),
        )
        if status not in (200,202,204):
            raise common.SafeFailure(f"Could not replace the old volume-level Cites edge (HTTP {status}).")
        remaining=[x for x in get_all_statements(token,subject_id=THESIS,predicate_id=CITES) if x.get("id")==old_statement_id]
        if remaining: raise common.SafeFailure("Old volume-level Cites statement remains after delete.")
        final_thesis_cites=exact_object_ids(get_all_statements(token,subject_id=THESIS,predicate_id=CITES))
        expected=(exact_object_ids(get_all_statements(token,subject_id=THESIS,predicate_id=CITES)) - {VOLUME_REPRESENTATION})
        if any(rid not in final_thesis_cites for rid in chapter_ids.values()):
            raise common.SafeFailure("One or more chapter Cites edges failed final read-back.")
        if VOLUME_REPRESENTATION in final_thesis_cites:
            raise common.SafeFailure("Thesis still directly cites the parent volume after chapter-level replacement.")
        if exact_object_ids(get_all_statements(token,subject_id=DIO_PAPER,predicate_id=CITES))!=dio_cites_before:
            raise common.SafeFailure("Protected DIO Paper Cites set changed.")
        if exact_object_ids(get_all_statements(token,subject_id=DIO_PAPER,predicate_id="P31"))!=dio_contrib_before:
            raise common.SafeFailure("Protected DIO Paper Contribution set changed.")
        print("ORKG_HALL_BIBLIOGRAPHIC_REFINEMENT: SUCCESS")
        print(json.dumps({
            "chapters_created":created,
            "chapter_resource_ids":chapter_ids,
            "tony_jefferson_person_id":jefferson_id,
            "tony_jefferson_created":jefferson_created,
            "editor_edges_added_or_reused":editor_edges,
            "chapter_cites_added_or_reused":chapter_edges,
            "old_volume_cites_statement_removed":old_statement_id,
            "thesis_cites_total_after":len(final_thesis_cites),
            "dio_paper_cites_unchanged":len(dio_cites_before),
            "dio_paper_contributions_unchanged":len(dio_contrib_before),
            "thesis_conceptual_precursor_preserved":True,
            "verification":"READ_BACK_VERIFIED"
        },ensure_ascii=False,indent=2))
        return 0
    except common.SafeFailure as exc:
        print(f"ORKG_HALL_BIBLIOGRAPHIC_REFINEMENT: FAILED — {exc}",file=sys.stderr)
        if write_started: print("PRODUCTION_WRITE_STARTED: inspect exact triples before any retry.",file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"ORKG_HALL_BIBLIOGRAPHIC_REFINEMENT: FAILED — unexpected {type(exc).__name__}.",file=sys.stderr)
        if write_started: print("PRODUCTION_WRITE_STARTED: inspect exact triples before any retry.",file=sys.stderr)
        return 1

if __name__=="__main__":
    raise SystemExit(main())

# [ORKG_WRITE] Replace volume-level citation with chapter-level citations; add editor roles.
