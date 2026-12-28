#!/usr/bin/env python3
"""
Full Pipeline Runner
Chains all steps: parse traces → populate ABox → SWRL reasoning → generate notebook

Usage:
    python run_pipeline.py
    python run_pipeline.py --traces ./traces.json
"""

import os
import sys
import time
import argparse
import subprocess

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GENERATOR_DIR = os.path.dirname(os.path.abspath(__file__))

def step(number, description):
    print(f"\n{'='*60}")
    print(f"  Step {number}: {description}")
    print(f"{'='*60}\n")

def main():
    parser = argparse.ArgumentParser(description="Run the full EDA pipeline")
    parser.add_argument("--traces", default=os.path.join(BASE_DIR, "abox-pipeline", "traces.json"),
                        help="Path to OpenTelemetry JSON traces")
    parser.add_argument("--tbox", default=os.path.join(BASE_DIR, "abox-pipeline", "merged-tbox.owx"),
                        help="Path to merged TBox ontology")
    args = parser.parse_args()

#    os.makedirs(os.path.join(BASE_DIR, "abox-pipeline", "output"), exist_ok=True)

    activities_path = os.path.join(BASE_DIR, "abox-pipeline", "activities-from-traces.json")
    populated_path = os.path.join(BASE_DIR, "abox-pipeline", "populated.owx")
    reasoned_path = os.path.join(BASE_DIR, "abox-pipeline", "populated-with-swrl.owl")
    notebook_path = os.path.join(BASE_DIR, "abox-pipeline", "hierarchy_Notebook.ipynb")

    total_start = time.time()

    # ── Step 1: Parse traces ──────────────────────────────────────────
    step(1, "Parsing OpenTelemetry traces → activities-from-traces.json")
    parse_script = os.path.join(GENERATOR_DIR, "parse_traces.py")
    if os.path.exists(parse_script):
        subprocess.run([sys.executable, parse_script,
                       "--input", args.traces,
                       "--output", activities_path], check=True)
    else:
        print(f"  parse_traces.py not found — using existing {activities_path}")
        if not os.path.exists(activities_path):
            print("  ERROR: activities.jsonl not found. Create parse_traces.py or provide activities.jsonl")
            sys.exit(1)

    # ── Step 2: Populate ABox ─────────────────────────────────────────
    step(2, "Generating ABox individuals → populated.owx")
    subprocess.run([sys.executable,
                   os.path.join(GENERATOR_DIR, "populate_abox.py"),
                   "--activities", activities_path,
                   "--tbox", args.tbox,
                   "--output", populated_path], check=True)

    # ── Step 3: SWRL Reasoning ────────────────────────────────────────
    step(3, "Running SWRL reasoning (Pellet via owlready2)")
    try:
        from owlready2 import get_ontology, sync_reasoner_pellet
        onto = get_ontology(f"file://{os.path.abspath(populated_path)}").load()
        print("  Ontology loaded. Running Pellet reasoner...")
        start = time.time()
        sync_reasoner_pellet(infer_property_values=True, infer_data_property_values=True)
        print(f"  Reasoning complete in {time.time()-start:.1f}s")
        onto.save(file=reasoned_path, format="rdfxml")
        print(f"  Saved reasoned ontology to {reasoned_path}")
    except Exception as e:
        print(f"  WARNING: Automated reasoning failed: {e}")
        print(f"  Falling back: please open {populated_path} in Protégé,")
        print(f"  run the SWRL reasoner, and save as {reasoned_path}")
        print(f"  Then re-run this script.")
        if not os.path.exists(reasoned_path):
            sys.exit(1)

    # ── Step 4: Generate Notebook ─────────────────────────────────────
    step(4, "Generating Jupyter notebook")
    # The hierarchy-DFS.py needs the ontology path — we set it via environment
    os.environ["ONTOLOGY_PATH"] = os.path.abspath(reasoned_path)
    os.environ["NOTEBOOK_OUTPUT_PATH"] = os.path.abspath(notebook_path)
    os.environ["TRACES_PATH"] = os.path.abspath(args.traces)
    subprocess.run([sys.executable,
                   os.path.join(GENERATOR_DIR, "hierarchy-DFS.py")], check=True)

    # ── Done ──────────────────────────────────────────────────────────
    total_time = time.time() - total_start
    print(f"\n{'='*60}")
    print(f"  Pipeline complete in {total_time:.1f}s")
    print(f"  Notebook: {notebook_path}")
    print(f"{'='*60}")
    print(f"\nTo view: jupyter notebook {notebook_path}")

if __name__ == "__main__":
    main()
