import pytest
import json
import pandas as pd
from pathlib import Path

@pytest.fixture
def sample_traces(base_dir):
    traces_path = base_dir / "data" / "sample-traces.json"
    if not traces_path.exists():
        pytest.skip("sample-traces.json not found; use full traces.json if needed")
    with open(traces_path) as f:
        return json.load(f)

def test_sample_traces_structure(sample_traces, base_dir):
    """Basic validation of trace JSON structure."""
    assert 'data' in sample_traces
    traces = sample_traces['data']
    assert len(traces) > 0
    first_trace = traces[0]
    assert 'spans' in first_trace
    first_span = first_trace['spans'][0]
    assert all(key in first_span for key in ['operationName', 'process', 'startTime', 'duration'])

