#!/usr/bin/env python3
"""Quick end-to-end check of the openEMS installation.

Simulates a microstrip line with an open quarter-wave stub (the classic notch
filter from the openEMS tutorials, on a coarser mesh) and checks that the
notch shows up where theory puts it. Takes a few seconds on 4 cores.

Exit code 0 = solver, Python bindings and post-processing work.
"""

import os
import sys
import tempfile

import numpy as np
from CSXCAD import ContinuousStructure
from openEMS import openEMS
from openEMS.physical_constants import C0

unit = 1e-6  # um
msl_length = 50000
msl_width = 600
sub_h = 254
sub_epr = 3.66
stub_length = 12e3
f_max = 7e9

fdtd = openEMS(EndCriteria=1e-4)
fdtd.SetGaussExcite(f_max / 2, f_max / 2)
fdtd.SetBoundaryCond(["PML_8", "PML_8", "MUR", "MUR", "PEC", "MUR"])

csx = ContinuousStructure()
fdtd.SetCSX(csx)
mesh = csx.GetGrid()
mesh.SetDeltaUnit(unit)

res = C0 / (f_max * np.sqrt(sub_epr)) / unit / 30
third = np.array([2 * res / 3, -res / 3]) / 4

mesh.AddLine("x", 0)
mesh.AddLine("x", msl_width / 2 + third)
mesh.AddLine("x", -msl_width / 2 - third)
mesh.SmoothMeshLines("x", res / 4)
mesh.AddLine("x", [-msl_length, msl_length])
mesh.SmoothMeshLines("x", res)

mesh.AddLine("y", 0)
mesh.AddLine("y", msl_width / 2 + third)
mesh.AddLine("y", -msl_width / 2 - third)
mesh.SmoothMeshLines("y", res / 4)
mesh.AddLine("y", (msl_width / 2 + stub_length) + third)
mesh.AddLine("y", [-15 * msl_width, 15 * msl_width + stub_length])
mesh.SmoothMeshLines("y", res)

mesh.AddLine("z", np.linspace(0, sub_h, 4))
mesh.AddLine("z", 3000)
mesh.SmoothMeshLines("z", res)

sub = csx.AddMaterial("substrate", epsilon=sub_epr)
sub.AddBox([mesh.GetLine("x", 0), mesh.GetLine("y", 0), 0],
           [mesh.GetLine("x", -1), mesh.GetLine("y", -1), sub_h])

pec = csx.AddMetal("PEC")
ports = [
    fdtd.AddMSLPort(1, pec, [-msl_length, -msl_width / 2, sub_h], [0, msl_width / 2, 0],
                    "x", "z", excite=-1, FeedShift=10 * res,
                    MeasPlaneShift=msl_length / 3, priority=10),
    fdtd.AddMSLPort(2, pec, [msl_length, -msl_width / 2, sub_h], [0, msl_width / 2, 0],
                    "x", "z", MeasPlaneShift=msl_length / 3, priority=10),
]
pec.AddBox([-msl_width / 2, msl_width / 2, sub_h],
           [msl_width / 2, msl_width / 2 + stub_length, sub_h], priority=10)

with tempfile.TemporaryDirectory(prefix="openems-selftest-") as sim_path:
    fdtd.Run(sim_path, verbose=0, cleanup=True,
             numThreads=int(os.environ.get("OPENEMS_THREADS", "0")))
    f = np.linspace(1e9, f_max, 601)
    for p in ports:
        p.CalcPort(sim_path, f, ref_impedance=50)

s21 = 20 * np.log10(np.abs(ports[1].uf_ref / ports[0].uf_inc))
f_notch = f[np.argmin(s21)]
depth = s21.min()

# Quarter-wave stub: f = c / (4 * L * sqrt(eps_eff)); eps_eff of this line ~2.8.
# Generous window, the point is "the solver works", not accuracy.
ok = 3.0e9 < f_notch < 4.5e9 and depth < -15 and np.all(np.isfinite(s21))
print(f"notch at {f_notch / 1e9:.2f} GHz, S21 = {depth:.1f} dB -> {'OK' if ok else 'FAILED'}")
sys.exit(0 if ok else 1)
