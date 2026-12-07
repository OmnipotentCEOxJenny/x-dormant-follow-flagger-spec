```text
+------------------------------------------------------------------+
|                                                                  |
|                 X DORMANT-ACCOUNT FOLLOW FLAGGER                 |
|                                                                  |
|   Spec for a tool that flags long-inactive, non-reciprocal       |
|   follows so the user can free follow slots for real connections.|
|                                                                  |
+------------------------------------------------------------------+
```

**Spec / idea; nothing shipped.** Paused until Rob says otherwise.

> **The scripts in `scripts/` are paused, incomplete design scripts (scoring parts are stubs, no tests), not a working product.**

This repository holds a spec plus those paused scripts and two design docs. It contains no data files, scan results or account lists.

## Goal

Flag long-inactive, non-reciprocal follows (accounts the user follows that don't follow back) so the user can free follow slots for real connections. Oldest inactivity first, in phases: 3.0, 2.5, 2.0, 1.5, then 1.0 years with no posts and no replies. Pace cap: 12 per hour. Mutuals and the 1-year group need approval.

## What's in this repository

| Path | What it is |
|---|---|
| `README.md` | This spec |
| `docs/criteria-priority.md` | Criteria doc: the phased inactivity plan and the priority bands (a stub design; copied from the internal `docs/PRIORITY.md`) |
| `docs/white-paper-outline.md` | White paper outline, "Unfollowing Inactive Accounts at Scale" (Oct 6, 2026). Its results table is all [TBD] |
| `scripts/score_inactive.py` | Paused, incomplete design script (scoring parts are stubs, no tests), not a working product |
| `scripts/parse_following.py` | Paused, incomplete design script that reads the followed-account IDs from an X data-archive `following.js`; not a working product |
| `docs/SCRUB-NOTES.md` | What was removed for public release |
| `LICENSE` | MIT |

## What exists so far

- A paused R&D folder on the author's computer: the two scripts above (668 lines together) plus a README and docs. The scoring and priority parts are still stubs. There are no tests. The toolkit's README says the scripts do not call unfollow APIs.
- The white paper outline (included here). Its results table is all [TBD].
- A scan on Nov 3, 2026: 609 accounts flagged; 0 unfollowed. (Counts only; no account lists are included.)
- A daily log on Nov 18, 2026: a follower-cleanup list was emailed to Rob; "no unfollowing was done." The same log records that a paid version was checked and found "not workable as designed" under X's API pricing and policies.

**Note on "auto":** the criteria doc, the white paper outline and the scoring script describe "auto-unfollow" for non-mutuals in phases 1–4. Nothing in this toolkit unfollows on its own. Its README says the scripts do not call unfollow APIs, and 0 accounts have been unfollowed. Under the compliance note below, any unfollowing would be done by hand.

## Compliance note

X's automation rules ban following or unfollowing "in a bulk, aggressive, or indiscriminate manner" and forbid scripting the X website ([help.x.com/en/rules-and-policies/x-automation](https://help.x.com/en/rules-and-policies/x-automation)). A flag-only design, where the user unfollows by hand, is the compliant path.

## Credits

- Inventor and publisher: Rob Domaine / Omnipotent Media LLC
- Builder: Jenny Echo

License: MIT. Free to use.

Repository and homepage: https://github.com/OmnipotentCEOxJenny/x-dormant-follow-flagger-spec
