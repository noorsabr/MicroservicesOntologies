# Automated ABox Population and EDA Notebook Generation

This pipeline extracts service–operation pairs from TrainTicket traces, populates an ontology, and generates a hierarchical Jupyter notebook for exploratory data analysis.

## 1. Requirements

Use Python 3.9 or later and Java for Pellet. From the repository root, run the following commands in your Python environment.

```bash
cd abox-pipeline
python -m pip install -r requirements.txt
python -m pip install jupyter datashader
```

## 2. Input files

Keep the directory name `abox-pipeline`. Run the remaining commands from that directory.

- Keep `merged-tbox.owx` next to the scripts. The population script extracts the ontology schema from this file.
- Copy `../data/traces.json` into this directory as `traces.json`. If you cloned the repository without Git LFS, run `git lfs pull` first. The full trace file is 179,334,771 bytes. A small Git LFS pointer will not load as JSON.

## 3. Run the pipeline

```bash
python run_pipeline.py
```

Use a clean working directory for each run. The scripts overwrite generated files. If Pellet fails, the runner can reuse an existing ontology. Check the console for warnings before interpreting the results.

## 4. Pipeline steps

1. `parse_traces.py` extracts activities and their parent, child, and sibling relationships.
2. `populate_abox.py` creates service, activity, temporal, and JSON field individuals.
3. `run_pipeline.py` invokes Pellet through Owlready2.
4. `hierarchy-DFS.py` traverses the activity hierarchy and generates notebook cells using Python visualization templates.

## 5. Generated files

The scripts write directly to `abox-pipeline/`. Use `output/` for archived copies of the following files. The scripts do not update that folder automatically.

| File | Contents |
| --- | --- |
| `activities-from-traces.json` | One JSON object per line describing an activity and its relationships |
| `populated.owx` | Populated ontology before Pellet |
| `populated-with-swrl.owl` | Ontology saved after the Pellet step |
| `Generated_hierarchy_notebook.ipynb` | Hierarchical EDA notebook |

Open the generated notebook from the working directory so it can find `./traces.json`. To run an archived notebook, copy it back beside the trace file first.

```bash
jupyter notebook Generated_hierarchy_notebook.ipynb
```

## Scope of the example outputs

Both example ontology outputs contain 199 named individuals. The schema extraction step excludes the SWRL rules in the source ontology, so these files do not demonstrate SWRL visualization inference. The example notebook contains a saved plotting error in the span-count visualization.
