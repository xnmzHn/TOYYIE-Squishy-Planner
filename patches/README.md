# R3 2.6.8 patch set

This branch stores the exact source diff as a gzip-compressed, base64 text patch split into ordered parts. The patch is reproducible against one approved baseline only:

- Baseline: `TOYYIE-Squishy-Planner-2.6.7.zip`
- Required SHA-256: `ee0537d1bafa7d20e0420eb94c7f6535743aa5f5003c1b362fc7b76cdad52463`
- Plugin directory: `toyyie-squishy-planner-next`
- Shortcode: `[toyyie_squishy_planner]`

Run `scripts/apply-r3-2.6.8.sh /absolute/path/TOYYIE-Squishy-Planner-2.6.7.zip /absolute/path/TOYYIE-Squishy-Planner-2.6.8.zip` from a machine with Bash, unzip, zip, patch, gzip and base64 installed.

The script refuses any input ZIP whose SHA-256 does not match the approved 2.6.7 baseline. It changes only the tracked files represented by the patch. The full WordPress plugin source ZIP is not checked into this repository; the patch plus baseline fingerprint is the reproducible source-control record for this R3 increment.
