# Contributing to Relief Studio

Contributions are licensed under GPL-3.0-only. Keep dependency/resource notices
intact and identify third-party code or data and its source terms in the change.

Use an isolated branch and describe the concrete behavior and validation in a PR.
From `app/`, run `python -m unittest discover -q` before submitting. Geometry and export changes
must preserve a solid backing, valid meshes, stage/filament identities, project
round trips, and printer-specific import behavior. Keep physical print validation
separate from simulated or automated results.

Measured TD, thickness, filament color and stack order are an independent optical
calibration track. Do not present nominal swatches or guessed TD as measurements.
Full 3D work must preserve meaningful scene relationships and connected geometry.

Do not commit credentials, signing keys, customer/license/payment records,
personal filament libraries, preferences, project artwork, generated builds or
private history. Use synthetic fixtures. Report security issues privately before
including reproduction details containing sensitive data.
