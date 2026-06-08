# Participant Preparation Handbook
## Performance Analysis of Microservice Systems Using Distributed Tracing

**Please read this document before your study session.**
**Estimated reading time: 25–30 minutes.**

---

# 1. Microservice Architectures

Modern web applications are often built as a collection of small, independent services that communicate over the network. Each service handles one specific business function.

Consider an online train ticket booking system. Instead of one large application handling everything, the system is split into separate services:

- A **travel service** handles trip queries and booking logic
- An **order service** manages ticket orders
- A **seat service** checks seat availability
- A **price service** calculates ticket prices
- A **route service** looks up train routes
- A **station service** manages station information

When a user searches for a ticket, their single request triggers a chain of calls across multiple services. The travel service might call the route service to find available routes, then call the price service to get fares, then call the seat service to check availability — and the seat service might in turn call the order service to check existing bookings.

This architecture has advantages (services can be developed and scaled independently), but it makes performance analysis difficult: a single slow response from one service can cascade and affect the entire request chain.


# 2. Distributed Tracing

Distributed tracing is a method for tracking a request as it flows through multiple services. It answers the question: "When a user's request was slow, which service caused the delay?"

## 2.1 Traces and Spans

A **trace** represents the entire journey of a single request through the system. It has a unique identifier (traceID).

A **span** represents one unit of work within that trace — typically one operation in one service. Each span records:

- **Service name:** which service performed the work (e.g., `ts-travel-service`)
- **Operation name:** what the service did (e.g., `GET`, `queryInfo`, `calculateSoldTicket`)
- **Start time:** when the operation began
- **Duration:** how long it took (in microseconds or milliseconds)
- **spanID:** a unique identifier for this span
- **parentSpanID:** which span triggered this one (the parent)

## 2.2 The Span Hierarchy

Spans form a tree (technically a Directed Acyclic Graph). When Service A calls Service B, Service A's span is the **parent** and Service B's span is the **child**. This parent-child relationship is called `CHILD_OF`.

Example: when the travel service handles a GET request, it calls four other services:

```
travel_service_GET (parent)
├── order_service_calculateSoldTicket (child)
├── route_service_queryById (child)
├── ticketinfo_service_queryForStationId (child)
└── train_service_retrieve (child)
```

If `travel_service_GET` took 500ms total, and `route_service_queryById` alone took 400ms, we know the route service is the bottleneck.

**Sibling spans** are spans that share the same parent. In the example above, all four child spans are siblings of each other. Comparing siblings helps identify which sub-operation is the slowest.

## 2.3 Activity Types

Different activities execute their children in different ways:

- **ForkedActivity:** children run in parallel (all start at roughly the same time). The parent's duration is determined by the slowest child.
- **SequentialActivity:** children run one after another. The parent's duration is the sum of all children's durations.
- **AtomicActivity:** a leaf node with no children — it does its work without calling other services.

Understanding the activity type matters for diagnosis: if a ForkedActivity is slow, look for the single slowest child. If a SequentialActivity is slow, any child could be contributing.


# 3. Key Performance Metrics

When analyzing service performance, these are the metrics that matter:

**Duration (latency):** How long a span took to complete. This is the primary metric. Measured in milliseconds (ms) or microseconds (μs).

**Median duration:** The "middle" value when all durations are sorted. More robust than the mean because it is not affected by extreme outliers.

**Percentiles (P95, P99):** The duration below which 95% (or 99%) of requests complete. If P95 = 200ms, it means 95% of requests finish within 200ms, but 5% take longer. High P95 values indicate tail latency problems.

**Standard deviation:** How much durations vary. A high standard deviation means the service is inconsistent — sometimes fast, sometimes slow.

**Interquartile range (IQR):** The range between the 25th and 75th percentiles. In a box plot, this is the height of the box. A large IQR means high variability.

**Common patterns to look for:**

- **Bottleneck:** One service consistently has much higher duration than its siblings
- **Outliers:** A service is usually fast but occasionally very slow (look for long tails in histograms)
- **Cascading delays:** A slow child service causes its parent (and grandparent) to be slow too
- **Correlated latency:** Two sibling services slow down at the same time (suggests a shared dependency)


# 4. Visualization Types

During the study, you will encounter these chart types:

**Histogram:** Shows the distribution of durations for one service-operation pair. The x-axis is duration, the y-axis is count. A right-skewed histogram (long tail to the right) means the service is usually fast but sometimes slow.

**Box plot:** Shows the median (center line), IQR (the box), and outliers (dots beyond the whiskers). Useful for comparing variability across services.

**Scatter plot (start time vs. duration):** Each dot is one span. The x-axis is when the span started, the y-axis is how long it took. Useful for spotting temporal patterns — does the service get slower over time? Are there clusters of slow requests?

**Parallel coordinates plot:** Multiple vertical axes, one per sub-activity. Each line connects one trace's durations across all sub-activities. Useful for spotting correlations — if lines consistently go up on two axes together, those services slow down together.

**Combined box plot:** Multiple box plots side by side for sibling activities. Useful for comparing which sibling is the most variable or has the highest median.


# 5. Tools

## 5.1 OpenTelemetry

OpenTelemetry is the industry-standard framework for collecting distributed tracing data. It instruments each service to automatically generate spans whenever a request is processed. The collected data is exported as JSON files containing all traces and their spans.

Each span in the JSON has fields like:
```json
{
  "traceID": "abc123...",
  "spanID": "def456...",
  "operationName": "GET",
  "startTime": 1625000000000,
  "duration": 45000,
  "references": [{"refType": "CHILD_OF", "spanID": "parent789..."}],
  "process": {"serviceName": "ts-travel-service"}
}
```

## 5.2 Jaeger

Jaeger is a web-based tool for viewing individual traces. It shows a timeline view where you can see each span as a horizontal bar, with its duration represented by the bar's length. Spans are nested according to parent-child relationships.

Jaeger is useful for inspecting individual traces but does not provide aggregated analysis across many traces (e.g., "what is the median duration of this service across 1000 requests?"). That is where EDA notebooks come in.

## 5.3 Jupyter Notebooks

Jupyter is an interactive computing environment where code, visualizations, and text are organized into cells. You can run cells to produce plots, scroll through results, and navigate using the outline panel (in VS Code) or table of contents.

Depending on the study condition, you may either work with a pre-generated notebook (no coding required) or build your analysis from scratch. The next section covers the Python tooling you need for the latter case.


# 6. Python Tooling for Trace Analysis

This section shows the packages and code patterns used to load, process, and visualize OpenTelemetry trace data. Familiarize yourself with these — you may need them during the study.

## 6.1 Packages

| Package | Purpose | Import |
|---------|---------|--------|
| pandas | DataFrames for tabular data | `import pandas as pd` |
| json | Loading JSON trace files | `import json` |
| matplotlib | Static plots (histograms, scatter plots) | `import matplotlib.pyplot as plt` |
| seaborn | Statistical plots (box plots, violin plots) | `import seaborn as sns` |
| numpy | Numerical operations (percentiles, statistics) | `import numpy as np` |
| plotly.express | Interactive plots | `import plotly.express as px` |

## 6.2 Loading Traces into a DataFrame

OpenTelemetry traces exported from Jaeger are stored as JSON. The traces are inside a `data` key. Each trace contains spans. Here is how to load them into a flat DataFrame where each row is one span:

```python
import json
import re
import pandas as pd

# Load the JSON file
with open("traces.json", "r") as f:
    data = json.load(f)

# Flatten: extract every span into a list of rows
rows = []
for trace in data["data"]:
    for span in trace["spans"]:
        service = re.sub(r'^ts-', '', span["process"]["serviceName"]).replace("-", "_")
        operation = span["operationName"]
        service_op = f"{service}_{operation}"
        start_time = pd.to_datetime(span["startTime"], unit="us")
        duration = pd.to_timedelta(span["duration"], unit="us").total_seconds()
        end_time = start_time + pd.Timedelta(seconds=duration)
        parent_id = span["references"][0]["spanID"] if span.get("references") else None

        rows.append({
            "service":     service,
            "operation":   operation,
            "service_op":  service_op,
            "traceID":     trace["traceID"],
            "spanID":      span["spanID"],
            "parentSpanID": parent_id,
            "start":       start_time,
            "duration":    duration,
            "end":         end_time
        })

df = pd.DataFrame(rows)
print(f"Loaded {len(df)} spans from {df['traceID'].nunique()} traces")
print(df.head())
```

Note: `duration` is in seconds after conversion. Service names have the `ts-` prefix removed and hyphens replaced with underscores (e.g., `ts-travel-service` becomes `travel_service`).

## 6.3 Filtering by Service-Operation Pair

The `service_op` column combines service and operation (e.g., `travel_service_GET`). Use it to filter and group:

```python
print(df["service_op"].value_counts().head(10))

# Filter to one service-operation pair
travel_get = df[df["service_op"] == "travel_service_GET"]
print(f"travel_service_GET: {len(travel_get)} spans")
```

## 6.4 Basic Descriptive Statistics

```python
# Summary statistics per service-operation pair
stats = df.groupby("service_op")["duration"].describe()
stats["p95"] = df.groupby("service_op")["duration"].quantile(0.95)
print(stats)
```

## 6.5 Plotting Examples

### Histogram — Duration Distribution for One Service

```python
service_data = df[df["service_op"] == "travel_service_GET"]

plt.figure(figsize=(10, 4))
plt.hist(service_data["duration"], bins=50, edgecolor="black")
plt.xlabel("Duration (seconds)")
plt.ylabel("Count")
plt.title("Duration Distribution: travel_service_GET")
plt.show()
```

### Box Plot — Comparing Duration Across Services

```python
services_to_compare = [
    "travel_service_GET",
    "route_service_queryById",
    "order_service_calculateSoldTicket",
    "basic_service_GET"
]
subset = df[df["service_op"].isin(services_to_compare)]

plt.figure(figsize=(12, 5))
sns.boxplot(data=subset, x="service_op", y="duration")
plt.xticks(rotation=45, ha="right")
plt.ylabel("Duration (seconds)")
plt.title("Duration Comparison Across Services")
plt.tight_layout()
plt.show()
```

### Scatter Plot — Duration Over Time

```python
service_data = df[df["service_op"] == "travel_service_GET"].copy()
# Convert start to numeric for plotting (seconds since first span)
t0 = service_data["start"].min()
service_data["elapsed"] = (service_data["start"] - t0).dt.total_seconds()

plt.figure(figsize=(10, 4))
plt.scatter(service_data["elapsed"], service_data["duration"], alpha=0.3, s=10)
plt.xlabel("Elapsed Time (seconds since first request)")
plt.ylabel("Duration (seconds)")
plt.title("Duration Over Time: travel_service_GET")
plt.show()
```

### Interactive Histogram with Plotly

```python
import plotly.express as px

service_data = df[df["service_op"] == "travel_service_GET"]
fig = px.histogram(service_data, x="duration", nbins=50,
                   title="Duration Distribution: travel_service_GET")
fig.show()
```

## 6.6 Comparing Parent and Child Durations

To investigate whether a child service causes a parent to be slow, merge parent and child spans:

```python
# Merge child spans with their parent spans
children = df[["spanID", "parentSpanID", "service_op", "duration"]].copy()
children.columns = ["spanID", "parentSpanID", "child_service", "child_duration"]

parents = df[["spanID", "service_op", "duration"]].copy()
parents.columns = ["parentSpanID", "parent_service", "parent_duration"]

merged = children.merge(parents, on="parentSpanID", how="inner")

# Scatter: parent duration vs child duration
subset = merged[merged["parent_service"] == "travel_service_GET"]
plt.figure(figsize=(10, 5))
for child_svc in subset["child_service"].unique():
    child_data = subset[subset["child_service"] == child_svc]
    plt.scatter(child_data["child_duration"], child_data["parent_duration"],
                alpha=0.3, s=10, label=child_svc)
plt.xlabel("Child Duration (seconds)")
plt.ylabel("Parent Duration (seconds)")
plt.title("How Child Latency Affects Parent: travel_service_GET")
plt.legend(fontsize=8)
plt.tight_layout()
plt.show()
```


# 7. The System Under Analysis: TrainTicket

TrainTicket is a microservice benchmark system that simulates an online train ticket booking platform. It consists of 24 services organized into functional groups:

| Service Group | Services | Function |
|---------------|----------|----------|
| Travel | travel-service | Trip queries, booking coordination |
| Order | order-service | Ticket order management |
| Seat | seat-service | Seat availability checking |
| Price | price-service | Fare calculation |
| Route | route-service | Route lookup |
| Station | station-service | Station information |
| Train | train-service | Train type information |
| TicketInfo | ticketinfo-service | Ticket information queries |
| Basic | basic-service | Basic data queries (stations, prices, trains) |
| Config | config-service | System configuration |

A typical user request (e.g., "search for trains from Budapest to Vienna") triggers a trace that flows through multiple services:

1. `travel_service_queryInfo` receives the request (root)
2. It calls `travel_service_GET` which coordinates the search
3. `travel_service_GET` calls `route_service_queryById` to find routes, `train_service_retrieve` to get train info, `ticketinfo_service_queryForStationId` for station details, and `order_service_calculateSoldTicket` to check sold tickets
4. Some of these services call further services (e.g., `ticketinfo_service` calls `basic_service`)

The full service call hierarchy has 27 unique service-operation pairs arranged in a tree up to 7 levels deep.

**What you should know for the study:**
- Not all services are equally important — some are called frequently, some rarely
- The travel-service is at the top of most call chains
- The basic-service is at the bottom (called by ticketinfo-service)
- Performance problems in deep services (like basic-service) cascade upward and affect all their ancestors


# 8. Your Task During the Study

You will explore the performance of the TrainTicket system using Jupyter notebooks. Your goal is to:

1. **Understand the system structure:** Which services call which other services?
2. **Find performance issues:** Which services are slow? Which are inconsistent?
3. **Identify bottlenecks:** When a parent service is slow, which child service causes it?
4. **Spot patterns:** Are there temporal trends? Correlated slowdowns? Outliers?

After 30 minutes of exploration, you will summarize your findings verbally. There are no trick questions — report what you observe in the data.

You do NOT need to:
- Write any code
- Fix any performance issues
- Have prior experience with microservices or distributed tracing
- Find every possible issue — just explore systematically and report what you find


# 9. Glossary

| Term | Definition |
|------|-----------|
| Trace | The full path of a single request through all services |
| Span | One operation in one service within a trace |
| Duration / Latency | How long a span took to complete |
| Parent span | The span that triggered this span (the caller) |
| Child span | A span triggered by another span (the callee) |
| Sibling spans | Spans that share the same parent |
| CHILD_OF | The relationship type between a parent and child span |
| Service-operation pair | A unique combination like `travel-service/GET` |
| Root span | The first span in a trace (has no parent) |
| Leaf span / AtomicActivity | A span with no children |
| ForkedActivity | An activity whose children run in parallel |
| SequentialActivity | An activity whose children run in sequence |
| EDA | Exploratory Data Analysis — systematically exploring data to find patterns |
| Box plot | Chart showing median, quartiles, and outliers |
| IQR | Interquartile range — the height of the box in a box plot |
| P95 | The 95th percentile — 95% of values are below this |
