# Single source of truth — full-version, dual-shortcode upgrade architecture

## Approved user decision (2026-12-08)
Develop the complete upgraded version directly in the existing TOYYIE plugin package. Install it as an in-place upgrade using the same plugin folder/slug, but expose a second stable shortcode for the new full version. The existing production shortcode keeps the 2.6.5 behavior unchanged. The user will switch Elementor from the old shortcode to the new shortcode only after acceptance. This is the approved architecture; do not continue the separate Preview-plugin-as-product architecture.

## Shortcode contract
- Legacy: [toyyie_squishy_planner] — preserve the existing production renderer and business behavior for rollback. Do not silently redirect it to the new renderer.
- New full version: [toyyie_squishy_planner_next] — renders the complete upgraded R1–R4 experience, not a stripped-down preview. It includes the real S1/S2/S3/S4 workflow, production pricing, country/shipping/timeline, three branding paths, file upload, inquiry persistence, backend compatibility, notification/email and attachment handling.
- Test mode: the new shortcode supports a safe test mode (e.g. [toyyie_squishy_planner_next mode="test"]) for the hidden acceptance page. It uses the same UI and validation/business rules but stores test submissions separately, marks them TEST, disables external customer emails, and never pollutes production inquiry records or sales automation. Do not send tests through the real customer inquiry pipeline.
- Production mode: after all acceptance, changing the Elementor shortcode to [toyyie_squishy_planner_next] (without mode=test) routes submissions into the existing production inquiry pipeline and existing backend data format. This shortcode change is the final page cutover; no manual code merge or copy is allowed.
- Keep the legacy shortcode available as rollback until the user explicitly approves retirement. Both renderers may coexist in the same updated plugin.

## Upgrade/install safety
- The package is an in-place update of the existing plugin identity/slug, not a second plugin installation with a new slug. WordPress plugin update must not create a duplicate plugin entry.
- Before installing the upgraded plugin, take backups and run static/source regression tests. The updated plugin's global hooks must be reviewed because they load even when the legacy shortcode renders. Preserve current 2.6.5 hooks and routes or provide backward-compatible wrappers.
- Keep existing options, SKU/product data, historical inquiry records, CPTs, submission action compatibility, email queue, attachment/download permissions and Elementor page URL unchanged.
- Test mode must be explicitly gated server-side; never trust a user-supplied mode=test attribute alone as authorization. Only administrators/authorized testers may view and submit test mode. Test attachments go to isolated storage and test notifications are suppressed or delivered only to a configured test recipient.
- New full-version shortcode must be implemented in the same plugin source tree as the legacy renderer. No independent Preview codebase and no separate copy of templates/business logic.

## Single source of truth and build
- One canonical production plugin source tree. All R1–R4 features are implemented there.
- Generate the test package from that same source by activating test-mode adapters/guards; never manually maintain a second copy.
- Each batch includes source changes, tests, a test-mode build and commit SHA. Production package is built from the same commit.
- Preserve plugin slug/folder and plugin identity. The new shortcode is additive; old shortcode remains intact.
- No production deploy or Elementor shortcode switch until user acceptance and explicit approval.

## Acceptance / cutover sequence
1. Import the clean R1 candidate into the canonical source and complete R1.
2. Implement R2–R4 completely in the same source tree.
3. Install the in-place upgraded plugin package after backup. The existing page continues to use the legacy shortcode and must pass regression tests.
4. Create a hidden/noindex acceptance page using [toyyie_squishy_planner_next mode="test"]; test all UI, uploads, S4, persistence in TEST storage, notifications, historical inquiry visibility and devices.
5. On acceptance, user changes only the Elementor shortcode to [toyyie_squishy_planner_next]. Verify a production test inquiry with an explicitly approved test recipient or controlled protocol, and confirm it appears in the existing backend.
6. Retain [toyyie_squishy_planner] for rollback. If the new version fails, restore the old shortcode; do not delete legacy code immediately.

## Stop conditions
- Do not continue developing the old standalone toyyie-sqpn-r1-preview plugin as a product or add new features to its copied template.
- Do not rename the production plugin slug or replace the existing shortcode implementation.
- Do not perform the final shortcode switch before all R1–R4 and regression tests pass.
- Do not claim that “only shortcode switch” means no installation risk: the in-place plugin upgrade itself must be regression-tested because PHP hooks execute globally.