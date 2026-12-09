# TOYYIE Squishy Planner Next — standalone replacement and one-time migration

## User-approved architecture
Develop a separate, complete replacement plugin. The old 2.6.5 plugin is only a one-time migration source and temporary rollback copy during acceptance. After the new plugin is independently verified and Elementor switches to its new shortcode, the user intends to delete the old plugin.

## Plugin identities — verified against the supplied 2.6.5 ZIP
- Legacy plugin display name: TOYYIE Squishy Planner.
- Legacy plugin directory/slug: `toyyie-squishy-planner-next`.
- Legacy shortcode: `[toyyie_squishy_planner]`.
- Legacy inquiry CPT: `toyyie_sqpn_inq`; legacy submission action: `toyyie_sqpn_submit_quote`.
- New plugin display name: TOYYIE Squishy Planner Next.
- New plugin directory/slug: `toyyie-squishy-planner-nextgen`. This is intentionally different because the old plugin already occupies `toyyie-squishy-planner-next`; reusing that directory would overwrite the old plugin instead of creating a second plugin entry.
- New shortcode: `[toyyie_squishy_planner_next]`.
- Use unique PHP classes/constants/hooks/actions/REST routes/nonces/script/style handles/settings keys/CPT/meta keys/upload directory to avoid collisions while both plugins are active.

## One-time configuration migration
The supplied 2.6.5/2.6.6 source defines legacy options:
- `toyyie_sqpn_products`
- `toyyie_sqpn_workflows`
- `toyyie_sqpn_packaging`
- `toyyie_sqpn_logistics`
- `toyyie_sqpn_home_images`
- `toyyie_sqpn_product_names_version`
- `toyyie_sqpn_production_tiers_version`
- `toyyie_sqpn_packaging_timeline_version`

New plugin copies saved values once to Next-prefixed options. Do not invoke legacy classes/getters that can seed or rewrite old settings. Migration must dry-run, validate schema/counts, copy idempotently, read back and compare, record source version/time/count/hash, and never overwrite later Next edits. Keep legacy options untouched; do not delete them during plugin uninstall.

After import, Next reads and writes only its own option namespace. It must run without any legacy plugin class, option or active hook.

## Inquiry and attachment transition
- New inquiries use a new CPT, e.g. `toyyie_sqpn_next_inq`, with Next-specific meta, upload root, secure download route and mail handling.
- Existing 2.6.5 inquiries use CPT `toyyie_sqpn_inq` and `_toyyie_sqpn_*` meta. When the old plugin is active, Next must not register the same CPT again. After old plugin deletion, Next registers a non-public fallback CPT with that legacy slug solely to keep historical records visible, plus an admin-only secure attachment download route. Preserve original IDs, timestamps, meta and files; do not rewrite or move history without a separately verified need.
- New TEST submissions and files must be isolated from live customer records and notifications.
- The handoff's `class-toyyie-sqpn-legacy-inquiries.php` handles a much older CPT `toyyie_squishy_inq` (source catalog-1.4.0); it is not a substitute for preserving current 2.6.5 `toyyie_sqpn_inq` history. Audit and retain that older compatibility only if the current site's data needs it.

## Development and cutover
1. All R1–R4 work is in the new plugin's one source tree `toyyie-squishy-planner-nextgen/`; no feature work in the temporary read-only Preview plugin.
2. Complete R1 first and give the user a Next R1 test install package.
3. Continue R2–R4 on the same Next source tree, with each batch separately committed and tested.
4. Complete one-time configuration copy, independent inquiry handling, old history visibility and attachment verification.
5. Install Next as a second plugin while old 2.6.5 remains active. Test on a hidden/noindex page using the new shortcode and server-authorized TEST mode.
6. Back up DB and uploads. After user acceptance, change Elementor from `[toyyie_squishy_planner]` to `[toyyie_squishy_planner_next]`, verify the production page and a controlled inquiry.
7. Verify Next still works after old plugin deactivation/deletion and that historical inquiries/attachments remain accessible. Only then delete old plugin. Keep old options and old upload directory until the user separately approves cleanup.

## Stop conditions
- Never use the old plugin directory as the new plugin directory.
- No permanent runtime reads from old options/classes. Read once, copy, verify, then Next uses its own settings.
- Do not delete legacy inquiries, original attachments, old options or upload directory during plugin removal.
- Do not claim same-day cutover is safe until real WordPress, upload, inquiry, email, admin and post-deletion regression tests pass.
