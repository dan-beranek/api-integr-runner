#!/usr/bin/env python3
"""Add a curated, provenance-labelled set of true citations to the 2011 thesis."""
from __future__ import annotations

import json
import sys
from urllib.parse import urlencode

import orkg_publish_manifest_dataset as common

ORKG_BASE = common.ORKG_BASE

THESIS_ID = "R2005069"
THESIS_LABEL = (
    "Beránek (2011) — Reartikulace konceptů ideologie a hegemonie "
    "v rámci mediálních studií"
)
THESIS_URI = "https://is.muni.cz/th/ajfb6/"
THESIS_CONTRIBUTION_ID = "R2005070"
THESIS_CONTRIBUTION_LABEL = (
    "Rearticulation of ideology and hegemony in media studies (Beránek, 2011)"
)
AUTHOR_RESOURCE_ID = "R2000438"
AUTHOR_LABEL = "Daniel Beránek"

DIO_PAPER_ID = "R2000437"
DIO_PAPER_TITLE = (
    "Digital Identity Optimization (DIO): A Conceptual Framework for "
    "Entity-Based Visibility in the Age of AI-Mediated Search"
)
DIO_PAPER_DOI = "10.5281/zenodo.23305929"
DIO_PAPER_URL = "https://zenodo.org/records/23305929"
DIO_CONCEPT_ID = "R2000483"

CITES_PREDICATE = "P121000"
AUTHOR_PREDICATE = "wikidata:P50"
DESCRIPTION_PREDICATE = "P14"
PUBLICATION_CLASS = "C42000"
PERSON_CLASS = "C11003"
EXPECTED_DIO_PAPER_CITES = 16
EXPECTED_DIO_PAPER_CONTRIBUTIONS = 5

AUTHORS = {
    "althusser": {
        "id": "R2000446",
        "label": "Louis Althusser",
        "uri": "http://www.wikidata.org/entity/Q184169",
    },
    "barthes": {
        "id": "R2000452",
        "label": "Roland Barthes",
        "uri": "http://www.wikidata.org/entity/Q179109",
    },
    "foucault": {
        "id": "R2000448",
        "label": "Michel Foucault",
        "uri": "http://www.wikidata.org/entity/Q44272",
    },
    "gramsci": {
        "id": "R2000445",
        "label": "Antonio Gramsci",
        "uri": "http://www.wikidata.org/entity/Q83003",
    },
    "hall": {
        "id": "R2000447",
        "label": "Stuart Hall",
        "uri": "http://www.wikidata.org/entity/Q450741",
    },
    "laclau": {
        "id": "R2000443",
        "label": "Ernesto Laclau",
        "uri": "http://www.wikidata.org/entity/Q454802",
    },
    "mouffe": {
        "id": "R2000444",
        "label": "Chantal Mouffe",
        "uri": "http://www.wikidata.org/entity/Q236173",
    },
    "mannheim": {
        "id": None,
        "label": "Karl Mannheim",
        "uri": "http://www.wikidata.org/entity/Q76823",
    },
    "marx": {
        "id": None,
        "label": "Karl Marx",
        "uri": "http://www.wikidata.org/entity/Q9061",
    },
    "engels": {
        "id": None,
        "label": "Friedrich Engels",
        "uri": "http://www.wikidata.org/entity/Q34787",
    },
}

# Selected principal works from bibliography entries 3, 5–6, 19–32, 49,
# 53–54 and explicit footnote references 252–283 and 322.
# This is intentionally not an exhaustive serialization of all 71 sources.
WORKS = [
    {
        "key": "althusser-1971",
        "id": None,
        "label": (
            "Althusser (1971) — Ideology and Ideological State Apparatuses "
            "(Notes towards an Investigation), in Lenin and Philosophy and Other Essays"
        ),
        "uri": "https://www.marx2mao.com/Other/LPOE70ii.html#s5",
        "authors": ["althusser"],
        "evidence": (
            "Formal bibliography, entry 3; pp. 127–187 in the 1971 Monthly Review Press "
            "collection. Also explicitly cited in footnotes 284, 290 and 295. The cited "
            "online text is the essay within the collection, not a separate monograph."
        ),
    },
    {
        "key": "barthes-1997-semiology",
        "id": None,
        "label": "Barthes (1997) — Základy sémiologie (in Kritika a pravda)",
        "uri": "https://is.muni.cz/publication/66928",
        "authors": ["barthes"],
        "evidence": (
            "Formal bibliography, entry 5: 'Základy sémiologie' in Roland Barthes, "
            "Kritika a pravda, Dauphin, 1997, pp. 83–181. The linked MUNI record identifies "
            "the containing volume; this ORKG resource represents the cited chapter within it."
        ),
    },
    {
        "key": "barthes-2004-mythologies",
        "id": None,
        "label": "Barthes (2004) — Mytologie",
        "uri": "https://www.dokoran.cz/index.php/ukazky/index.php?Mytologie=&id=122&p=book",
        "authors": ["barthes"],
        "evidence": (
            "Formal bibliography, entry 6: Praha, Dokořán, 2004, 170 pages, "
            "ISBN 80-86569-73-X. Also explicitly cited in footnotes 291 and 292."
        ),
    },
    {
        "key": "foucault-1996-exterior-thought",
        "id": None,
        "label": "Foucault (1996) — Myšlení vnějšku",
        "uri": (
            "https://arl.psp.cz/arl-par/cs/detail-par_us_cat-001733-"
            "Mysleni-vnejsku/?disprec=8&iset=1"
        ),
        "authors": ["foucault"],
        "evidence": (
            "Formal bibliography, entry 19: Praha, Herrmann a synové, 1996, 303 pages. "
            "Also cited in footnotes 286 (pp. 185–226) and 312 (pp. 195–226). "
            "The Parliamentary Library catalogue verifies the 1996 edition."
        ),
    },
    {
        "key": "foucault-2002-archaeology",
        "id": None,
        "label": "Foucault (2002) — Archeologie vědění",
        "uri": "https://ko.cuni.cz/node/2309.html",
        "authors": ["foucault"],
        "evidence": (
            "Formal bibliography, entry 20: Praha, Herrmann & synové, 2002, 318 pages, "
            "ISBN 80-239-0124-9. The linked Charles University knowledge-organization "
            "catalogue record confirms edition, publisher, year, page count and ISBN."
        ),
    },
    {
        "key": "gramsci-1959-prison-notebooks",
        "id": None,
        "label": "Gramsci (1959) — Sešity z vězení",
        "uri": "https://www.internationalgramscisociety.org/igsn/bibliographies/b05_3.shtml",
        "authors": ["gramsci"],
        "evidence": (
            "Formal bibliography, entry 23: Praha, Československý spisovatel, 1959, "
            "143 pages. Also cited explicitly in footnote 258. The International Gramsci "
            "Society bibliography independently confirms this Czech edition and its extent."
        ),
    },
    {
        "key": "gramsci-1966-historical-materialism",
        "id": None,
        "label": (
            "Gramsci (1966) — Historický materialismus a filosofie Benedetta Croceho"
        ),
        "uri": None,
        "authors": ["gramsci"],
        "evidence": (
            "Formal bibliography, entry 24: Praha, Svoboda, 1966, 347 pages. The exact "
            "Czech edition, translator credits and extent are preserved as stated in the "
            "thesis; a unique public record URI for this particular Czech edition was not "
            "verified, so no external URI is asserted."
        ),
    },
    {
        "key": "gramsci-1967-elements-politics",
        "id": None,
        "label": "Gramsci (1967) — Základy politiky",
        "uri": None,
        "authors": ["gramsci"],
        "evidence": (
            "Formal bibliography, entry 25: Praha, Mladá fronta, 1967, 136 pages. "
            "The Sociologický ústav SAV catalogue independently verifies the Czech "
            "edition, publisher, translator and extent; no unique URI for the item itself "
            "was verified, so none is asserted."
        ),
    },
    {
        "key": "gramsci-1970-machiavelli",
        "id": None,
        "label": (
            "Gramsci (1970) — Poznámky o Machiavellim, politice a moderním státu"
        ),
        "uri": (
            "https://arl.cbvk.cz/arl-cbvk/cs/detail/?disprec=3&idx=cbvk_us_cat%2A0960887&iset=1"
        ),
        "authors": ["gramsci"],
        "evidence": (
            "Formal bibliography, entry 26: Praha, Svoboda, 1970, 394 pages. "
            "The linked Jihočeská vědecká knihovna catalogue record confirms the first "
            "edition, translator Lubomír Sochor, publisher, year and extent."
        ),
    },
    {
        "key": "hall-1997-representation",
        "id": None,
        "label": (
            "Hall (ed.) (1997) — Representation: Cultural Representations and Signifying Practices"
        ),
        "uri": "https://books.google.com/books?id=0KTpAAAAMAAJ",
        "authors": [],
        "evidence": (
            "Formal bibliography, entries 28–30: three separately cited Hall chapters "
            "within the same edited volume — 'Introduction' (1997a, pp. 1–11), "
            "'The Work of Representation' (1997b, pp. 13–64), and 'The Spectacle of the "
            "Other' (1997c, pp. 223–277). They are deduplicated to one volume resource; "
            "Stuart Hall is recorded as editor, not incorrectly asserted as sole author."
        ),
    },
    {
        "key": "hall-2005-encoding-decoding",
        "id": None,
        "label": "Hall (2005) — Kódování/dekódování",
        "uri": None,
        "authors": ["hall"],
        "evidence": (
            "Formal bibliography, entry 31: Teorie vědy, vol. XIV, no. 2, 2005, "
            "pp. 41–59, ISSN 1210-0250. The thesis treats this as the Czech journal "
            "publication of Hall's encoding/decoding model. No article-level DOI or "
            "stable article URL was verified, so no URI is asserted."
        ),
    },
    {
        "key": "hall-jefferson-2006-resistance",
        "id": None,
        "label": (
            "Hall & Jefferson (eds.) (2006) — Resistance Through Rituals: "
            "Youth Subcultures in Post-war Britain"
        ),
        "uri": (
            "https://www.routledge.com/Resistance-Through-Rituals-Youth-Subcultures-in-"
            "Post-War-Britain-Second-Edition/Hall-Jefferson/p/book/9780415324366"
        ),
        "authors": [],
        "evidence": (
            "Formal bibliography, entry 32: edited by Stuart Hall and Tony Jefferson, "
            "Routledge, 2006, 288 pages, ISBN as transcribed in the thesis "
            "(978-04153-2436-6; corrected ISBN-13 in the publisher record: 9780415324366). "
            "The work is represented as an edited volume, not with a false sole-author edge."
        ),
    },
    {
        "key": "laclau-mouffe-2001-hegemony",
        "id": None,
        "label": (
            "Laclau & Mouffe (2001) — Hegemony and Socialist Strategy: "
            "Towards a Radical Democratic Politics (2nd ed.)"
        ),
        "uri": "https://penguinrandomhousehighereducation.com/book/?isbn=9781859843307",
        "authors": ["laclau", "mouffe"],
        "evidence": (
            "Footnote-only citation, not a numbered item in the thesis's final bibliography. "
            "Footnotes 252 and 254–283 repeatedly cite LACLAU (2001), including page "
            "references XI, XIII and pp. 39–181. Chapter 9 names the work Hegemony and "
            "Socialist Strategy. The resource identifies the 2nd edition published by Verso "
            "on 17 May 2001, ISBN 9781859843307; it is deliberately separate from the "
            "1985 first-edition recommended-reading resource."
        ),
    },
    {
        "key": "mannheim-1991-ideology-utopia",
        "id": None,
        "label": "Mannheim (1991) — Ideologie a utopie: přednášky a eseje",
        "uri": (
            "https://sociologia.sav.sk/kniznica/opac_css/index.php?id=169&lvl=publisher_see"
        ),
        "authors": ["mannheim"],
        "evidence": (
            "Formal bibliography, entry 49: Bratislava, Archa, 1991, 357 pages, "
            "ISBN 80-7115-022-3. The cited Czech/Slovak-market edition is identified "
            "as the Archa 1991 publication; the library catalogue listing supplies edition "
            "and ISBN metadata."
        ),
    },
    {
        "key": "marx-engels-1952-german-ideology",
        "id": None,
        "label": (
            "Marx & Engels (1952) — Německá ideologie. 1, Feuerbach: "
            "protiklad materialistického a idealistického nazírání"
        ),
        "uri": "https://is.muni.cz/publication/80899",
        "authors": ["marx", "engels"],
        "evidence": (
            "Formal bibliography, entry 53; also the primary source for Chapter 3. "
            "Praha, Svoboda, 1952, 95 pages. The linked MUNI publication record confirms "
            "both authors, title, publisher, place and year."
        ),
    },
    {
        "key": "marx-1956-critique-hegel",
        "id": None,
        "label": (
            "Marx (1956) — Úvod ke kritice Hegelovy filozofie práva "
            "(in Spisy, svazek 1)"
        ),
        "uri": None,
        "authors": ["marx"],
        "evidence": (
            "Formal bibliography, entry 54: in Karl Marx and Friedrich Engels, Spisy, "
            "vol. 1, Praha, Státní nakladatelství politické literatury, 1956, pp. 401–414. "
            "Also directly cited in footnote 294 (p. 401). The thesis identifies the essay "
            "within the collected works; no unique URI for this Czech volume/chapter was "
            "verified, so none is asserted."
        ),
    },
    {
        "key": "foucault-1980-power-knowledge",
        "id": "R2005067",
        "label": (
            "Foucault (1980) — Power/Knowledge: Selected Interviews and Other Writings, "
            "1972–1977"
        ),
        "uri": (
            "https://www.penguinrandomhouse.com/books/55032/powerknowledge-by-michel-foucault/"
            "9780394739540/"
        ),
        "authors": ["foucault"],
        "evidence": (
            "Footnote-only citation, not a numbered item in the thesis's final bibliography. "
            "Footnote 322 cites FOUCAULT (1980), p. 201, explicitly naming Power/Knowledge. "
            "The work resource already exists in ORKG as R2005067 from the separate DIO "
            "further-reading layer; it is reused rather than duplicated."
        ),
    },
]


def get_all_statements(
    token: str,
    *,
    subject_id: str | None = None,
    predicate_id: str | None = None,
) -> list[dict]:
    found: list[dict] = []
    page = 0
    while True:
        params: dict[str, object] = {"page": page, "size": 100}
        if subject_id:
            params["subject_id"] = subject_id
        if predicate_id:
            params["predicate_id"] = predicate_id
        payload = common.get_json(
            f"{ORKG_BASE}/api/statements?{urlencode(params)}",
            headers=common.api_headers(token),
        )
        items = common.page_content(payload, "ORKG statement lookup")
        found.extend(items)
        total_pages = payload.get("totalPages")
        if total_pages is None:
            page_obj = payload.get("page") or payload.get("pageable") or {}
            total_pages = (
                page_obj.get("totalPages") if isinstance(page_obj, dict) else None
            )
        if total_pages is None:
            if len(items) < 100:
                break
        elif page + 1 >= int(total_pages):
            break
        page += 1
        if page > 1000:
            raise common.SafeFailure("ORKG statement pagination safety limit exceeded.")
    return found


def exact_object_ids(rows: list[dict]) -> set[str]:
    return {
        (row.get("object") or {}).get("id")
        for row in rows
        if isinstance((row.get("object") or {}).get("id"), str)
    }


def ensure_edge(
    token: str, subject_id: str, predicate_id: str, object_id: str, context: str
) -> dict:
    existing = [
        row for row in get_all_statements(
            token, subject_id=subject_id, predicate_id=predicate_id
        )
        if (row.get("object") or {}).get("id") == object_id
    ]
    if len(existing) > 1:
        raise common.SafeFailure(
            f"Duplicate statement exists for {context}: "
            f"{subject_id} --{predicate_id}--> {object_id}."
        )
    if existing:
        statement_id = existing[0].get("id")
        created = False
    else:
        statement_id = common.post_entity(
            token,
            "statements",
            common.statement_payload(subject_id, predicate_id, object_id),
            "S",
            context,
        )
        created = True
    common.verify_statement(
        token, statement_id, subject_id, predicate_id, object_id
    )
    return {
        "statement_id": statement_id,
        "subject_id": subject_id,
        "predicate_id": predicate_id,
        "object_id": object_id,
        "created": created,
    }


def resolve_person(token: str, key: str) -> tuple[str, bool]:
    author = AUTHORS[key]
    if author.get("id"):
        entity = common.verify_entity(
            token,
            "resources",
            author["id"],
            author["label"],
            expected_class=PERSON_CLASS,
        )
        if entity.get("uri") != author["uri"]:
            raise common.SafeFailure(
                f"Existing ORKG author {author['label']} has a non-matching URI."
            )
        return author["id"], False

    matches = common.find_resources_by_uri(token, author["uri"])
    if len(matches) > 1:
        raise common.SafeFailure(
            f"Multiple person resources use {author['uri']}."
        )
    if matches:
        person_id = matches[0].get("id")
        if not isinstance(person_id, str) or not person_id.startswith("R"):
            raise common.SafeFailure(f"Person URI for {author['label']} has no valid resource ID.")
        entity = common.verify_entity(
            token, "resources", person_id, author["label"],
            expected_class=PERSON_CLASS
        )
        if entity.get("uri") != author["uri"]:
            raise common.SafeFailure(f"Person URI read-back mismatch for {author['label']}.")
        return person_id, False

    label_matches = common.find_resources_by_exact_label(token, author["label"])
    if label_matches:
        raise common.SafeFailure(
            f"An ORKG resource labelled {author['label']!r} exists without the "
            "reviewed Wikidata URI; manual identity resolution is required."
        )
    person_id = common.post_entity(
        token,
        "resources",
        {
            "label": author["label"],
            "classes": [PERSON_CLASS],
            "uri": author["uri"],
        },
        "R",
        f"Create person resource {author['label']}",
    )
    entity = common.get_json(
        f"{ORKG_BASE}/api/resources/{person_id}",
        headers=common.api_headers(token),
    )
    if (
        entity.get("id") != person_id
        or entity.get("label") != author["label"]
        or entity.get("uri") != author["uri"]
        or PERSON_CLASS not in (entity.get("classes") or [])
    ):
        raise common.SafeFailure(
            f"New author resource for {author['label']} failed read-back."
        )
    return person_id, True


def resolve_work(token: str, item: dict) -> tuple[str, bool]:
    fixed_id = item.get("id")
    if fixed_id:
        entity = common.get_json(
            f"{ORKG_BASE}/api/resources/{fixed_id}",
            headers=common.api_headers(token),
        )
        if (
            entity.get("id") != fixed_id
            or entity.get("label") != item["label"]
            or (item.get("uri") and entity.get("uri") != item["uri"])
        ):
            raise common.SafeFailure(
                f"Pre-existing source resource {fixed_id} failed exact ID/label/URI checks."
            )
        return fixed_id, False

    uri = item.get("uri")
    matches = common.find_resources_by_uri(token, uri) if uri else []
    if len(matches) > 1:
        raise common.SafeFailure(
            f"Multiple ORKG resources use the bibliographic URI {uri!r}."
        )
    if matches:
        resource_id = matches[0].get("id")
        if not isinstance(resource_id, str) or not resource_id.startswith("R"):
            raise common.SafeFailure("Existing source resource has no valid ORKG ID.")
        entity = common.get_json(
            f"{ORKG_BASE}/api/resources/{resource_id}",
            headers=common.api_headers(token),
        )
        if entity.get("id") != resource_id or entity.get("label") != item["label"]:
            raise common.SafeFailure(
                f"Resource at {uri!r} does not match the reviewed edition label."
            )
        return resource_id, False

    label_matches = common.find_resources_by_exact_label(token, item["label"])
    if len(label_matches) > 1:
        raise common.SafeFailure(
            f"Multiple resources use the exact work label {item['label']!r}."
        )
    if label_matches:
        candidate_id = label_matches[0].get("id")
        entity = common.get_json(
            f"{ORKG_BASE}/api/resources/{candidate_id}",
            headers=common.api_headers(token),
        )
        if (
            entity.get("id") != candidate_id
            or entity.get("label") != item["label"]
            or (uri and entity.get("uri") not in (None, uri))
        ):
            raise common.SafeFailure(
                f"Exact-label resource for {item['key']} has conflicting identity metadata."
            )
        return candidate_id, False

    resource_id = common.post_entity(
        token,
        "resources",
        {
            "label": item["label"],
            "classes": [PUBLICATION_CLASS],
            "uri": uri,
        },
        "R",
        f"Create Thesis citation resource {item['key']}",
    )
    entity = common.get_json(
        f"{ORKG_BASE}/api/resources/{resource_id}",
        headers=common.api_headers(token),
    )
    if (
        entity.get("id") != resource_id
        or entity.get("label") != item["label"]
        or entity.get("uri") != uri
        or PUBLICATION_CLASS not in (entity.get("classes") or [])
    ):
        raise common.SafeFailure(
            f"New citation resource {item['key']} failed exact ID/label/URI/class read-back."
        )
    return resource_id, True


def ensure_description(
    token: str, work_id: str, description: str
) -> dict:
    literal_id, _ = common.ensure_literal(token, description, "xsd:string")
    return ensure_edge(
        token, work_id, DESCRIPTION_PREDICATE, literal_id,
        "Attach thesis bibliography provenance annotation"
    )


def main() -> int:
    write_started = False
    try:
        print("ORKG — Add selected formal citations to the 2011 thesis")
        print(f"THESIS: {THESIS_ID}")
        print(f"THESIS_CONTRIBUTION: {THESIS_CONTRIBUTION_ID}")
        print("SCOPE: 17 selected primary/theoretical sources, not full 71-entry bibliography.")
        print("EVIDENCE: bibliography entries and explicitly cited footnotes distinguished.")
        print("DIO_PAPER_GUARD: R2000437's 16 Cites statements and five Contributions are immutable.")

        token = common.obtain_token()
        user = common.get_json(
            f"{ORKG_BASE}/api/user", headers=common.api_headers(token)
        )
        if not user.get("id"):
            raise common.SafeFailure("Authenticated ORKG profile could not be verified.")

        common.verify_entity(
            token, "classes", PUBLICATION_CLASS, "Publication"
        )
        common.verify_entity(
            token, "classes", PERSON_CLASS, "Person"
        )
        thesis = common.verify_entity(
            token, "resources", THESIS_ID, THESIS_LABEL,
            expected_class=PUBLICATION_CLASS
        )
        if thesis.get("uri") != THESIS_URI:
            raise common.SafeFailure("Canonical MUNI thesis URI did not verify.")

        common.verify_entity(
            token, "resources", THESIS_CONTRIBUTION_ID,
            THESIS_CONTRIBUTION_LABEL, expected_class="Contribution"
        )
        common.verify_entity(
            token, "resources", AUTHOR_RESOURCE_ID, AUTHOR_LABEL,
            expected_class="Author"
        )
        common.verify_entity(
            token, "resources", DIO_PAPER_ID, DIO_PAPER_TITLE,
            expected_class="Paper"
        )
        common.verify_entity(
            token, "resources", DIO_CONCEPT_ID, "Digital Identity Optimization",
            expected_class="C139003"
        )
        common.verify_entity(token, "predicates", CITES_PREDICATE, "Cites")
        common.verify_entity(token, "predicates", AUTHOR_PREDICATE, "author")
        common.verify_entity(
            token, "predicates", DESCRIPTION_PREDICATE, "description"
        )

        # Protect the later DIO Paper and its source-scoped comparison graph.
        dio_paper_metadata = common.get_json(
            f"{ORKG_BASE}/api/papers/{DIO_PAPER_ID}",
            headers={
                "Accept": "application/vnd.orkg.paper.v2+json",
                "Authorization": f"Bearer {token}",
            },
        )
        doi_values = (dio_paper_metadata.get("identifiers") or {}).get("doi") or []
        if isinstance(doi_values, str):
            doi_values = [doi_values]
        if (
            dio_paper_metadata.get("id") != DIO_PAPER_ID
            or DIO_PAPER_DOI not in doi_values
            or (dio_paper_metadata.get("publication_info") or {}).get("url") != DIO_PAPER_URL
        ):
            raise common.SafeFailure("Later DIO Paper DOI/URL guard failed.")

        dio_cites_before = exact_object_ids(get_all_statements(
            token, subject_id=DIO_PAPER_ID, predicate_id=CITES_PREDICATE
        ))
        if len(dio_cites_before) != EXPECTED_DIO_PAPER_CITES:
            raise common.SafeFailure(
                f"Expected {EXPECTED_DIO_PAPER_CITES} Cites edges on DIO Paper; "
                f"found {len(dio_cites_before)}."
            )
        dio_contributions_before = exact_object_ids(get_all_statements(
            token, subject_id=DIO_PAPER_ID, predicate_id="P31"
        ))
        if len(dio_contributions_before) != EXPECTED_DIO_PAPER_CONTRIBUTIONS:
            raise common.SafeFailure("DIO Paper Contribution set is not the expected five-resource set.")

        thesis_cites_before = exact_object_ids(get_all_statements(
            token, subject_id=THESIS_ID, predicate_id=CITES_PREDICATE
        ))
        print(json.dumps({
            "thesis_cites_before": len(thesis_cites_before),
            "dio_paper_cites_before": len(dio_cites_before),
            "dio_paper_contributions_before": len(dio_contributions_before),
        }))

        # Resolve all relevant author identities and every work identity before writes.
        needed_authors = sorted({
            author_key for item in WORKS for author_key in item["authors"]
        })
        author_ids: dict[str, str] = {}
        missing_authors: list[str] = []
        for key in needed_authors:
            author = AUTHORS[key]
            if author.get("id"):
                entity = common.verify_entity(
                    token, "resources", author["id"], author["label"],
                    expected_class=PERSON_CLASS
                )
                if entity.get("uri") != author["uri"]:
                    raise common.SafeFailure(
                        f"Fixed author resource {author['id']} URI mismatch."
                    )
                author_ids[key] = author["id"]
            else:
                matches = common.find_resources_by_uri(token, author["uri"])
                if len(matches) > 1:
                    raise common.SafeFailure(
                        f"Multiple person resources use {author['uri']}."
                    )
                if matches:
                    person_id = matches[0].get("id")
                    entity = common.verify_entity(
                        token, "resources", person_id, author["label"],
                        expected_class=PERSON_CLASS
                    )
                    if entity.get("uri") != author["uri"]:
                        raise common.SafeFailure(
                            f"Person URI mismatch for {author['label']}."
                        )
                    author_ids[key] = person_id
                else:
                    if common.find_resources_by_exact_label(token, author["label"]):
                        raise common.SafeFailure(
                            f"Ambiguous exact-name resource for {author['label']}."
                        )
                    missing_authors.append(key)
            print(json.dumps({
                "author": author["label"],
                "resource_id": author_ids.get(key),
                "will_create": key in missing_authors,
                "uri": author["uri"],
            }, ensure_ascii=False))

        work_ids: dict[str, str] = {}
        missing_works: list[dict] = []
        for item in WORKS:
            if item.get("id"):
                work_id, will_create = resolve_work(token, item)
                work_ids[item["key"]] = work_id
            else:
                uri = item.get("uri")
                matches = common.find_resources_by_uri(token, uri) if uri else []
                if len(matches) > 1:
                    raise common.SafeFailure(
                        f"Multiple resources use URI {uri!r} for {item['key']}."
                    )
                if matches:
                    work_id, created = resolve_work(token, item)
                    work_ids[item["key"]] = work_id
                    will_create = False
                else:
                    labels = common.find_resources_by_exact_label(token, item["label"])
                    if len(labels) > 1:
                        raise common.SafeFailure(
                            f"Multiple exact-label resources for {item['key']}."
                        )
                    if labels:
                        candidate = labels[0]
                        candidate_id = candidate.get("id")
                        entity = common.get_json(
                            f"{ORKG_BASE}/api/resources/{candidate_id}",
                            headers=common.api_headers(token),
                        )
                        if (
                            entity.get("id") != candidate_id
                            or entity.get("label") != item["label"]
                            or (uri and entity.get("uri") not in (None, uri))
                        ):
                            raise common.SafeFailure(
                                f"Existing resource for {item['key']} conflicts with source identity."
                            )
                        work_ids[item["key"]] = candidate_id
                        will_create = False
                    else:
                        missing_works.append(item)
                        will_create = True
            print(json.dumps({
                "work": item["label"],
                "resource_id": work_ids.get(item["key"]),
                "will_create": will_create,
                "uri": item.get("uri"),
                "evidence_type": (
                    "footnote-only" if "Footnote-only citation" in item["evidence"]
                    else "bibliography"
                ),
            }, ensure_ascii=False))

        # Preflight that existing work-resource IDs cannot point at a formal DOI-paper
        # source by accident, and that no thesis Cites target is silently reclassified.
        for item in WORKS:
            work_id = work_ids.get(item["key"])
            if work_id and work_id in dio_cites_before:
                print(
                    f"INFO: {item['key']} already occurs in the later DIO Paper bibliography; "
                    "the same work can legitimately be cited by both works."
                )

        write_started = True

        created_authors: list[dict] = []
        for key in missing_authors:
            author = AUTHORS[key]
            person_id = common.post_entity(
                token,
                "resources",
                {
                    "label": author["label"],
                    "classes": [PERSON_CLASS],
                    "uri": author["uri"],
                },
                "R",
                f"Create Person resource {author['label']}",
            )
            entity = common.get_json(
                f"{ORKG_BASE}/api/resources/{person_id}",
                headers=common.api_headers(token),
            )
            if (
                entity.get("id") != person_id
                or entity.get("label") != author["label"]
                or entity.get("uri") != author["uri"]
                or PERSON_CLASS not in (entity.get("classes") or [])
            ):
                raise common.SafeFailure(
                    f"New Person resource for {author['label']} failed read-back."
                )
            author_ids[key] = person_id
            created_authors.append({
                "key": key, "resource_id": person_id, "label": author["label"]
            })

        created_works: list[dict] = []
        for item in missing_works:
            work_id = common.post_entity(
                token,
                "resources",
                {
                    "label": item["label"],
                    "classes": [PUBLICATION_CLASS],
                    "uri": item.get("uri"),
                },
                "R",
                f"Create thesis-cited source {item['key']}",
            )
            entity = common.get_json(
                f"{ORKG_BASE}/api/resources/{work_id}",
                headers=common.api_headers(token),
            )
            if (
                entity.get("id") != work_id
                or entity.get("label") != item["label"]
                or entity.get("uri") != item.get("uri")
                or PUBLICATION_CLASS not in (entity.get("classes") or [])
            ):
                raise common.SafeFailure(
                    f"New source resource {item['key']} failed exact identity/class read-back."
                )
            work_ids[item["key"]] = work_id
            created_works.append({
                "key": item["key"], "resource_id": work_id, "uri": item.get("uri")
            })

        citation_edges: list[dict] = []
        author_edges: list[dict] = []
        provenance_edges: list[dict] = []
        for item in WORKS:
            work_id = work_ids[item["key"]]
            citation_edges.append(
                ensure_edge(
                    token, THESIS_ID, CITES_PREDICATE, work_id,
                    f"Create Thesis Cites edge for {item['key']}"
                )
            )
            for author_key in item["authors"]:
                author_edges.append(
                    ensure_edge(
                        token, work_id, AUTHOR_PREDICATE, author_ids[author_key],
                        f"Create bibliographic author edge for {item['key']}"
                    )
                )
            provenance_edges.append(
                ensure_description(token, work_id, item["evidence"])
            )

        final_thesis_cites = exact_object_ids(get_all_statements(
            token, subject_id=THESIS_ID, predicate_id=CITES_PREDICATE
        ))
        expected_thesis_cites = thesis_cites_before | set(work_ids.values())
        if final_thesis_cites != expected_thesis_cites:
            raise common.SafeFailure(
                "Thesis formal Cites set did not match the additive reviewed source set."
            )

        final_dio_cites = exact_object_ids(get_all_statements(
            token, subject_id=DIO_PAPER_ID, predicate_id=CITES_PREDICATE
        ))
        if final_dio_cites != dio_cites_before:
            raise common.SafeFailure("Later DIO Paper's formal Cites set changed.")
        final_dio_contributions = exact_object_ids(get_all_statements(
            token, subject_id=DIO_PAPER_ID, predicate_id="P31"
        ))
        if final_dio_contributions != dio_contributions_before:
            raise common.SafeFailure("Later DIO Paper's Contribution set changed.")

        # Verify the thesis remains connected to its Contribution and DIO precursor.
        if THESIS_CONTRIBUTION_ID not in exact_object_ids(get_all_statements(
            token, subject_id=THESIS_ID, predicate_id="P31"
        )):
            raise common.SafeFailure("Thesis -> conceptual contribution edge is missing.")
        precursor_predicates = get_all_statements(
            token, subject_id=THESIS_CONTRIBUTION_ID, predicate_id="P234001"
        )
        if DIO_CONCEPT_ID not in exact_object_ids(precursor_predicates):
            raise common.SafeFailure("Thesis contribution -> DIO conceptual precursor edge is missing.")

        print("ORKG_THESIS_CITATION_ENRICHMENT_RESULT: SUCCESS")
        print(json.dumps({
            "thesis_id": THESIS_ID,
            "selected_source_count": len(WORKS),
            "formal_bibliography_source_count": sum(
                "Footnote-only citation" not in item["evidence"] for item in WORKS
            ),
            "footnote_only_source_count": sum(
                "Footnote-only citation" in item["evidence"] for item in WORKS
            ),
            "new_work_resources": created_works,
            "new_person_resources": created_authors,
            "cites_edges_added_or_reused": len(citation_edges),
            "author_edges_added_or_reused": len(author_edges),
            "source_provenance_annotations_added_or_reused": len(provenance_edges),
            "thesis_cites_total_after": len(final_thesis_cites),
            "later_dio_paper_cites_unchanged": len(final_dio_cites),
            "later_dio_paper_contributions_unchanged": len(final_dio_contributions),
            "thesis_contribution_preserved": True,
            "thesis_conceptual_precursor_relation_preserved": True,
            "scope_note": (
                "Selected primary and theoretically central works from the source bibliography "
                "and explicit footnotes; not an exhaustive transcription of all 71 bibliography entries."
            ),
            "verification": "READ_BACK_VERIFIED",
        }, ensure_ascii=False, indent=2))
        return 0

    except common.SafeFailure as exc:
        print(f"ORKG_THESIS_CITATION_ENRICHMENT_RESULT: FAILED — {exc}", file=sys.stderr)
        if write_started:
            print(
                "PRODUCTION_WRITE_STARTED: inspect Thesis Cites edges, source resource IDs, "
                "author identities and exact triples before any retry.",
                file=sys.stderr,
            )
        return 1
    except Exception as exc:
        print(
            "ORKG_THESIS_CITATION_ENRICHMENT_RESULT: FAILED — unexpected "
            f"{type(exc).__name__}; sensitive details omitted.",
            file=sys.stderr,
        )
        if write_started:
            print(
                "PRODUCTION_WRITE_STARTED: inspect Thesis Cites edges, source resource IDs, "
                "author identities and exact triples before any retry.",
                file=sys.stderr,
            )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

# [ORKG_WRITE] Add selected primary bibliography and footnote citations to the 2011 thesis.
