# Python Cheat Sheet — Trace Analysis
**Keep this next to you during the session.**

---

## Load Traces
```python
import json, re
import pandas as pd, numpy as np
import matplotlib.pyplot as plt, seaborn as sns
import plotly.express as px

with open("traces.json") as f:
    data = json.load(f)

rows = []
for trace in data["data"]:
    for span in trace["spans"]:
        service = re.sub(r'^ts-', '', span["process"]["serviceName"]).replace("-", "_")
        operation = span["operationName"]
        duration = pd.to_timedelta(span["duration"], unit="us").total_seconds()
        start = pd.to_datetime(span["startTime"], unit="us")
        parent_id = span["references"][0]["spanID"] if span.get("references") else None
        rows.append({"service": service, "operation": operation,
                     "service_op": f"{service}_{operation}",
                     "traceID": trace["traceID"], "spanID": span["spanID"],
                     "parentSpanID": parent_id, "start": start,
                     "duration": duration})

df = pd.DataFrame(rows)
```

## Filter & Stats
```python
svc = df[df["service_op"] == "travel_service_GET"]       # filter one service
df.groupby("service_op")["duration"].describe()           # summary stats
df.groupby("service_op")["duration"].quantile(0.95)       # P95
```

## Histogram
```python
plt.hist(svc["duration"], bins=50, edgecolor="black")
plt.xlabel("Duration (s)"); plt.title("travel_service_GET"); plt.show()
```

## Box Plot — Compare Services
```python
subset = df[df["service_op"].isin(["travel_service_GET", "route_service_queryById",
                                    "basic_service_GET", "order_service_calculateSoldTicket"])]
sns.boxplot(data=subset, x="service_op", y="duration")
plt.xticks(rotation=45, ha="right"); plt.tight_layout(); plt.show()
```

## Scatter — Duration Over Time
```python
svc = svc.copy()
svc["elapsed"] = (svc["start"] - svc["start"].min()).dt.total_seconds()
plt.scatter(svc["elapsed"], svc["duration"], alpha=0.3, s=10)
plt.xlabel("Elapsed (s)"); plt.ylabel("Duration (s)"); plt.show()
```

## Interactive (Plotly)
```python
px.histogram(svc, x="duration", nbins=50, title="travel_service_GET").show()
px.scatter(svc, x="elapsed", y="duration", title="Duration Over Time").show()
px.box(subset, x="service_op", y="duration", title="Comparison").show()
```

## Parent vs Child Comparison
```python
ch = df[["spanID","parentSpanID","service_op","duration"]].copy()
ch.columns = ["spanID","parentSpanID","child_svc","child_dur"]
pa = df[["spanID","service_op","duration"]].copy()
pa.columns = ["parentSpanID","parent_svc","parent_dur"]
m = ch.merge(pa, on="parentSpanID")
sub = m[m["parent_svc"] == "travel_service_GET"]
for c in sub["child_svc"].unique():
    d = sub[sub["child_svc"]==c]
    plt.scatter(d["child_dur"], d["parent_dur"], alpha=.3, s=10, label=c)
plt.xlabel("Child Duration"); plt.ylabel("Parent Duration")
plt.legend(fontsize=8); plt.show()
```
