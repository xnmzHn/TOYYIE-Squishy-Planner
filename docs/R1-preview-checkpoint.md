# R1 isolated preview checkpoint

Status: implemented locally, offline fixture checks passed; live WordPress verification pending. No production deployment.

- Separate preview plugin slug `toyyie-sqpn-r1-preview`; shortcode `[toyyie_sqpn_r1_preview]` opens an administrator-only standalone GET view. Capability and nonce guards; no public route, no production submission nonce, no email, upload, analytics or option writes. The preview reads only the existing products, workflows, packaging and homepage-image options through a restricted read-only adapter. No production migration/seed calls.
- R1 hero prices and production ranges derive from saved config. Packaging MOQ 100; custom packaging 100–4,999: 10–15 days, 5,000+: 15–20 days with the approved configuration; amounts never hardcoded as fallbacks.
- Removed 17 unreferenced old frontend assets from the local clean candidate; archived 37 historical QA files outside runtime. Removed 49 obsolete CSS rules; corrected the original catalog decorative pseudo-element's right offset from -190px to 0.
- Tests: PHP/JS lint; ten pure PHP hero facts tests; three 76-synthetic-SKU server HTML fixtures; six access-boundary fixture checks; five offline Chromium viewports (1440, 1024, 768, 390, 320px). Steps 1–3 and local-only validation notice passed, no POST or JS page errors. No horizontal overflow after correction. Offline DOM fixture is not live WordPress or real data validation.
- Actual production 2.6.5 remains unmodified. Original 2.6.6 is an uninstalled homepage candidate. Final hero images pending. R2/R3/R4 and actual WordPress acceptance not completed.

Local artifacts:
- `TOYYIE-R1-Preview-0.1.0.zip` SHA256 `14b63b2bffe1af0867b527d2a763b02864219f4d2d459a9fc3c3bc07340c1258` — standalone read-only test plugin.
- `TOYYIE-R1-clean-source-handoff.zip` SHA256 `ca15f012634e4460c280c672fff82b91c87300140ae452e71347249df02c3b6f` — source, historical reports, preview and reproducible tests; not an install package.

Repository is still a partial source checkpoint: full original baseline, local candidate and image assets not yet imported. Do not treat this branch as a deployable release.
