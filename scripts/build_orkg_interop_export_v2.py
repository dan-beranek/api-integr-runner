#!/usr/bin/env python3
"""Build a reproducible, source-pinned ORKG DIO/ODI RDF export v2."""
from __future__ import annotations
import argparse, csv, hashlib, json, shutil, subprocess, sys, zipfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse
import rdflib
from rdflib import Dataset, Graph, Literal, Namespace, URIRef
from rdflib.namespace import DCAT, DCTERMS, OWL, PROV, RDF, RDFS, SKOS, XSD
SCHEMA = Namespace("https://schema.org/")
ORKG_RESOURCE = Namespace("https://orkg.org/resource/")
ORKG_PREDICATE = Namespace("https://orkg.org/predicate/")
ORKG_STATEMENT = Namespace("https://orkg.org/statement/")
ORKG_LITERAL = Namespace("https://orkg.org/literal/")
DIO = Namespace("https://vocab.danielberanek.cz/dio-odi/export/#")
GRAPH_BASE = "https://vocab.danielberanek.cz/graphs/orkg-dio-odi-interop/"
XSD_TYPES = {"xsd:string":XSD.string,"xsd:anyURI":XSD.anyURI,"xsd:boolean":XSD.boolean,"xsd:integer":XSD.integer,"xsd:int":XSD.int,"xsd:long":XSD.long,"xsd:decimal":XSD.decimal,"xsd:float":XSD.float,"xsd:double":XSD.double,"xsd:date":XSD.date,"xsd:dateTime":XSD.dateTime}

class ExportError(RuntimeError): pass
def check(ok: bool, message: str) -> None:
    if not ok: raise ExportError(message)
def loadj(path: Path):
    try: return json.loads(path.read_text(encoding="utf-8"))
    except (OSError,json.JSONDecodeError) as e: raise ExportError(f"Cannot load {path}: {e}") from e
def writej(path: Path, obj) -> None:
    path.parent.mkdir(parents=True,exist_ok=True); path.write_text(json.dumps(obj,ensure_ascii=False,indent=2,sort_keys=True)+"\n",encoding="utf-8")
def digest(path: Path) -> str:
    h=hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""): h.update(b)
    return h.hexdigest()
def findone(root: Path, filename: str) -> Path:
    matches=list(root.rglob(filename)); check(len(matches)==1,f"Expected one {filename} in {root}, found {len(matches)}"); return matches[0]
def checkout(path: Path, commit: str, label: str) -> None:
    try: actual=subprocess.run(["git","-C",str(path),"rev-parse","HEAD"],check=True,capture_output=True,text=True).stdout.strip()
    except (OSError,subprocess.CalledProcessError) as e: raise ExportError(f"Cannot verify {label} checkout: {e}") from e
    check(actual==commit,f"{label} checkout mismatch: expected {commit}, got {actual}")
def load_inputs(a):
    p={"audit":findone(a.audit_dir,"graph.json"),"summary":findone(a.audit_dir,"summary.json"),"notes":findone(a.notes_dir,"skos-note-result.json"),"mf":findone(a.mf_dir,"orkg-dio-mf-import-result.json"),"skos":a.reference_model_dir/"vocabulary/dio-odi-skos.ttl","mapping":a.reference_model_dir/"integrations/orkg/concept-mapping.json","registry":a.reference_model_dir/"metadata/external-reception.json","metrics":a.dio_mf_dir/"data/metrics.json","methods":a.dio_mf_dir/"data/methods.json","mf_vocab":a.dio_mf_dir/"data/dio-mf-vocabulary.json"}
    for x in p.values(): check(x.is_file(),f"Missing source input: {x}")
    return {k:(loadj(v) if k!="skos" else v) for k,v in p.items()}

def validate_audit(g, summary):
    check(summary.get("truncated") is False and g.get("traversal",{}).get("truncated") is False,"ORKG audit is truncated")
    nodes={x["id"]:x for x in g.get("nodes",[])}; stmts={x["id"]:x for x in g.get("statements",[])}; raw=g.get("raw_statements",[]); rawmap={x["id"]:x for x in raw}
    check(len(nodes)==len(g.get("nodes",[])),"Duplicate node IDs")
    check(len(stmts)==len(g.get("statements",[])),"Duplicate Statement IDs")
    check(len(raw)==len(rawmap) and set(stmts)==set(rawmap),"Raw Statement snapshots are not one-to-one")
    check(len(nodes)==summary.get("node_count") and len(stmts)==summary.get("statement_count"),"Audit summary counts mismatch graph payload")
    for sid,s in stmts.items():
        for key in ("subject","predicate","object"): check(s.get(key) in nodes,f"{sid}: missing {key} node {s.get(key)}")
    return nodes,stmts

def validate_notes(n, nodes, stmts, cfg):
    exp={"scope_note":("P232022","http://www.w3.org/2004/02/skos/core#scopeNote"),"history_note":("P232023","http://www.w3.org/2004/02/skos/core#historyNote")}
    check(n.get("mode")=="production_apply" and n.get("production_writes_performed") is True and n.get("verification")=="VERIFIED","SKOS production note result not VERIFIED")
    check((n.get("note_count"),n.get("scope_note_count"),n.get("history_note_count"))==(10,7,3),"Expected 10 notes: 7 scopeNote + 3 historyNote")
    check((n.get("created_literal_count"),n.get("created_statement_count"),n.get("reused_literal_count"),n.get("reused_statement_count"))==(10,10,0,0),"Unexpected note Literal/Statement create or reuse counts")
    check(n.get("reference_model_commit")==cfg["inputs"]["skos_note_publication"]["reference_model_commit"] and n.get("mapping_registry_version")==cfg["expected"]["mapping_registry_version"] and n.get("vocabulary_version")==cfg["expected"]["vocabulary_version"],"SKOS note publication source pin or vocabulary version mismatch")
    for key,(pid,uri) in exp.items():
        p=n.get("predicate_results",{}).get(key,{})
        check((p.get("predicate_id"),p.get("uri"),p.get("status"))==(pid,uri,"verified_exact_uri"),f"{key} exact external URI verification failed")
        check(pid in nodes and nodes[pid].get("entity_type")=="predicate",f"Missing Predicate {pid}")
        edges=[s for s in stmts.values() if s["subject"]==pid and nodes[s["predicate"]].get("label","").lower()=="same as"]
        check(len(edges)==1,f"Expected one ORKG SAME_AS edge for {pid}")
        obj=nodes[edges[0]["object"]]; check((obj.get("entity_type"),obj.get("datatype"),obj.get("label"))==("literal","xsd:anyURI",uri),f"Invalid SAME_AS xsd:anyURI for {pid}")
    candidates=n.get("candidates",[]); results=n.get("statement_results",[]); by_subject={x["subject_id"]:x for x in candidates}
    check(len(candidates)==10 and len(results)==10 and len(by_subject)==10,"Note candidate/result inventory mismatch")
    literals=set(); statements=set()
    for row in results:
        sid,lid,sub=row.get("statement_id"),row.get("literal_id"),row.get("subject_id")
        check(sid in stmts and lid in nodes,f"Missing note Statement/Literal {sid}/{lid}")
        check(sid not in statements and lid not in literals,"Duplicate note Statement or Literal ID")
        statements.add(sid); literals.add(lid); c=by_subject.get(sub); check(c is not None,f"Unexpected note subject {sub}")
        pid=exp[c["property_key"]][0]; s=stmts[sid]; l=nodes[lid]
        check((s["subject"],s["predicate"],s["object"])==(sub,pid,lid),f"Wrong edge for note {sid}")
        check((l.get("entity_type"),l.get("datatype"),l.get("label"))==("literal","xsd:string",c["value"]),f"Wrong note Literal {lid}")
        check(row.get("created_in_this_run") is True,f"Note Statement {sid} not created in approved batch")
    check(literals==set(n.get("created_literal_ids",[])) and statements==set(n.get("created_statement_ids",[])),"Created note IDs mismatch result rows")
    return {"scope_note_predicate":"P232022","history_note_predicate":"P232023","scope_notes":7,"history_notes":3,"literal_ids":sorted(literals),"statement_ids":sorted(statements),"approval_reference":n.get("approval_reference"),"source_reference_model_commit":n.get("reference_model_commit")}

def validate_sources(d,g,summary,cfg,a):
    checkout(a.reference_model_dir,cfg["inputs"]["reference_model"]["commit"],"Reference Model")
    checkout(a.dio_mf_dir,cfg["inputs"]["dio_mf_source"]["commit"],"DIO-MF")
    nodes,stmts=validate_audit(g,summary); note_report=validate_notes(d["notes"],nodes,stmts,cfg); e=cfg["expected"]
    mp=d["mapping"]; check(mp.get("registry_version")==e["mapping_registry_version"] and mp.get("vocabulary",{}).get("version")==e["vocabulary_version"],"DIO/ODI mapping/vocabulary version mismatch")
    rows=mp.get("concept_mappings",[]); check(len(rows)==e["dio_odi_concept_count"]==40,"Expected 40 concept mappings")
    check(all(x.get("status")=="verified" for x in rows),"Unverified concept mapping")
    check(len({x.get("concept_uri") for x in rows})==40 and len({x.get("orkg_resource_id") for x in rows})==40,"Duplicate concept or ORKG mapping identity")
    for x in rows: check(x["orkg_resource_id"] in nodes and nodes[x["orkg_resource_id"]].get("entity_type")=="resource",f"Missing mapped ORKG Resource {x['orkg_resource_id']}")
    skos=Graph(); skos.parse(d["skos"],format="turtle"); concepts=set(skos.subjects(RDF.type,SKOS.Concept))
    check(concepts=={URIRef(x["concept_uri"]) for x in rows},"SKOS concept inventory does not equal 40-row mapping")
    for x in rows: check(x["preferred_label"] in {str(v) for v in skos.objects(URIRef(x["concept_uri"]),SKOS.prefLabel)},f"SKOS preferred label mismatch: {x['concept_uri']}")
    registry=d["registry"]; check(registry.get("registry_version")==e["external_reception_registry_version"],"External Reception version mismatch")
    registry_rows=[x for x in registry.get("entries",[]) if x.get("category")=="registry-interoperability"]
    check(len(registry_rows)==e["registry_record_count"]==5 and len({x.get("id") for x in registry_rows})==5,"Expected five unique registry interoperability records")
    mf=d["mf"]; source=mf.get("source",{}); check(mf.get("mode")=="written_and_readback_verified","DIO-MF ORKG import is not read-back verified")
    check(source.get("repository")==cfg["inputs"]["dio_mf_source"]["repository"] and source.get("commit")==cfg["inputs"]["dio_mf_source"]["commit"],"DIO-MF source commit mismatch")
    for key in ("metric_catalogue_version","method_catalogue_version","application_vocabulary_version"): check(source.get(key)==e[key],f"DIO-MF {key} mismatch")
    metrics,methods=mf.get("metrics",[]),mf.get("methods",[]); ms=d["metrics"].get("metrics",[]); hs=d["methods"].get("methods",[])
    check((len(metrics),len(methods))==(e["metric_count"],e["method_count"])==(12,12),"Expected 12 metrics and 12 methods")
    check({x["id"] for x in ms}=={x["metric_id"] for x in metrics} and {x["id"] for x in hs}=={x["method_id"] for x in methods},"DIO-MF source catalogue IDs mismatch import result")
    mf_sids=set(); mf_rids=set()
    for m in metrics:
        rid=m["orkg_resource_id"]; check(rid in nodes and nodes[rid].get("entity_type")=="resource",f"Missing metric Resource {rid}"); mf_rids.add(rid)
        mf_sids.update((m.get("literal_statement_ids") or {}).values())
        for link in m.get("method_links",[])+m.get("related_metric_links",[]):
            check(link.get("statement_id") in stmts and link.get("resource_id") in nodes,f"Missing DIO-MF relation edge/resource {link}"); mf_sids.add(link["statement_id"])
    for m in methods:
        rid=m["orkg_resource_id"]; check(rid in nodes and nodes[rid].get("entity_type")=="resource",f"Missing method Resource {rid}"); mf_rids.add(rid); mf_sids.update((m.get("literal_statement_ids") or {}).values())
    check(None not in mf_sids and mf_sids<=set(stmts),"DIO-MF source Statement references are absent from final audit")
    check(len(mf_sids)==mf.get("summary",{}).get("statements_verified")==167,"DIO-MF verified Statement count does not reconcile")
    check(mf.get("summary",{}).get("method_usage_links")==21 and mf.get("summary",{}).get("related_metric_links")==44,"DIO-MF relation counts mismatch")
    for key,pid in mf.get("vocabulary",{}).get("predicates",{}).items(): check(pid in nodes and nodes[pid].get("entity_type")=="predicate",f"Missing DIO-MF Predicate {key} ({pid})")
    individual=list((a.dio_mf_dir/"data/metrics").glob("*.json")); check(len(individual)==12,f"Expected 12 individual metric files, found {len(individual)}")
    by_slug={p.stem:loadj(p) for p in individual}
    for m in metrics:
        source_metric=next(x for x in ms if x["id"]==m["metric_id"]); slug=source_metric["slug"]
        check(slug in by_slug and by_slug[slug].get("id")==m["metric_id"],f"Individual metric file missing/mismatched: {slug}")
        expected_uri=f"https://github.com/{source['repository']}/blob/{source['commit']}/data/metrics/{slug}.json"
        check(m.get("source_uri")==expected_uri,f"Metric source URI is not immutable/pinned: {m['metric_id']}")
    return {"audit_nodes":len(nodes),"audit_statements":len(stmts),"visited_resources":summary["visited_resource_ids"],"seed_count":summary["seed_count"],"truncated":False,"concepts":len(concepts),"verified_mappings":len(rows),"registry_records":len(registry_rows),"metrics":len(metrics),"methods":len(methods),"dio_mf_unique_resources":len(mf_rids),"dio_mf_statement_references":len(mf_sids),"note_publication":note_report}

def node_uri(i,nodes):
    kind=nodes[i]["entity_type"]
    if kind=="resource": return URIRef(str(ORKG_RESOURCE[i]))
    if kind=="predicate": return URIRef(str(ORKG_PREDICATE[i]))
    if kind=="literal": return URIRef(str(ORKG_LITERAL[i]))
    raise ExportError(f"Unknown ORKG entity type for {i}: {kind}")
def rdf_literal(i,nodes):
    n=nodes[i]; dt=n.get("datatype"); datatype=XSD_TYPES.get(dt) or (URIRef(dt) if dt and dt.startswith(("http://","https://")) else None)
    check(not dt or datatype is not None,f"Unsupported ORKG datatype {dt} for {i}")
    return Literal(n.get("label",""),datatype=datatype)
def add_orkg(ds,g):
    ag=ds.graph(URIRef(GRAPH_BASE+"orkg-assertions")); pg=ds.graph(URIRef(GRAPH_BASE+"orkg-provenance")); nodes={x["id"]:x for x in g["nodes"]}; raw={x["id"]:x for x in g["raw_statements"]}; counts=Counter()
    for s in g["statements"]:
        subj=node_uri(s["subject"],nodes); pred=node_uri(s["predicate"],nodes); obj=rdf_literal(s["object"],nodes) if nodes[s["object"]]["entity_type"]=="literal" else node_uri(s["object"],nodes)
        ag.add((subj,pred,obj)); counts[(subj,pred,obj)]+=1; uri=URIRef(str(ORKG_STATEMENT[s["id"]]))
        for triple in ((uri,RDF.type,RDF.Statement),(uri,RDF.subject,subj),(uri,RDF.predicate,pred),(uri,RDF.object,obj),(uri,DCTERMS.identifier,Literal(s["id"])),(uri,DIO.sourceStatementId,Literal(s["id"])),(uri,DIO.rawStatementJSON,Literal(json.dumps(raw[s["id"]],ensure_ascii=False,sort_keys=True)))): pg.add(triple)
        if s.get("created_at"): pg.add((uri,DCTERMS.created,Literal(s["created_at"],datatype=XSD.dateTime)))
        if s.get("created_by"): pg.add((uri,PROV.wasAttributedTo,Literal(s["created_by"])))
    for n in g["nodes"]:
        uri=node_uri(n["id"],nodes)
        for t in ((uri,RDF.type,DIO.ORKGNodeSnapshot),(uri,DIO.orkgEntityId,Literal(n["id"])),(uri,DIO.entityType,Literal(n["entity_type"])),(uri,DIO.rawNodeJSON,Literal(json.dumps(n,ensure_ascii=False,sort_keys=True)))): pg.add(t)
        if n.get("label") is not None: pg.add((uri,RDFS.label,Literal(n["label"])))
        if n.get("datatype"): pg.add((uri,DIO.datatype,Literal(n["datatype"])))
        if n.get("created_at"): pg.add((uri,DCTERMS.created,Literal(n["created_at"],datatype=XSD.dateTime)))
        if n.get("created_by"): pg.add((uri,PROV.wasAttributedTo,Literal(n["created_by"])))
        for c in n.get("classes",[]): pg.add((uri,DIO.orkgClassLabel,Literal(c)))
    return {"assertion_triples":len(ag),"source_statements":len(g["statements"]),"provenance_statements":len(g["statements"]),"raw_statement_snapshots":len(raw),"source_node_snapshots":len(nodes),"duplicate_assertions_collapsed_by_rdf_set_semantics":sum(v-1 for v in counts.values() if v>1)}

def add_crosswalk(graph,path,mapping):
    src=Graph(); src.parse(path,format="turtle")
    for t in src: graph.add(t)
    graph.add((URIRef(mapping["vocabulary"]["concept_scheme_uri"]),DIO.crosswalkSource,Literal("DIO/ODI–ORKG Concept Mapping Registry")))
    for x in mapping["concept_mappings"]:
        c=URIRef(x["concept_uri"]); r=URIRef(x["orkg_resource_uri"])
        graph.add((c,DIO.hasORKGResource,r)); graph.add((c,DIO.orkgResourceId,Literal(x["orkg_resource_id"]))); graph.add((c,DIO.crosswalkStatus,Literal(x["status"])))
        if x.get("verified_at"): graph.add((c,DIO.verifiedAt,Literal(x["verified_at"],datatype=XSD.date)))
    return len(mapping["concept_mappings"])
def add_registry(graph,registry,scheme):
    rows=[x for x in registry.get("entries",[]) if x.get("category")=="registry-interoperability"]
    for x in rows:
        url=x.get("url"); check(isinstance(url,str) and urlparse(url).scheme in {"http","https"},f"Invalid registry URL {url}"); u=URIRef(url)
        graph.add((u,RDF.type,DCAT.CatalogRecord)); graph.add((u,DCTERMS.identifier,Literal(x["id"]))); graph.add((u,DIO.registryRecordAbout,scheme)); graph.add((u,DIO.rawRegistryRecordJSON,Literal(json.dumps(x,ensure_ascii=False,sort_keys=True))))
        if x.get("title"): graph.add((u,DCTERMS.title,Literal(x["title"])))
        for k in ("relation_type","status","review_status","evidence_type"):
            if x.get(k): graph.add((u,DIO[k],Literal(str(x[k]))))
    return rows
def add_mf(graph,mf,metrics_src,methods_src,vocab):
    base=vocab.get("namespace","https://method.danielberanek.cz/dio-mf/").rstrip("#"); base=base if base.endswith("/") else base+"/"; term=lambda x:URIRef(base+"#"+x); ontology=URIRef(vocab.get("ontology_uri",base))
    graph.add((ontology,RDF.type,OWL.Ontology)); graph.add((ontology,DCTERMS.title,Literal(vocab.get("title","DIO Measurement Methodology Vocabulary")))); graph.add((ontology,OWL.versionInfo,Literal(vocab.get("vocabulary_version",""))))
    predmap=mf.get("vocabulary",{}).get("predicates",{}); expected_predicates={"hasMetricSpecification":"P232000","hasSpecificationStatus":"P232001","usesMethod":"P232002","relatedMetric":"P232003"}; check(predmap==expected_predicates and mf.get("vocabulary",{}).get("metric_specification_class")=="C164000","Unexpected DIO-MF ORKG vocabulary mapping")
    for x in vocab.get("terms",[]):
        u=term(x["id"]); kind=x.get("kind")
        if kind=="class": graph.add((u,RDF.type,OWL.Class))
        elif kind=="object_property": graph.add((u,RDF.type,OWL.ObjectProperty))
        elif kind=="datatype_property": graph.add((u,RDF.type,OWL.DatatypeProperty))
        graph.add((u,RDFS.label,Literal(x.get("label",x["id"]))))
        if x.get("definition"): graph.add((u,RDFS.comment,Literal(x["definition"])))
        oid=mf.get("vocabulary",{}).get("metric_specification_class") if x["id"]=="MetricSpecification" else predmap.get(x["id"])
        if oid:
            ref=URIRef(f"https://orkg.org/class/{oid}") if str(oid).startswith("C") else URIRef(str(ORKG_PREDICATE[oid]))
            graph.add((u,DIO.representedInORKG,ref)); graph.add((u,DIO.orkgEntityId,Literal(oid)))
    parent=mf.get("anchors",{}).get("parent_resource",{}).get("id")
    if parent: graph.add((ontology,DIO.orkgMethodologyResource,URIRef(str(ORKG_RESOURCE[parent]))))
    mets={x["id"]:x for x in metrics_src.get("metrics",[])}; meths={x["id"]:x for x in methods_src.get("methods",[])}
    mu={x["method_id"]:URIRef(x["canonical_uri"]) for x in mf["methods"]}; xu={x["metric_id"]:URIRef(x["source_uri"]) for x in mf["metrics"]}; rows=[]
    for x in mf["methods"]:
        mid=x["method_id"]; src=meths[mid]; u=mu[mid]; graph.add((u,RDF.type,SCHEMA.DefinedTerm)); graph.add((u,RDFS.label,Literal(x.get("label",src.get("name",mid))))); graph.add((u,DCTERMS.identifier,Literal(mid))); graph.add((u,DIO.representedInORKG,URIRef(str(ORKG_RESOURCE[x["orkg_resource_id"]])))); graph.add((u,DIO.orkgResourceId,Literal(x["orkg_resource_id"])))
        if src.get("description"): graph.add((u,DCTERMS.description,Literal(src["description"])))
        if src.get("category"): graph.add((u,SCHEMA.category,Literal(src["category"])))
        sids=sorted((x.get("literal_statement_ids") or {}).values())
        for sid in sids: graph.add((u,DIO.orkgSourceStatement,URIRef(str(ORKG_STATEMENT[sid]))))
        rows.append({"kind":"method","identifier":mid,"label":x.get("label",src.get("name",mid)),"canonical_uri":str(u),"orkg_resource_id":x["orkg_resource_id"],"orkg_resource_uri":str(ORKG_RESOURCE[x["orkg_resource_id"]]),"source_statement_ids":sids})
    for x in mf["metrics"]:
        mid=x["metric_id"]; src=mets[mid]; u=xu[mid]; graph.add((u,RDF.type,term("MetricSpecification"))); graph.add((u,RDFS.label,Literal(x.get("label",src.get("name",mid))))); graph.add((u,DCTERMS.identifier,Literal(mid))); graph.add((u,DIO.representedInORKG,URIRef(str(ORKG_RESOURCE[x["orkg_resource_id"]])))); graph.add((u,DIO.orkgResourceId,Literal(x["orkg_resource_id"]))); graph.add((u,SCHEMA.url,URIRef(x["page_url"])))
        if x.get("status"): graph.add((u,term("hasSpecificationStatus"),Literal(x["status"])))
        if src.get("summary"): graph.add((u,DCTERMS.description,Literal(src["summary"])))
        sids=list((x.get("literal_statement_ids") or {}).values())
        for link in x.get("method_links",[]): graph.add((u,term("usesMethod"),mu[link["method_id"]])); sids.append(link["statement_id"])
        for link in x.get("related_metric_links",[]): graph.add((u,term("relatedMetric"),xu[link["metric_id"]])); sids.append(link["statement_id"])
        sids=sorted(sids)
        for sid in sids: graph.add((u,DIO.orkgSourceStatement,URIRef(str(ORKG_STATEMENT[sid]))))
        rows.append({"kind":"metric","identifier":mid,"label":x.get("label",src.get("name",mid)),"canonical_uri":str(u),"page_url":x["page_url"],"status":x.get("status"),"orkg_resource_id":x["orkg_resource_id"],"orkg_resource_uri":str(ORKG_RESOURCE[x["orkg_resource_id"]]),"source_statement_ids":sids})
    return rows

def serialize_dataset(ds,out):
    rd=out/"rdf"; gd=rd/"graphs"; gd.mkdir(parents=True,exist_ok=True); trig=ds.serialize(format="trig",encoding="utf-8"); nq=ds.serialize(format="nquads",encoding="utf-8")
    (rd/"orkg-dio-odi-interop.trig").write_bytes(trig); (rd/"orkg-dio-odi-interop.nq").write_bytes(nq)
    contexts=sorted([g for g in ds.graphs() if len(g)],key=lambda g:str(g.identifier)); union=Graph(); counts={}
    for g in contexts:
        name=str(g.identifier).rsplit("/",1)[-1]; counts[name]=len(g)
        for t in g: union.add(t)
        (gd/f"{name}.ttl").write_bytes(g.serialize(format="turtle",encoding="utf-8"))
    flats={"ttl":union.serialize(format="turtle",encoding="utf-8"),"nt":union.serialize(format="nt",encoding="utf-8"),"jsonld":union.serialize(format="json-ld",encoding="utf-8")}
    for ext,b in flats.items(): (rd/f"orkg-dio-odi-interop.{ext}").write_bytes(b)
    a,b=Dataset(),Dataset(); a.parse(data=trig,format="trig"); b.parse(data=nq,format="nquads")
    expected={(s,p,o,str(g.identifier)) for g in contexts for s,p,o in g}
    q=lambda d:{(s,p,o,str(g)) for s,p,o,g in d.quads((None,None,None,None))}
    check(q(a)==expected,"TriG round-trip changed named-graph boundaries"); check(q(b)==expected,"N-Quads round-trip changed named-graph boundaries")
    for ext,fmt in (("ttl","turtle"),("nt","nt"),("jsonld","json-ld")):
        g=Graph(); g.parse(data=flats[ext],format=fmt); check(set(g)==set(union),f"Flattened {ext} round-trip mismatch")
    check(len(contexts)==6,f"Expected six named graphs, found {len(contexts)}")
    return {"named_graphs":6,"named_graph_triple_counts":counts,"named_graph_triples":sum(counts.values()),"flattened_union_triples":len(union),"dataset_quads":len(expected),"roundtrip":"passed"}

def write_crosswalk_csv(path: Path, rows: list[dict]) -> None:
    fields = list(dict.fromkeys(key for row in rows for key in row))
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        if fields:
            writer.writeheader()
            writer.writerows(rows)

def copy_and_crosswalks(out,d,a,cfg_path,requirements):
    src=out/"source-inputs"
    sources={
      "orkg-audit/graph.json":a.audit_dir/"graph.json",
      "orkg-audit/summary.json":a.audit_dir/"summary.json",
      "orkg-publication/skos-note-result.json":a.notes_dir/"skos-note-result.json",
      "dio-mf-orkg-import/orkg-dio-mf-import-result.json":a.mf_dir/"orkg-dio-mf-import-result.json",
      "reference-model/vocabulary/dio-odi-skos.ttl":a.reference_model_dir/"vocabulary/dio-odi-skos.ttl",
      "reference-model/integrations/orkg/concept-mapping.json":a.reference_model_dir/"integrations/orkg/concept-mapping.json",
      "reference-model/metadata/external-reception.json":a.reference_model_dir/"metadata/external-reception.json",
      "dio-measurement-framework/data/metrics.json":a.dio_mf_dir/"data/metrics.json",
      "dio-measurement-framework/data/methods.json":a.dio_mf_dir/"data/methods.json",
      "dio-measurement-framework/data/dio-mf-vocabulary.json":a.dio_mf_dir/"data/dio-mf-vocabulary.json",
    }
    for rel,source in sources.items():
        dest=src/rel; dest.parent.mkdir(parents=True,exist_ok=True); shutil.copy2(source,dest)
    config_copy=src/"build-config/orkg-export-v2.json"; config_copy.parent.mkdir(parents=True,exist_ok=True); shutil.copy2(cfg_path,config_copy); shutil.copytree(a.dio_mf_dir/"data/metrics",src/"dio-measurement-framework/data/metrics",dirs_exist_ok=True)
    sc=out/"source-code"; sc.mkdir(); shutil.copy2(Path(__file__),sc/"build_orkg_interop_export_v2.py"); shutil.copy2(requirements,sc/"requirements-export.txt"); shutil.copy2(cfg_path,sc/"orkg-export-v2.json")
    m=d["mapping"]["concept_mappings"]; registry=[x for x in d["registry"].get("entries",[]) if x.get("category")=="registry-interoperability"]
    identity=[{"concept_uri":x["concept_uri"],"preferred_label":x["preferred_label"],"orkg_resource_id":x["orkg_resource_id"],"orkg_resource_uri":x["orkg_resource_uri"],"status":x["status"],"verified_at":x.get("verified_at"),"source_artifacts":x.get("source_artifacts",[])} for x in m]
    cross=out/"crosswalks"; cross.mkdir()
    writej(cross/"identity-crosswalk.json",identity); writej(cross/"dio-mf-crosswalk.json",d["mf_crosswalk"]); writej(cross/"registry-records.json",registry)
    for name,rows in (("identity-crosswalk",identity),("dio-mf-crosswalk",d["mf_crosswalk"])):
        prepared=[{k:(json.dumps(v,ensure_ascii=False,sort_keys=True) if isinstance(v,(list,dict)) else v) for k,v in row.items()} for row in rows]
        write_crosswalk_csv(cross/f"{name}.csv",prepared)

def build(a):
    cfg=loadj(a.config); d=load_inputs(a); g=d["audit"]; summary=d["summary"]; stats=validate_sources(d,g,summary,cfg,a)
    name=f"orkg-dio-odi-interop-v{cfg['export_version']}"; out=a.output_dir/name
    if out.exists(): shutil.rmtree(out)
    out.mkdir(parents=True); ds=Dataset(); names=["orkg-assertions","orkg-provenance","identity-crosswalk","registry-records","dio-mf-identities","export-metadata"]; graphs={x:ds.graph(URIRef(GRAPH_BASE+x)) for x in names}
    orkg=add_orkg(ds,g); concepts=add_crosswalk(graphs["identity-crosswalk"],d["skos"],d["mapping"]); scheme=URIRef(d["mapping"]["vocabulary"]["concept_scheme_uri"]); registry=add_registry(graphs["registry-records"],d["registry"],scheme); mfrows=add_mf(graphs["dio-mf-identities"],d["mf"],d["metrics"],d["methods"],d["mf_vocab"]); d["mf_crosswalk"]=mfrows
    meta=graphs["export-metadata"]; dsuri=URIRef("https://vocab.danielberanek.cz/exports/orkg-dio-odi-interop/"+cfg["export_version"]); meta.add((dsuri,RDF.type,DCAT.Dataset)); meta.add((dsuri,DCTERMS.title,Literal("DIO/ODI ORKG Interoperability Export"))); meta.add((dsuri,DCTERMS.issued,Literal(datetime.now(timezone.utc).date().isoformat(),datatype=XSD.date)))
    meta.add((dsuri,DIO.exportVersion,Literal(cfg["export_version"])))
    for k,label in (("orkg_audit","orkgAuditRunId"),("skos_note_publication","skosNotePublicationRunId"),("dio_mf_import","dioMfImportRunId")): meta.add((dsuri,DIO[label],Literal(str(cfg["inputs"][k]["run_id"]))))
    for key,val in (("vocabularyVersion",cfg["expected"]["vocabulary_version"]),("mappingRegistryVersion",cfg["expected"]["mapping_registry_version"]),("externalReceptionRegistryVersion",cfg["expected"]["external_reception_registry_version"])): meta.add((dsuri,DIO[key],Literal(val)))
    for key,val in (("orkgNodeCount",stats["audit_nodes"]),("orkgStatementCount",stats["audit_statements"]),("canonicalConceptCount",concepts),("metricCount",stats["metrics"]),("methodCount",stats["methods"]),("registryRecordCount",len(registry))): meta.add((dsuri,DIO[key],Literal(val,datatype=XSD.integer)))
    rdfstats=serialize_dataset(ds,out); copy_and_crosswalks(out,d,a,a.config,a.requirements)
    (out/"README.md").write_text("# DIO/ODI ORKG Interoperability Export v"+cfg["export_version"]+"\n\nCanonical dataset: rdf/orkg-dio-odi-interop.trig (six named graphs) and equivalent N-Quads. Flattened TTL/NT/JSON-LD are union convenience views and lose named-graph boundaries. Individual graph Turtle serializations are in rdf/graphs/.\n\nNamed graphs: orkg-assertions; orkg-provenance (stable ORKG Statement IDs, raw Statement JSON and distinct node snapshots); identity-crosswalk (canonical SKOS and 40 verified ORKG resource mappings); registry-records (five whole-vocabulary records); dio-mf-identities (12 metrics and 12 methods with ORKG and source Statement references); export-metadata (run and source pins).\n\nORKG SAME_AS Predicate-to-xsd:anyURI Literal bindings are preserved as ORKG external identifier metadata. They are not owl:sameAs or owl:equivalentProperty. DIO/ODI mappings use an export crosswalk property and do not assert formal OWL equivalence. scopeNote and historyNote stay distinct; note Literals retain ORKG xsd:string projection. DIO-MF remains a separate application vocabulary.\n\nmanifest.json, validation-report.json and checksums.sha256 provide source pins, exact IDs, counts, validation outcomes and integrity hashes. source-inputs/ contains input artifacts and pinned files; source-code/ contains the builder, config and dependency pin. No single licence is inferred for the aggregate package; consult each source's licence and provenance.\n",encoding="utf-8")
    validation={"status":"passed","source_validation":stats,"orkg_provenance":orkg,"rdf_validation":rdfstats,"checks":{"final_audit_non_truncated":True,"forty_verified_concept_mappings":True,"scope_history_exact_uri_bindings":True,"ten_note_assertions_readback_verified":True,"all_dio_mf_statement_refs_in_audit":True,"raw_source_statement_snapshots_preserved":True,"six_named_graphs_and_serialization_roundtrips":True}}
    writej(out/"validation-report.json",validation); inputs={"audit":cfg["inputs"]["orkg_audit"],"audit_generated_at":summary["generated_at"],"notes":cfg["inputs"]["skos_note_publication"],"dio_mf_import":cfg["inputs"]["dio_mf_import"],"reference_model":cfg["inputs"]["reference_model"],"dio_mf_source":cfg["inputs"]["dio_mf_source"]}; writej(out/"build-inputs.json",inputs)
    filehash={p.relative_to(out).as_posix():digest(p) for p in sorted(out.rglob("*")) if p.is_file()}
    manifest={"schema":"dio-odi-orkg-interoperability-export/2.0.0","export_version":cfg["export_version"],"generated_at":datetime.now(timezone.utc).isoformat(timespec="seconds"),"dataset_uri":str(dsuri),"sources":inputs,"source_versions":cfg["expected"],"counts":{"orkg_nodes":stats["audit_nodes"],"orkg_statements":stats["audit_statements"],"orkg_visited_resources":stats["visited_resources"],"assertion_triples":orkg["assertion_triples"],"provenance_statements":orkg["provenance_statements"],"raw_statement_snapshots":orkg["raw_statement_snapshots"],"source_node_snapshots":orkg["source_node_snapshots"],"duplicate_assertions_collapsed":orkg["duplicate_assertions_collapsed_by_rdf_set_semantics"],"dio_odi_concepts":concepts,"scope_notes":7,"history_notes":3,"registry_records":len(registry),"dio_mf_metrics":stats["metrics"],"dio_mf_methods":stats["methods"],"dio_mf_statement_references":stats["dio_mf_statement_references"]},"note_publication":stats["note_publication"],"named_graphs":rdfstats["named_graph_triple_counts"],"file_sha256":filehash,"builder":{"repository":cfg["repository"],"rdflib_version":rdflib.__version__}}
    writej(out/"manifest.json",manifest)
    (out/"checksums.sha256").write_text("".join(f"{digest(p)}  {p.relative_to(out).as_posix()}\n" for p in sorted(out.rglob("*")) if p.is_file() and p.name!="checksums.sha256"),encoding="utf-8")
    a.output_dir.mkdir(parents=True,exist_ok=True); archive=a.output_dir/f"{name}.zip"
    with zipfile.ZipFile(archive,"w",zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for p in sorted(out.rglob("*")):
            if p.is_file(): z.write(p,arcname=f"{name}/{p.relative_to(out).as_posix()}")
    (a.output_dir/f"{name}.zip.sha256").write_text(f"{digest(archive)}  {archive.name}\n",encoding="utf-8")
    print(json.dumps({"status":"validated","archive":str(archive),"archive_sha256":digest(archive),"validation":validation},ensure_ascii=False,indent=2)); return archive

def args():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument("--config",type=Path,default=Path("config/orkg-export-v2.json")); p.add_argument("--audit-dir",type=Path,required=True); p.add_argument("--notes-dir",type=Path,required=True); p.add_argument("--mf-dir",type=Path,required=True); p.add_argument("--reference-model-dir",type=Path,required=True); p.add_argument("--dio-mf-dir",type=Path,required=True); p.add_argument("--output-dir",type=Path,default=Path("dist")); p.add_argument("--requirements",type=Path,default=Path("requirements-export.txt")); return p.parse_args()
if __name__=="__main__":
    try: build(args())
    except ExportError as e: print(f"EXPORT BLOCKED: {e}",file=sys.stderr); sys.exit(2)
