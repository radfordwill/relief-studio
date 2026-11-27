# Relief Studio Community

Relief Studio is a Windows desktop application that turns images into printable reliefs, with editable colors, layer heights, borders, sculpted shading and STL/3MF/PNG exports.

**Relief Studio is now open source under GNU GPLv3.** Community version **2.27.0-alpha.1** includes implemented editing and printer export features without purchases, activation, license files, device binding or seat limits.

## Download and source

- [Community alpha release and testing notes](https://github.com/radfordwill/relief-studio/releases/tag/v2.27.0-alpha.1)
- [Windows 11 x64 installer](https://github.com/radfordwill/relief-studio/releases/download/v2.27.0-alpha.1/ReliefStudio-2.27.0-alpha.1-Windows11-Setup.exe)
- [Application source](app/README.md) and [build instructions](app/BUILDING.md)
- [GPLv3 license](LICENSE), [dependency notices](app/THIRD_PARTY_NOTICES.md) and [contribution guidance](CONTRIBUTING.md)

The community installer is **unsigned**. It uses the existing Live installation path and upgrade identifiers. Back up projects, preferences and your personal filament library before testing an upgrade. Legacy activation files are ignored and left untouched.

Validation: **100 automated tests passed**, the packaged startup smoke test passed, and the installer compiled successfully. Clean-account installation/upgrade, file associations and physical-print validation remain pending. Confirm layer heights, geometry and loaded materials in your slicer.

The community catalog contains five illustrative generic C/M/Y/W/K swatches with unknown TD. Imported catalogs and personal filament records are excluded from public source; project-embedded records and personal libraries remain compatible. Color matching currently compares digital swatches, not calibrated printed colors.

## Development

Source lives in `app/`; the original tracker history and issues remain intact. Only a reviewed source snapshot has been added. Private development history, owner tools, signing keys, customer/payment records and personal artwork are excluded.

- [Feature status](FEATURES.md)
- [Release notes](CHANGELOG.md)
- [Roadmap and validation](ROADMAP.md)
- [Publication rules](TRACKING.md)
- [Agent guidance](AGENTS.md)
- [Issues](https://github.com/radfordwill/relief-studio/issues)

Measured TD, layer thickness, filament color, stack order and uncertainty remain a separate optical calibration track. Preserve connected watertight geometry and meaningful scene details as relief and later full-3D work develops.

## Community

[Join the Relief Studio Discord community](https://discord.gg/uvMgXWRnfJ) for prints, filament discussion and testing feedback. Report reproducible bugs and feature requests in GitHub Issues.

Credit: Will Radford. Inspired by Whitney Collins.

Application code: GPL-3.0-only. Dependencies and separate AGPLv3 printer profile resources retain their own licenses. Earlier Live installers retain their historical behavior and release notes.
