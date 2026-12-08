# TOYYIE Squishy Planner Next — standalone replacement and one-time migration

## User-approved final decision (2026-12-08)
The new plugin is a separate, complete, standalone replacement. It is not a permanent companion to the old plugin and must not depend on the old plugin at runtime. The old 2.6.5 plugin is only a temporary migration source and rollback copy during acceptance. After the new plugin is fully verified and the Elementor shortcode is switched, the user intends to delete the old plugin.

## Plugin identities
- Legacy source: current TOYYIE Squishy Planner 2.6.5; existing directory/slug and shortcode [toyyie_squishy_planner]. Leave it unchanged during development and migration.
- Replacement: display name TOYYIE Squishy Planner Next; independent directory/slug toyyie-squishy-planner-next; shortcode [toyyie_squishy_planner_next]. Independent PHP classes/constants/hooks/actions/REST routes/nonces/CSS/JS namespaces/settings keys.
- Both can be temporarily active during installation, one-time data import and acceptance. There is no long-term two-plugin maintenance requirement.

## One-time configuration migration — copy, verify, then independent
The supplied 2.6.5/2.6.6 source defines these legacy option keys: `toyyie_sqpn_products`, `toyyie_sqpn_workflows`, `toyyie_sqpn_packaging`, `toyyie_sqpn_logistics`, `toyyie_sqpn_home_images`, plus version markers `toyyie_sqpn_product_names_version`, `toyyie_sqpn_production_tiers_version`, `toyyie_sqpn_packaging_timeline_version`.
- On the new plugin's explicit migration screen, COPY the current saved values into namespaced Next options (e.g. `toyyie_sqpn_next_products`, `_workflows`, `_packaging`, `_logistics`, `_home_images`, and corresponding version markers). Preserve all actual values, product ordering, enabled flags, prices/tier ranges, MOQ, dimensions, image attachment IDs/URLs, packaging choices, workflow tiers, logistics settings and country data. Do not use defaults as a replacement for existing saved data.
- Do not call legacy `Toyyie_Squishy_Planner_Data_Next::seed_defaults()`, `get_frontend_config()` or any migration helper during import: source audit shows seed/getter paths can run migrations or write legacy options. Use direct, read-only `get_option()` reads and validate schemas before writing the new namespaced copies.
- Migration must be idempotent and atomic per dataset: dry-run counts/validation first, copy only when Next target is absent or user explicitly chooses re-import; record source version, timestamp, counts and a content hash; verify read-back equality; never overwrite Next's edited data on a later activation.
- Keep old options untouched during migration. New plugin must thereafter read/write only its own namespaced options. It must remain fully functional when old plugin files are deleted and the old options are later archived/removed.
- Do not delete legacy options on the same day as plugin deletion. After backup and successful verification, a separate cleanup action may be offered; default is leave orphaned legacy options untouched until user approves cleanup.

## Inquiry and attachment transition
- The supplied existing planner uses CPT `toyyie_sqpn_inq`, legacy post meta keys, and uploads under `uploads/toyyie-squishy-planner-next-inquiries/YYYY/MM`. No `uninstall.php` was present in the supplied ZIP; deleting plugin files does not by itself migrate or display CPT records, and must not be assumed to delete options or uploads.
- New inquiries must use an independent Next CPT, e.g. `toyyie_sqpn_next_inq`, and Next-specific meta schema, upload directory, download action and mail queue. Avoid duplicate CPT/action/hook registrations while both plugins are temporarily active.
- Before old plugin deletion, new plugin must include a read-only legacy-history compatibility screen for CPT `toyyie_sqpn_inq`. While old plugin is active, detect its existing post type and do not register it again. After old plugin is deleted, register a fallback non-public CPT with the same legacy slug solely to keep historical records visible, plus secure admin-only attachment downloads that validate the stored path remains inside the original legacy upload root. This is compatibility for retained data, not ongoing old-plugin maintenance.
- Do not rewrite historical inquiry records or move old attachments unless a separate verified migration is required. Preserve original IDs, timestamps, meta and files. Confirm that historical records and at least one attachment can still be viewed/downloaded after old plugin deletion.
- New plugin owns all new inquiry submission, S1–S4 flow, uploads, storage, backend admin, notifications and customer email. Test mode is server-authorized, writes only TEST records/isolated files and suppresses customer emails.

## Development and same-day cutover sequence
1. Develop all R1–R4 in the independent Next plugin source tree; no feature work in the temporary read-only Preview plugin.
2. Complete the one-time config copy/import and verify every dataset. New plugin must no longer call or depend on old plugin classes.
3. Complete new inquiry storage/admin/email/upload and legacy inquiry history compatibility.
4. Install Next as a second plugin while 2.6.5 remains active. Use a hidden/noindex page with [toyyie_squishy_planner_next] in server-authorized TEST mode. Test full S1–S4, prices, packaging, shipping, timelines, three branding paths, uploads, TEST records, emails, admin display, old history and downloads.
5. Backup DB and both upload roots. After acceptance, change the Elementor shortcode from [toyyie_squishy_planner] to [toyyie_squishy_planner_next]. Verify the live page and one controlled production inquiry.
6. Only after all checks pass, deactivate and delete the old plugin. Confirm Next works without any old plugin PHP classes, options, routes or active hooks. Historical records/downloads must remain accessible via Next's compatibility layer.
7. Leave old options and legacy upload directory intact until user explicitly approves cleanup. Keep a full backup for rollback.

## Stop conditions
- No permanent runtime reads from old plugin options/classes. Read once, copy, verify, then Next reads its own settings only.
- No new feature code in the temporary read-only Preview package.
- Do not delete old plugin until Next is independent and post-deletion regression tests pass.
- Do not delete historical inquiry records, original attachments, or legacy options during plugin removal.
- Do not claim same-day production cutover is safe until real WordPress acceptance, inquiry tests and backup checks pass.