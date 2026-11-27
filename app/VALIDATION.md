# Community candidate validation

Candidate: 2.27.0-alpha.1. Prepared November 27, 2026 from local alpha.15 source.

## Completed source checks

- 100 automated tests pass, including five new community migration regressions.
- Withdrawn GUI startup works with no licensing object, no activation network,
  and an intentionally corrupt legacy activation file that remains unchanged.
- Precision editing controls are available and two-layer restrictions remain.
- Painting/region selection, connected height and compact-relief dialogs are
  reachable without an entitlement. Both native export routes and standard
  exports reach their save dialogs without an entitlement.
- Existing tests cover project round trips, sculpting, geometry, native export
  metadata, printer profiles, personal filament data and Windows integration.
- Removed activation modules are absent from runtime imports. Only generic
  illustrative swatches with unknown TD are included in the community catalog.

## Build and publication

Packaged community startup smoke test passed. Inno Setup successfully compiled the unsigned Windows 11 installer. The build completed with exit code 0.
No installer has been installed on the user's account by these checks. No source
or executable release has been published to GitHub.

## Remaining manual checks

- Clean-account install and upgrade from the existing Live version, with older
  projects and personal filament libraries preserved.
- File association and uninstall behavior on the chosen Windows setup.
- Flash Studio / Creality slice inspection and physical-print validation.
- Review corresponding-source and dependency notice requirements before public
  binary distribution. Existing AGPLv3 profile notices remain separate.
