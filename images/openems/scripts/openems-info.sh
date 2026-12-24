#!/usr/bin/env bash
# Print the versions of the solver and the Python tooling in this image.
set -euo pipefail

python - <<'PY'
import importlib.metadata as md
import platform

import CSXCAD
import openEMS

print(f"openEMS {openEMS.__version__} / CSXCAD {CSXCAD.__version__}")
print(f"Python  {platform.python_version()}")
for pkg in ("numpy", "scipy", "h5py", "matplotlib", "scikit-rf",
            "shapely", "sexpdata", "gerbonara", "pyyaml"):
    print(f"  {pkg:<11} {md.version(pkg)}")
PY
