# Automated Setup of Exploratory Data Analysis for Microservice Architectures

[... existing content unchanged until Requirements section ...]

### Python Dependencies & Testing

1. **Development Setup** (recommended):
   ```
   python -m venv .venv
   .venv\\Scripts\\activate  # Windows
   pip install -r generator/requirements.txt  # Or use pyproject.toml
   pip install '.[test]'  # For testing
   ```

2. **Run Tests**:
   ```
   pytest tests/ -v --cov=generator
   ```

3. **Code Quality**:
   ```
   black .
   mypy generator/
   ```

[... rest unchanged ...]

