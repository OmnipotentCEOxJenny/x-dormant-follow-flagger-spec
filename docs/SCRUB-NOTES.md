# Public-release notes (Dec 7, 2026)

The scripts and docs in this repository are copies of paused R&D files, scrubbed for public release:

- The batch notification email address was removed from `scripts/score_inactive.py` (the `BATCH_EMAIL_TO` constant and the lines that printed it). Those lines now say "the owner".
- The owner's X handle and first name were replaced with "the owner" in the scripts and docs.
- No data files, scan results, account lists, follower or account data, IDs, tokens or keys are included. The long numbers in the phase tables are date-derived cutoff values for X post IDs (snowflake floors), not account IDs.
- `docs/criteria-priority.md` is a copy of the internal `docs/PRIORITY.md`.

The scripts are labeled: paused, incomplete design scripts (scoring parts are stubs, no tests), not a working product.
