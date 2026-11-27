# Relief Studio Community

Relief Studio turns images into printable reliefs and exports STL, material-aware
3MF, and heightmap PNG files. Version **2.27.0-alpha.1** starts the GPLv3 community
edition. All implemented editing and printer export features are included without
purchase, activation, device binding, seat limits, or a licensing server.

This candidate has not yet been published as a GitHub release.

## Features

- Color detection, filament assignments, painting, connected-area heights,
  per-stage layer counts, outlines, borders, and opt-in sculpted shading.
- Project save/open, history, zoomable previews, 3D inspection, tutorials,
  and experimental compact relief.
- Standard and printer-specific Creality CFS / Flash Studio exports. Verify the
  exact printer, first layer, loaded materials and tool mapping before printing.
- Personal filament records with TD provenance. Current color matching compares
  digital swatches; calibrated optical prediction remains R&D.

## Run

Use Python 3.12 x64 with Tcl/Tk on Windows; see BUILDING.md.

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python app.py
```

The community catalog contains five illustrative C/M/Y/W/K swatches with unknown
TD, not measured filament colors. Import your own measured data. Imported
manufacturer/community catalogs are excluded from this source release. Projects
retain their embedded filament identities. Personal records use the existing
filament-library.json location. Legacy activation files are not read or deleted.

## License and contributions

Copyright 2026 Will Radford and contributors. Application code is licensed under
GNU GPL version 3 only (SPDX: GPL-3.0-only); see LICENSE. Distributed modified
covered versions must provide their corresponding source under GPLv3.
Dependencies and separate bundled profile resources retain their own terms;
see THIRD_PARTY_NOTICES.md. Contribution guidance is in CONTRIBUTING.md.

Credit: Will Radford. Inspired by Whitney Collins.
Development: https://github.com/radfordwill/relief-studio

See OPEN_SOURCE_MIGRATION.md and VALIDATION.md for changes and remaining checks.
Candidate binaries are unsigned unless separately signed by the maintainer.
