# Single source of truth — required before continuing R1/R2/R3/R4

## Decision
All actual product development must happen in one canonical production plugin source tree: `toyyie-squishy-planner-next/`, based on the supplied 2.6.6 candidate UI and preserving the installed 2.6.5 plugin identity, shortcode, inquiry/CPT/download/email behavior and stored data. The standalone `toyyie-sqpn-r1-preview` package is a generated test harness only, never a second development codebase.

## Source comparison verified from supplied ZIPs
- 2.6.5 and 2.6.6 share the same plugin slug/folder, production shortcode, CPT, submission action, email queue and download action.
- Main plugin PHP and data-class PHP differ only in version constants (2.6.5 -> 2.6.6); catalog JS is byte-identical.
- Actual front-end differences are primarily the catalog template and catalog CSS, plus readme/install notes and a 2.6.6 QA report.
- The clean R1 source handoff is currently based on the 2.6.6 candidate and already contains the R1 hero facts helper, revised production catalog template, CSS cleanup and six WebP assets. This is the integration candidate, not the separate Preview plugin.

## Required build architecture
1. Canonical production source owns the only template, CSS, JS, price/timeline logic and all future feature implementation.
2. Build the Preview package from the canonical source on every change. Reuse/copy the exact same template/assets and business calculations; only substitute a read-only data adapter, administrator-only access gate and no-submit/no-email/no-upload behavior.
3. Never edit Preview-only copies manually. If generated Preview differs from canonical source outside the approved adapter/guard, fail the build and reconcile before delivery.
4. R1–R4 commits modify canonical source first; Preview ZIP is a generated artifact from that commit. Final production ZIP is built from the same canonical source, not manually merged from Preview.
5. Preserve the production plugin folder/slug, shortcode, CPT, actions, existing option names, inquiry records and attachment access. No database migration or production write without explicit audit and tests.
6. Each batch includes canonical source changes, automated checks, generated Preview, test report and commit SHA. Production deploy remains separate and requires user approval.

## Stop condition
Do not continue adding functionality to the standalone Preview package. Before the next feature change, reconcile the local clean-source handoff into the canonical branch and prove that the Preview build is generated from it. This eliminates end-of-project manual merging and keeps a single source of truth.
