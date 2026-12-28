import json
from collections import defaultdict

with open("traces.json") as f:
    data = json.load(f)

# Normalise traces.json shape: list or {"data": [...]}
trace_items = data if isinstance(data, list) else data.get("data", [])

# Pass 1: index every span
spans = {}
for trace in trace_items:
    spans_list = trace.get("spans") if isinstance(trace, dict) else None
    if not isinstance(spans_list, list):
        continue
    for span in spans_list:
        sid = span["spanID"]
        service = span["process"]["serviceName"]
        operation = span["operationName"]
        name = f"{service}_{operation}".replace("-", "_").replace("/", "_")
        spans[sid] = {"name": name}

# Pass 2: collect parent→child span edges
# A span has exactly one CHILD_OF ref in Jaeger, but the SAME operation name
# can be called from DIFFERENT parent operations across traces, so we track
# all unique parent *names* per child *name* at the activity level.
act_parents  = defaultdict(set)   # activity_name -> {parent_activity_name, ...}
act_children = defaultdict(set)   # activity_name -> {child_activity_name, ...}

for trace in trace_items:
    spans_list = trace.get("spans") if isinstance(trace, dict) else None
    if not isinstance(spans_list, list):
        continue
    for span in spans_list:
        sid = span["spanID"]
        if sid not in spans:
            continue
        child_name = spans[sid]["name"]
        for ref in span.get("references", []):
            if ref["refType"] == "CHILD_OF":
                parent_sid = ref["spanID"]
                if parent_sid in spans:
                    parent_name = spans[parent_sid]["name"]
                    if parent_name != child_name:
                        act_parents[child_name].add(parent_name)
                        act_children[parent_name].add(child_name)

# Collect every activity name (including roots that never appear as a child)
all_names = set(spans[sid]["name"] for sid in spans)

# Siblings = union of co-children across all parents of an activity
act_siblings = defaultdict(set)
for name in all_names:
    for parent_name in act_parents[name]:
        for sibling in act_children[parent_name]:
            if sibling != name:
                act_siblings[name].add(sibling)

# Serialise parent field: None / single string / list (matches activities.jsonl convention)
def serialise_parents(parents_set):
    p = sorted(parents_set)
    if len(p) == 0:
        return None
    if len(p) == 1:
        return p[0]
    return p

out_path = "activities-from-traces.json"
with open(out_path, "w", encoding="utf-8") as out:
    for name in sorted(all_names):
        out_obj = {
            "activity": name,
            "parent":   serialise_parents(act_parents[name]),
            "children": sorted(act_children[name]),
            "siblings": sorted(act_siblings[name]),
        }
        out.write(json.dumps(out_obj, ensure_ascii=False) + "\n")

print(f"Found {len(all_names)} unique activities. Wrote: {out_path}")
