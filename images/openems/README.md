# openEMS – EMC/SI field simulation of PCBs

[openEMS](https://www.openems.de/) (FDTD field solver) with its Python
bindings and a set of generic PCB tools, meant to run board-level EMC and
signal-integrity simulations in CI. Nothing in this image is specific to one
project: the model (which nets, which parts, layer stack, variants) lives in
the hardware repository that uses the image.

## Contents

| Component                                | Version                                                    | Purpose                                                         |
| ---------------------------------------- | ---------------------------------------------------------- | --------------------------------------------------------------- |
| openEMS / CSXCAD                         | v0.37.0-114 / v0.8.0-alpha1-23 (openEMS-Project `dc75b9e`) | FDTD solver, geometry model, Python API                         |
| Python                                   | 3.12 (venv in `/opt/openEMS/venv`, on `PATH`)              | `python` / `pip` use the venv                                   |
| numpy, scipy, h5py                       | see `requirements.txt`                                     | numerics, HDF5 field dumps                                      |
| matplotlib (`MPLBACKEND=Agg`), scikit-rf |                                                            | plots, Touchstone `.sNp` export                                 |
| shapely                                  |                                                            | copper polygons, rasterising onto the FDTD grid                 |
| sexpdata, gerbonara                      |                                                            | read `.kicad_pcb` directly (no KiCad needed) or Gerber/Excellon |
| pyyaml                                   |                                                            | per-project simulation config                                   |
| git, gh, curl                            |                                                            | versions from history, release uploads                          |

Built without the Qt/VTK GUI (AppCSXCAD). Field dumps (`.vtr`/`.h5`) can be
opened locally in ParaView.

Helpers:

- `openems-info` – prints solver and package versions
- `openems-selftest` – microstrip notch filter, checks that the notch lands
  where theory puts it (a few seconds). Also runs during the image build.

## Usage

```bash
docker run --rm -v "$PWD":/workspace ghcr.io/the78mole/openems:latest \
  python sim/my_model.py
```

Set `OPENEMS_THREADS` (or pass `numThreads` to `FDTD.Run`) if the default
thread count does not fit the machine.

### GitHub Actions

Simulations take minutes to hours, so trigger them manually or on releases,
not on every push. Variants run in parallel as a matrix:

```yaml
jobs:
  emc:
    runs-on: ubuntu-latest
    container: ghcr.io/the78mole/openems:latest
    strategy:
      matrix:
        variant: [nominal, fr4-low, fr4-high]
    steps:
      - uses: actions/checkout@v4
      - run: >-
          python sim/run.py --config sim/emc.yaml
          --variant ${{ matrix.variant }}
      - uses: actions/upload-artifact@v4
        with:
          name: emc-${{ matrix.variant }}
          path: sim/out/
```

Public repositories get 4 cores and 16 GB RAM on `ubuntu-latest`. As a rough
guide, openEMS manages 100–150 MCells/s there, a 2-million-cell model on a
0.2 mm grid takes about 10 minutes per excitation and 0.5 GB RAM.

### Pinning

Use the image version (`ghcr.io/the78mole/openems:0.1.0`) in workflows whose
results get compared over time, so a solver update does not show up as a
layout change.
