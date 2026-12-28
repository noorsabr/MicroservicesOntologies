# Automated Setup of Exploratory Data Analysis for Microservice Architectures

Welcome to the companion repository for the paper **"Automated Setup of Exploratory Data Analysis for Microservice Architectures"**. This repository contains a collection of OWL ontologies, SWRL inference rules, Python-based notebook generators, and OpenTelemetry trace data from the TrainTicket microservice benchmark. Together, these artefacts automate the creation of structured Exploratory Data Analysis (EDA) notebooks from distributed trace data, guided by semantic knowledge encoded in ontologies.

## Table of Contents

1. [Introduction](#introduction)
2. [Repository Structure](#repository-structure)
3. [Ontologies](#ontologies)
4. [Requirements](#requirements)
5. [Usage](#usage)
6. [Data](#data)
7. [License](#license)

---

## Introduction

Modern microservice systems generate large volumes of distributed tracing data (e.g., via OpenTelemetry and Jaeger). Manually setting up analysis notebooks for such data is repetitive and error-prone. This repository provides an ontology-driven pipeline that:

1. Models microservice activities, their temporal properties, and associated visualisation types using OWL ontologies.
2. Applies SWRL inference rules in Protégé to automatically derive which plots (histograms, box plots, scatter plots, etc.) are appropriate for each activity.
3. Uses the reasoned ontology as input to a Python generator that produces ready-to-run Jupyter notebooks for EDA — without any manual coding.

The approach is demonstrated on the **TrainTicket** microservice benchmark, with trace data collected via **Jaeger**. The overall knowledge-base architecture is shown in [Figure 1](#ontologies).

---

## Repository Structure

```
MicroservicesOntologies/
├── abox-pipeline/                    # Automated ABox population and example outputs
├── data/
│   └── traces.json            # Jaeger trace data (172 MB, TrainTicket benchmark)
├── documentation/
│   └── ontology-guide.txt            # Internal workflow notes
├── Figures/
│   └── Knowledge-base_with_SWRL.png  # Architecture diagram: ontology layers + SWRL inference
├── generator/
│   ├── hierarchy-DFS.py              # Main EDA notebook generator (DFS over OWL hierarchy)
│   ├── dag-generator.py              # Call graph visualiser
│   └── Requirements.txt              # Python dependencies
├── ontologies/
│   ├── activity.owl                  # Base activity ontology
│   ├── Extended-Activity.owx         # Activity ontology + TrainTicket microservice individuals
│   ├── eda-onto.owx                  # EDA visualisation concept ontology
│   ├── json-onto.owx                 # JSON structure ontology
│   ├── temporal-onto.owx             # Temporal properties ontology
│   ├── extended-activity-onto.owx    # Combined ontology (all imports + SWRL rules, reasoner input)
│   └── big-onto                      # Post-reasoning ontology with all inferred axioms (generator input)
├── output/
│   └── hierarchy_Notebook.ipynb     # Generated EDA notebook
│   └── service_operation_pairs.svg  # Dag graph
├── study/                            # User evaluation materials
└── rules/
    └── swrl-rules.txt               # SWRL inference rules (XML format with descriptions)
```

---

## Ontologies

The figure below illustrates the full knowledge-base architecture. The `ActivityOntology` sits at the root and is extended by the `MicroserviceActivity` and `TemporalActivity` ontologies. These, together with the `Observational` and `Visualization` ontologies, are integrated into the `IntegratedActivity Ontology`. Finally, SWRL inference rules are applied to produce the `CompleteInference Ontology`, which drives automated visualisation selection.

![Knowledge Base Architecture with SWRL Rules](Figures/Knowledge-base_with_SWRL.png)

*Figure 1 — Knowledge-base architecture showing the ontology layer hierarchy and the SWRL rule application step that infers appropriate visualisations for each microservice activity.*

---

### 1. Activity Ontology (`activity.owl`)

- **Description**: The core activity taxonomy providing a comprehensive framework for representing hierarchically composed microservice activities. Defines atomic and composite activity types (Sequential, Forked, Alternating), along with object properties for parent–child and sibling relationships (`hasParentActivity`, `hasSubactivity`, `hasSiblingActivity`, etc.) and synchronisation semantics.

### 2. Extended Activity Ontology (`Extended-Activity.owx`)

- **Description**: Extends the base Activity Ontology with TrainTicket-specific microservice concepts. Introduces individual service classes (e.g., `order-service`, `travel-service`) and service-operation pair individuals (e.g., `travel-service/queryInfo`, `order-service/calculateSoldTicket`) that represent observable activities in the trace data.

### 3. EDA Ontology (`eda-onto.owx`)

- **Description**: The Visualisation Ontology introduces classes representing different visualisation types — including `Histogram`, `ScatterPlot`, `BoxPlot`, `BarChart`, `LineChart`, and `ParallelCoordinates`. It also defines object properties such as `hasPlot`, `hasX-Axis`, and `hasY-Axis` to establish semantic links between activity data and the appropriate visualisations.

### 4. JSON Ontology (`json-onto.owx`)

- **Description**: Models the structure of the JSON trace files. Defines `JSONFile` and `JSONField` classes along with properties (`hasJSONField`, `hasFieldName`, `ValuesOf`) that link ontology individuals to concrete fields in the Jaeger trace JSON, enabling the generator to extract the correct data columns automatically.

### 5. Temporal Ontology (`temporal-onto.owx`)

- **Description**: Handles time-related information within microservice activities. Defines `TemporalData` and its subclasses `Start`, `End`, and `Duration`, along with object properties (`hasStart`, `hasEnd`, `hasDuration`, `hasTemporalData`) that attach temporal aspects to activity individuals.

### 6. Extended Activity + All Imports (`extended-activity-onto.owx`)

- **Description**: The combined master ontology that imports all modular ontologies above and embeds the SWRL inference rules. This is the file to open in **Protégé** to run the reasoning pipeline. After reasoning and exporting inferred axioms, this produces the `big-onto` file used by the generator.

### 7. Reasoned Ontology (`big-onto`)

- **Description**: The post-reasoning ontology containing all original axioms plus every inferred axiom produced by applying the SWRL rules. This file is the direct input to the Python notebook generator (`hierarchy-DFS.py`). It was exported from Protégé after running the SWRL → Drools → OWL pipeline.

---

## Requirements

### System Requirements

| Tool | Version | Purpose |
|---|---|---|
| Python | ≥ 3.9 | Running the generator scripts |
| [Protégé](https://protege.stanford.edu/) | ≥ 5.5 | OWL reasoning + SWRL rule execution |
| [Graphviz](https://graphviz.org/download/) | Any recent | Call graph visualisation (`dot` binary must be on PATH) |

### Python Dependencies

Install all required Python packages with:

```bash
pip install -r generator/Requirements.txt
```

Or manually:

```bash
pip install owlready2 nbformat plotly pandas numpy matplotlib seaborn holoviews hvplot networkx hiplot
```

> **Note:** `hiplot` is Facebook's HiPlot library. If installation fails, try `pip install hiplot --pre`.

---

## Automated ABox Population

The `abox-pipeline/` directory provides a Python pipeline for automatically populating the ABox from distributed tracing data. It extracts service-operation pairs and their parent-child and sibling relationships, and generates activity, temporal, and JSON field individuals.

The pipeline also supports hierarchical EDA notebook generation. Example outputs and execution instructions are available in the [abox-pipeline directory](abox-pipeline/README.md).

---

## Usage

The pipeline has three stages: **Ontology Reasoning → Notebook Generation → EDA Notebook Execution**.

### Stage 1 — Ontology Reasoning in Protégé

> Skip this stage if you use the pre-built `ontologies/big-onto` file directly.

1. Open **Protégé** and load `ontologies/extended-activity-onto.owx`.
2. Verify that all imports resolve under **Active Ontology → Direct Imports**:
   - `eda-onto.owx`
   - `json-onto.owx`
   - `temporal-onto.owx`
3. Open the **SWRL Rules tab** and add all rules from `rules/swrl-rules.txt`.
4. Start the reasoner (**Reasoner → HermiT** or **Pellet**).
5. In the SWRL tab: click **OWL+SWRL → Drools**, then **Run Drools**, then **Drools → OWL**.
6. Export the resulting ontology: **File → Save As** → save as `ontologies/big-onto`.

### Stage 2 — Generate the EDA Notebook

```bash
cd generator
python hierarchy-DFS.py
```

This script:
- Loads `ontologies/big-onto` using `owlready2`
- Traverses the activity hierarchy using Depth-First Search
- Reads visualisation assignments from the inferred ontology
- Writes a ready-to-run Jupyter notebook to `output/hierarchy_Notebook.ipynb`

### Stage 3 — Run the EDA Notebook

```bash
jupyter notebook output/hierarchy_Notebook.ipynb
```

The notebook will:
- Load `data/traces.json` (Jaeger trace data)
- Parse spans into a Pandas DataFrame
- Render interactive histograms, box plots, scatter plots, parallel coordinates, and combined drill-down plots for each activity in the hierarchy

### Optional — Visualise the Service Call Graph

```bash
cd generator
python "dag-generator.py"
```

Produces an SVG graph of all service-operation pairs and their `CHILD_OF` relationships, saved to `output/service_operation_pairs.svg`.

> **Prerequisite:** Graphviz must be installed and the `dot` command must be available on your system PATH.

---

## Data

The `data/traces.json` file contains distributed tracing data collected from the [TrainTicket](https://github.com/FudanSELab/train-ticket) microservice benchmark system using [Jaeger](https://www.jaegertracing.io/).

| Property | Value |
|---|---|
| Format | Jaeger JSON export |
| Size | ~172 MB |
| Services | 10 (e.g., `ts-order-service`, `ts-travel-service`) |
| Operations | 15+ (e.g., `queryInfo`, `calculateSoldTicket`, `GET`) |
| Trace structure | `traceID` → `spans[]` → `spanID`, `operationName`, `startTime`, `duration`, `references` |

---

## License

This repository is licensed under the **Apache License 2.0**.

[![License](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](https://opensource.org/licenses/Apache-2.0)

You are free to use, reproduce, modify, and distribute all materials in this repository (ontologies, code, data, notebooks) for any purpose, including commercial use, subject to the conditions of the Apache 2.0 License. See the [`LICENSE`](./LICENSE) file for the full legal text.

---

*Thank you for visiting this repository. If you have questions or encounter issues reproducing the results, please open a GitHub issue.*
