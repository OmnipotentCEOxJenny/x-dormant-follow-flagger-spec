# Unfollowing Inactive Accounts at Scale

**Author:** the owner  
**Audience:** Elon Musk and X staff  
**Status:** Outline (one page) · Full PDF + X thread to follow  
**Date:** 2026-10-06 (ET)

---

## 1. Problem

- Accounts that follow many people hit the **~7,500 following cap** and cannot follow new friends, collaborators, or accounts of interest without first unfollowing others.
- The product unfollow path is poorly suited to large-scale cleanup: no bulk inactive filter, weak signals for dead/suspended accounts, and high manual cost to free even a modest number of slots.
- Freeing the Follow Cap matters because active users stay stuck near the limit while following lists accumulate long-inactive, non-reciprocal, or dead accounts.

## 2. Goal

- The goal is Reclaiming Follow Slots: free **safe room under the follow limit** so the pilot account can follow friends and new connections without aggressive or indiscriminate mass-unfollowing.
- Prefer accounts that add little ongoing value (inactive, non-mutual, unverified, dead/suspended) while protecting mutuals and recent activity.

## 3. Method (pilot process)

What we build is Safe Unfollow at Scale: paced, prioritized cleanup rather than bulk deletion.

| Element | Approach |
|--------|----------|
| Inactivity phases | Oldest first: **3.0 → 2.5 → 2.0 → 1.5 → 1.0 years** with no posts *and* no replies since each cutoff |
| Priority | (1) dead/suspended → (2) non-mutual, no blue check → (3) non-mutual + blue → (4) mutuals (manual) → (5) 1.0y phase (approval required) |
| Auto vs approval | Non-mutuals in phases 1–4 may auto-batch; **1.0y and all mutuals need approval** |
| Pace | **≤12 unfollows / hour**, irregular hours |
| Audit | Email name/handle list per batch; append refollow-capable log |

Offline scoring from the account data archive; live unfollow only via paced, logged actions (no bulk scrapers).

## 4. Compliance

- Respect **API rate limits** and documented endpoints; no automation that exceeds published quotas.
- **No Terms-of-Service–breaking** behavior: no credential stuffing, no unauthorized scraping beyond allowed APIs/archive, no evasion of limits.
- Batches are small, paced, and attributable; every action is logged for review/refollow.

## 5. Pilot account

- The Inactive Follow Cleanup Pilot runs on **the owner**.
- Stack: archive parse → phased inactivity score → priority bands → ≤12/hr batches + email audit.
- Following count at start / room needed: **[TBD]**

## 6. Results (placeholders)

| Metric | Value |
|--------|------:|
| Following count (start) | [TBD] |
| Candidates by phase (3.0 / 2.5 / 2.0 / 1.5 / 1.0y) | [TBD] |
| Unfollowed (total) | [TBD] |
| Of which: dead/suspended / non-mutual no-blue / other | [TBD] |
| Following count (after pilot) | [TBD] |
| Slots freed / room to follow friends | [TBD] |
| Refollows / false positives | [TBD] |
| Hours elapsed / rate incidents | [TBD] |

## 7. Recommendations for product

1. **Native inactive-unfollow tools** — filter following by last post/reply age; optional “no activity since …” bulk select with confirmation.
2. **Dead/suspended cleanup** — one-click remove follows of unavailable accounts; surface count near the follow limit.
3. **Non-mutual + inactivity signals** — optional sort/filter (reciprocity, verification) without forcing mass actions.
4. **Cap UX** — when near ~7.5k, prompt with estimated reclaimable inactive/dead follows before blocking new follows.
5. **Audit trail** — exportable unfollow history to support mistakes and refollow.

---

*Deliverables later: polished PDF of this paper + short X thread summarizing problem, method, and product asks. Metrics marked [TBD] filled after the pilot run.*

## 8. Risks and mitigations

| Risk | Mitigation |
|------|------------|
| Connected X tools cannot yet list following or unfollow | Use official data archive for the following set; pause live unfollow until a compliant API path exists |
| Protected, suspended, or deleted accounts obscure last activity | Flag for manual review; do not auto-unfollow without a clear status |
| False positives (accounts the owner still values) | Refollow log + emailed batch lists; easy reverse |
| Non-mutual auto-unfollow of someone she cares about | Whitelist option; start with oldest/dead/no-blue first |
| Rate limits / aggressive-behavior signals | Cap at 12/hour, irregular hours; pause on 429 |
| Batch notifications for non-Gmail/Outlook users | Native connectors work smoothly with Gmail and Microsoft Outlook; for other providers, deliver audit lists to any address the user provides |
