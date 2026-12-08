# TOYYIE Squishy Planner Next — independent plugin architecture

## User-approved decision (2026-12-08)
The upgraded product is a NEW, SEPARATE WordPress plugin. It has its own plugin name, installation directory/slug, PHP namespace/class prefixes, shortcode, assets, settings namespace and release version. The old production plugin remains installed and active beside it. WordPress Admin will show two plugin entries.

## Plugin identities
- Legacy plugin: existing TOYYIE Squishy Planner 2.6.5, existing installation directory/slug and existing shortcode [toyyie_squishy_planner]. Do not modify or deactivate it during development or acceptance.
- New plugin: display name TOYYIE Squishy Planner Next; directory/slug toyyie-squishy-planner-next; new shortcode [toyyie_squishy_planner_next]. Use unique PHP classes/constants/hooks/action names/REST routes/nonces/CSS/JS namespaces/database option names to avoid collisions.
- The previous `toyyie-sqpn-r1-preview` package is a temporary read-only test harness, not the final new plugin identity. The final Next plugin is developed as a full independent plugin, not a stripped-down Preview.

## Data and inquiry compatibility
- Initially, the Next plugin may read the legacy plugin's existing product, pricing, workflow, packaging and shipping configuration through a strictly read-only adapter. It must not call legacy migration/seed/default-writing functions or change legacy options.
- During R1–R4, establish a documented ownership/migration plan for Next's own settings. Do not assume read-only legacy options will remain the permanent source of truth without a decision.
- Preserve access to historical legacy inquiries and attachments. Do not rewrite or migrate historical records without explicit approval.
- New plugin inquiry storage must not collide with the legacy plugin's hooks or CPT registration. Choose one of: (a) distinct Next inquiry storage with a unified/admin-compatible view, or (b) a carefully audited compatibility adapter that writes the existing record schema while avoiding duplicate post-type/action registration. Decide and document before implementing R2. Do not silently create duplicate CPT registrations or duplicate customer emails.
- Test inquiries and attachments must be isolated and marked TEST; test mode must be server-side authorized. Never send test emails to real customers or pollute live customer records/automation.
- New plugin must implement full production S1–S4, upload, inquiry persistence, backend visibility, notifications and attachment access before cutover. Do not call a read-only test harness a completed plugin.

## Development and cutover
- All R1–R4 development happens in the new plugin's single source tree `toyyie-squishy-planner-next/`. No end-of-project manual merging from the old plugin or temporary Preview plugin.
- The old plugin remains unchanged, active and usable as rollback. Both plugins can be active simultaneously and both shortcodes can render on separate pages.
- The new plugin may reuse audited business rules and UI from the old source, but must namespace its runtime hooks and data access to avoid collisions. It may read legacy settings without taking ownership of them until a migration plan is approved.
- Install the new plugin as a second plugin entry; do not overwrite, rename or replace the old plugin folder.
- Create a hidden/noindex acceptance page with [toyyie_squishy_planner_next] in authorized TEST mode; test full workflow, real device rendering, attachments, storage and notifications in isolation.
- After R1–R4 and regression tests pass, user changes only Elementor's shortcode on the live page from [toyyie_squishy_planner] to [toyyie_squishy_planner_next]. Keep the old plugin active during the rollback window. No automatic switch or production action without user approval.

## Stop conditions
- Do not continue adding features to the temporary `toyyie-sqpn-r1-preview` codebase.
- Do not change or overwrite the legacy plugin's folder, shortcode, options, inquiries or assets.
- Do not install Next as an update to the old plugin; it must appear as a second plugin in WordPress Admin.
- Do not implement R2 inquiry storage until the compatibility/storage decision above is documented and tested.