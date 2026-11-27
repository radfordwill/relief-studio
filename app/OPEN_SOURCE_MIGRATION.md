# GPLv3 community migration

Owner decision: November 27, 2026. Baseline: local live-release application
2.26.0-alpha.15. Candidate: **2.27.0-alpha.1**. Application: GPL-3.0-only.

## Changes

- Remove licensing initialization, paid-pack UI, export entitlements, Precision
  Editing gates and activation-dependent packaged smoke checks.
- Omit activation clients, device-bound storage, signature/ledger core, public
  issuer files and obsolete licensing tests from the community tree.
- Include implemented editing, per-layer controls and both native export paths.
  Preserve two-layer-mode and printer-capacity restrictions. Restore the existing
  tested experimental compact-relief implementation.
- Add GPLv3, notices, build and contribution guidance. Preserve separate AGPLv3
  printer-profile terms.
- Use generic illustrative swatches with unknown TD in place of imported catalogs.
  Existing personal records and embedded project filament data stay compatible.
- Send explicit update checks to GitHub Releases. No commercial activation or
  background licensing service is required.
- Keep upgrade identifiers and storage paths stable. Old activation files are
  ignored and left untouched.

## Publication scope

Only this reviewed snapshot is a candidate for release. Original development
folders, private git history, signing credentials, owner/portal applications,
customer/payment records, personal libraries and artwork are excluded.

This working copy does not modify the installed app or shut down the sales
website. Old installers retain their original behavior. The new executable must
be identified and distributed with its exact corresponding source.

## Validation

See VALIDATION.md for completed checks and remaining manual installation and
physical-print validation. Preparing this copy creates no public release.
