# WordPress Plugin Implementation Standard — TOYYIE Squishy Planner Next

This guide records the implementation rules derived from the official WordPress Plugin Developer Handbook and GitHub Git Database API documentation. It applies to all Next development work.

## 1. Work directly on GitHub

The canonical source is the GitHub repository branch `next-development`. Do not create the feature implementation in a separate local-only codebase and later try to remember to copy it back.

For every code change:
1. Read the current branch head and the exact source files to be changed.
2. Make a narrowly scoped change against the current source.
3. Commit the change to `next-development` on GitHub.
4. Read the committed files back from GitHub and verify the commit/tree.
5. Record the commit SHA, changed paths, checks run, and remaining gaps.
6. Build ZIP artifacts from the committed tree; do not use a stale local copy as the source of truth.

For multi-file atomic commits, use the Git Database sequence: create blobs, create a tree based on the current tree, create a commit with the current head as parent, then update the branch ref with an expected-head check. This is the GitHub-supported way to write a coordinated change without a local git checkout. Never force-update the branch to hide a conflict.

## 2. Plugin identity and bootstrap

- Plugin display name: TOYYIE Squishy Planner Next.
- Directory/slug: `toyyie-squishy-planner-next`.
- Main file: `toyyie-squishy-planner-next.php`.
- Shortcode: `[toyyie_squishy_planner_next]`.
- Use a unique namespace/prefix for all classes, functions, constants, options, transients, hooks, AJAX actions, REST routes, nonces, script/style handles, and data keys.
- Main file contains the WordPress plugin header, an `ABSPATH` direct-access guard, constants, dependency loading, and a single bootstrap entry point.
- Organize implementation into `includes/`, `admin/`, `public/`, `assets/`, `templates/`, and `languages/`. Keep business logic separate from presentation.

## 3. WordPress-native implementation

- Use WordPress hooks and APIs rather than editing WordPress core or depending on theme internals.
- Register the shortcode with `add_shortcode()`. Its callback must RETURN markup (not echo), normalize attributes with `shortcode_atts()`, and enqueue front-end assets only when the shortcode is rendered.
- Use the Options API / Settings API for durable plugin configuration. Register settings and sanitization callbacks; do not build a custom unsafe settings POST handler where core APIs suffice.
- Use a custom post type for inquiry records when it fits the data model; use post meta for inquiry fields and retain attachment metadata. Do not duplicate-register a legacy post type while the legacy plugin is active.
- Register activation/deactivation/uninstall behavior deliberately. Deactivation must not erase customer data. Uninstall must never silently delete inquiry history or uploads; destructive cleanup requires an explicit user choice and verified backup.
- Avoid loading admin-only code on the public site and public-only code in admin when not needed.

## 4. Security requirements

Every request and data boundary must be treated as untrusted:
- Verify user capability on admin actions; a nonce is CSRF protection, not authorization.
- Verify nonces for state-changing requests.
- Sanitize/validate incoming fields according to expected type and business rules.
- Escape output at the point of rendering (`esc_html`, `esc_attr`, `esc_url`, or constrained `wp_kses`).
- Use `$wpdb->prepare()` for custom SQL; prefer WordPress APIs where possible.
- Validate upload size, allowed MIME types/extensions, upload errors, and ownership/access rules. Store uploads outside public direct-access paths where practical; use authenticated download handlers and path containment checks.
- Do not trust client-side totals, prices, country, shipping choice, or ETA. Recalculate and validate business-critical values server-side.
- Test mode must be authorized server-side and must isolate TEST inquiries, files, and notifications from live customer data.

## 5. Next-specific migration rules

- Legacy plugin is a one-time migration source only; Next must be independent after import.
- Read legacy option values without invoking legacy classes or getters that may seed defaults or write legacy settings.
- Copy to Next-prefixed option keys only after dry-run schema/count validation. Migration must be idempotent, record source version/time/count/hash, read back and compare, and never overwrite existing Next edits on later activation.
- Keep old options, historical inquiry records, and original uploads intact until a separately approved cleanup.
- Before legacy deletion, Next must independently render, submit, store, notify, and display new inquiries; retain historical inquiry visibility/download access after the old plugin is removed.

## 6. Required checks for each implementation batch

- PHP syntax lint for every changed PHP file.
- Static scan for duplicate/global names and accidental legacy option writes.
- Verify plugin header, directory, shortcode, unique action/route/nonce/asset handles.
- Verify shortcode returns markup and assets are loaded only where needed.
- Verify admin capability + nonce + validation + escaping on every write path.
- Verify migration dry-run and read-back parity without modifying legacy options.
- Test desktop/tablet/mobile responsive rendering and no horizontal overflow.
- Test S1–S4, server-side price/timeline recalculation, upload validation, inquiry persistence, admin display, email routing, and attachment downloads.
- Run with `WP_DEBUG` enabled in a real WordPress test environment; record environment/version and actual results. Do not label offline mocks as WordPress acceptance.
- Do not claim a test passed unless the exact test was executed and its evidence is recorded.

## 7. Source references

- WordPress Plugin Developer Handbook: https://developer.wordpress.org/plugins/
- Plugin Basics: https://developer.wordpress.org/plugins/plugin-basics/
- Best Practices: https://developer.wordpress.org/plugins/plugin-basics/best-practices/
- Shortcodes: https://developer.wordpress.org/plugins/shortcodes/
- Settings API: https://developer.wordpress.org/plugins/settings/settings-api/
- Learn WordPress — secure plugin development: https://learn.wordpress.org/tutorial/introduction-to-securely-developing-plugins/
- GitHub REST Git Database API: https://docs.github.com/en/rest/git
- GitHub guide — interact with Git database: https://docs.github.com/en/rest/guides/using-the-rest-api-to-interact-with-your-git-database
