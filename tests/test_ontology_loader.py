import pytest
import os
from owlready2 import get_ontology
from pathlib import Path

@pytest.fixture
def base_dir():
    return Path(__file__).parent.parent

def test_ontology_loads(base_dir):
    """Test that the main reasoned ontology loads without errors."""
    onto_path = base_dir / "ontologies" / "big-onto.owx"
    assert onto_path.exists()
    try:
        onto = get_ontology(str(onto_path)).load()
        # Basic check: find Activity class
        activity_classes = [cls for cls in onto.classes() if 'Activity' in cls.name]
        assert len(activity_classes) > 0
    except Exception as e:
        pytest.fail(f"Ontology load failed: {e}")

def test_dag_generator_imports(base_dir):
    """Test imports for dag-generator."""
    generator_path = base_dir / "generator"
    sys.path.insert(0, str(generator_path))
    import dag_generator  # noqa: F401

