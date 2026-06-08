# Environment Setup Guide
## For User Study Participants

**Time needed: 10 minutes.**

---

## Option 1: Quick Setup (recommended)

Open a terminal and run these commands:

```bash
# 1. Create a fresh environment
conda create -n trace-analysis python=3.10 -y
conda activate trace-analysis

# 2. Install all required packages
pip install pandas numpy matplotlib seaborn plotly hvplot hiplot holoviews datashader jupyter ipykernel

# 3. Register the environment as a Jupyter kernel (so VS Code sees it)
python -m ipykernel install --user --name trace-analysis --display-name "Trace Analysis"
```

When VS Code asks you to choose an environment, select **"Trace Analysis"**.

---

## Option 2: Using requirements.txt

```bash
conda create -n trace-analysis python=3.10 -y
conda activate trace-analysis
pip install -r requirements-study.txt
python -m ipykernel install --user --name trace-analysis --display-name "Trace Analysis"
```

---

## Verify It Works

Open a Python console or notebook cell and run:

```python
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import plotly.express as px
import hvplot.pandas
import hiplot as hip
import holoviews as hv

print("All packages loaded successfully!")
print(f"pandas: {pd.__version__}")
print(f"plotly: {plotly.__version__}")
```

If this runs without errors, you are ready.

---

## Troubleshooting

**VS Code asks to choose an environment:**
Click "Select Kernel" → "Python Environments" → "Trace Analysis"

**"ModuleNotFoundError" when running a cell:**
Make sure you selected the correct kernel. Check: top-right corner of VS Code should show "Trace Analysis".

**hvplot or hiplot installation fails:**
Try: `pip install hvplot hiplot --no-deps` then `pip install panel param`
