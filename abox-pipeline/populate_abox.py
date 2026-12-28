#!/usr/bin/env python3
"""
ABox Auto-Population Script
Reads activities.jsonl (parsed from OpenTelemetry traces) and the TBox from
big-onto-fixed.owx, then generates a fully populated ontology file.

Usage:
    python populate_abox.py --activities activities.jsonl --tbox big-onto-fixed.owx --output populated.owx
"""

import json
import uuid
import argparse
import re


# ── Namespaces (from your ontology) ──────────────────────────────────────────
NS_ACTIVITY  = "http://www.semanticweb.org/noor/ontologies/2024/extended-activity#"
NS_TEMPORAL  = "http://www.semanticweb.org/noori/ontologies/2024/TemporalOntology#"
NS_JSON      = "http://www.semanticweb.org/noori/ontologies/2024/JsonOnto#"
NS_UUID_BASE = "http://www.semanticweb.org/aklen/ontologies/2021/1/activity#"


def make_uuid():
    return str(uuid.uuid4()).replace("-", "_")


def ts_to_ind(name):
    """'ts_basic_service_GET' -> 'ind_basic_service_GET'"""
    if name.startswith("ts_"):
        return "ind_" + name[3:]
    return "ind_" + name


def extract_service_name(activity_name):
    """'ts_basic_service_GET' -> 'basic_service'"""
    name = activity_name[3:] if activity_name.startswith("ts_") else activity_name
    match = re.match(r"^(.+?_service)", name)
    return match.group(1) if match else name


def service_class_name(service_name):
    """'basic_service' -> 'basic-service'"""
    return service_name.replace("_", "-")


def operation_name(activity_name, service_name):
    """'ts_basic_service_GET', 'basic_service' -> 'GET'"""
    name = activity_name[3:] if activity_name.startswith("ts_") else activity_name
    prefix = service_name + "_"
    return name[len(prefix):] if name.startswith(prefix) else name


def xml_comment(text):
    return f"\n\n    <!-- {text} -->\n\n"


def gen_service_individual(svc_name, operation_activities):
    ind_name = f"ind_{svc_name}"
    cls_name = service_class_name(svc_name)
    lines = [
        xml_comment(f"{NS_ACTIVITY}{ind_name}"),
        f'    <owl:NamedIndividual rdf:about="{NS_ACTIVITY}{ind_name}">',
        f'        <rdf:type rdf:resource="{NS_ACTIVITY}Service"/>',
        f'        <rdf:type rdf:resource="{NS_ACTIVITY}{cls_name}"/>',
    ]
    for act_ind_name in sorted(operation_activities):
        lines.append(f'        <extended-activity:hasFunction rdf:resource="{NS_ACTIVITY}{act_ind_name}"/>')
    lines.append('    </owl:NamedIndividual>')
    return "\n".join(lines)


def gen_activity_individual(act, parents, children, siblings, svc_name, op_name,
                            uuid_duration, uuid_start, uuid_end):
    ind_name = ts_to_ind(act)
    has_children = len(children) > 0
    svc_op_class = service_class_name(svc_name) + "/" + op_name

    lines = [
        xml_comment(f"{NS_ACTIVITY}{ind_name}"),
        f'    <owl:NamedIndividual rdf:about="{NS_ACTIVITY}{ind_name}">',
        f'        <rdf:type rdf:resource="{NS_ACTIVITY}Activity"/>',
    ]

    if has_children:
        lines.append(f'        <rdf:type rdf:resource="{NS_ACTIVITY}CompositeActivity"/>')

    lines.append(f'        <rdf:type rdf:resource="{NS_ACTIVITY}{svc_op_class}"/>')

    # Cardinality restrictions (identical for every activity)
    restrictions = [
        (f"{NS_ACTIVITY}hasSyncSemantic", "1", f"{NS_ACTIVITY}SyncSemantic"),
        (f"{NS_TEMPORAL}hasDuration", "1", f"{NS_TEMPORAL}Duration"),
        (f"{NS_TEMPORAL}hasEnd", "1", f"{NS_TEMPORAL}End"),
        (f"{NS_TEMPORAL}hasStart", "1", f"{NS_TEMPORAL}Start"),
        (f"{NS_TEMPORAL}hasTemporalData", "3", f"{NS_TEMPORAL}TemporalData"),
    ]
    for prop, card, cls in restrictions:
        lines.append(f'''        <rdf:type>
            <owl:Restriction>
                <owl:onProperty rdf:resource="{prop}"/>
                <owl:qualifiedCardinality rdf:datatype="http://www.w3.org/2001/XMLSchema#nonNegativeInteger">{card}</owl:qualifiedCardinality>
                <owl:onClass rdf:resource="{cls}"/>
            </owl:Restriction>
        </rdf:type>''')

    for child in sorted(children):
        lines.append(f'        <extended-activity:hasSubactivity rdf:resource="{NS_ACTIVITY}{ts_to_ind(child)}"/>')

    lines.append(f'        <extended-activity:hasService rdf:resource="{NS_ACTIVITY}ind_{svc_name}"/>')

    for sib in sorted(siblings):
        lines.append(f'        <extended-activity:hasSiblingActivity rdf:resource="{NS_ACTIVITY}{ts_to_ind(sib)}"/>')

    if parents:
        parent_list = parents if isinstance(parents, list) else [parents]
        for p in parent_list:
            lines.append(f'        <extended-activity:hasParentActivity rdf:resource="{NS_ACTIVITY}{ts_to_ind(p)}"/>')

    lines.append(f'        <TemporalOntology:hasDuration rdf:resource="{NS_UUID_BASE}{uuid_duration}"/>')
    lines.append(f'        <TemporalOntology:hasEnd rdf:resource="{NS_UUID_BASE}{uuid_end}"/>')
    lines.append(f'        <TemporalOntology:hasStart rdf:resource="{NS_UUID_BASE}{uuid_start}"/>')

    label = ind_name.replace("ind_", "")
    lines.append(f'        <rdfs:label>{label}</rdfs:label>')
    lines.append('    </owl:NamedIndividual>')
    return "\n".join(lines)


def gen_temporal_individual(uuid_id, temporal_class, inverse_prop, activity_ind_name,
                            uuid_jsonfield, field_name_value):
    temporal_xml = f"""{xml_comment(f"{NS_UUID_BASE}{uuid_id}")}    <owl:NamedIndividual rdf:about="{NS_UUID_BASE}{uuid_id}">
        <rdf:type rdf:resource="{NS_TEMPORAL}{temporal_class}"/>
        <rdf:type rdf:resource="{NS_TEMPORAL}TemporalData"/>
        <rdf:type>
            <owl:Restriction>
                <owl:onProperty rdf:resource="{NS_JSON}hasJSONField"/>
                <owl:someValuesFrom rdf:resource="{NS_JSON}JSONField"/>
            </owl:Restriction>
        </rdf:type>
        <JsonOnto:hasJSONField rdf:resource="{NS_UUID_BASE}{uuid_jsonfield}"/>
        <TemporalOntology:{inverse_prop} rdf:resource="{NS_ACTIVITY}{activity_ind_name}"/>
    </owl:NamedIndividual>"""

    jsonfield_xml = f"""{xml_comment(f"{NS_UUID_BASE}{uuid_jsonfield}")}    <owl:NamedIndividual rdf:about="{NS_UUID_BASE}{uuid_jsonfield}">
        <rdf:type rdf:resource="{NS_JSON}JSONField"/>
        <rdf:type>
            <owl:Restriction>
                <owl:onProperty rdf:resource="{NS_JSON}FieldOf"/>
                <owl:someValuesFrom rdf:resource="{NS_JSON}JSONFile"/>
            </owl:Restriction>
        </rdf:type>
        <rdf:type>
            <owl:Restriction>
                <owl:onProperty rdf:resource="{NS_JSON}ValuesOf"/>
                <owl:someValuesFrom rdf:resource="{NS_JSON}JSONFile"/>
            </owl:Restriction>
        </rdf:type>
        <JsonOnto:FieldOf rdf:resource="{NS_UUID_BASE}{uuid_id}"/>
        <JsonOnto:hasFieldName>{field_name_value}</JsonOnto:hasFieldName>
    </owl:NamedIndividual>"""

    return temporal_xml + "\n" + jsonfield_xml


def extract_tbox(ontology_path):
    with open(ontology_path, "r", encoding="utf-8") as f:
        content = f.read()

    marker = "// Individuals"
    idx = content.find(marker)
    if idx == -1:
        idx = content.find("<owl:NamedIndividual")
        if idx == -1:
            raise ValueError("Cannot find individuals section in ontology file")

    comment_start = content.rfind("<!--", 0, idx)
    if comment_start != -1:
        idx = comment_start

    tbox = content[:idx].rstrip()
    closing = "\n</rdf:RDF>\n"
    closing_idx = content.rfind("</rdf:RDF>")
    if closing_idx != -1:
        closing = "\n" + content[closing_idx:]

    return tbox, closing


def main():
    parser = argparse.ArgumentParser(description="Auto-populate ABox from activities.jsonl")
    parser.add_argument("--activities", required=True, help="Path to activities.jsonl")
    parser.add_argument("--tbox", required=True, help="Path to ontology .owx file (TBox source)")
    parser.add_argument("--output", required=True, help="Output path for populated .owx file")
    args = parser.parse_args()

    # 1. Load activities
    activities = []
    with open(args.activities, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                activities.append(json.loads(line))
    print(f"Loaded {len(activities)} activities")

    # 2. Extract TBox
    tbox, closing = extract_tbox(args.tbox)
    print("Extracted TBox from ontology")

    # 3. Compute services
    services = {}
    for act_data in activities:
        svc = extract_service_name(act_data["activity"])
        ind_name = ts_to_ind(act_data["activity"])
        services.setdefault(svc, set()).add(ind_name)
    print(f"Found {len(services)} services: {sorted(services.keys())}")

    # 4. Generate individuals
    parts = []
    parts.append("""

    <!-- 
    ///////////////////////////////////////////////////////////////////////////////////////
    //
    // Individuals
    //
    ///////////////////////////////////////////////////////////////////////////////////////
     -->

    """)

    # Services
    for svc_name in sorted(services.keys()):
        parts.append(gen_service_individual(svc_name, services[svc_name]))

    # Activities + temporal + JSON
    for act_data in activities:
        act = act_data["activity"]
        svc = extract_service_name(act)
        op = operation_name(act, svc)
        parents = act_data.get("parent")
        children = act_data.get("children", [])
        siblings = act_data.get("siblings", [])

        uid_dur, uid_start, uid_end = make_uuid(), make_uuid(), make_uuid()
        uid_jf_dur, uid_jf_start, uid_jf_end = make_uuid(), make_uuid(), make_uuid()

        parts.append(gen_activity_individual(
            act, parents, children, siblings, svc, op, uid_dur, uid_start, uid_end
        ))
        ind_name = ts_to_ind(act)
        parts.append(gen_temporal_individual(uid_dur, "Duration", "DurationOf", ind_name, uid_jf_dur, "duration"))
        parts.append(gen_temporal_individual(uid_start, "Start", "StartOf", ind_name, uid_jf_start, "start"))
        parts.append(gen_temporal_individual(uid_end, "End", "EndOf", ind_name, uid_jf_end, "end"))

    # 5. Assemble and write
    full = tbox + "\n" + "\n".join(parts) + "\n\n" + closing
    full = full.replace("\r\n", "\n")
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(full)

    # 6. Stats
    n = len(activities)
    total = len(services) + n + n*3 + n*3
    print(f"\n{'='*50}")
    print(f"ABox Generation Complete")
    print(f"{'='*50}")
    print(f"  Services:              {len(services)}")
    print(f"  Activities:            {n}")
    print(f"  Temporal individuals:  {n*3}")
    print(f"  JSONField individuals: {n*3}")
    print(f"  Total individuals:     {total}")
    print(f"  Output: {args.output}")
    print(f"\nNext steps:")
    print(f"  1. Open {args.output} in Protege")
    print(f"  2. Run the SWRL reasoner")
    print(f"  3. Save the inferred ontology")
    print(f"  4. Run your notebook generator")


if __name__ == "__main__":
    main()
