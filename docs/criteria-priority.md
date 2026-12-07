# Priority scoring stub — the owner

Offline documentation for ranking unfollow candidates. Live fields are stubbed
in `candidates/` CSV output; compute when MCP / mutual graph is wired.

## Effective order (highest first)

1. **Dead / suspended** accounts
2. **Non-mutual + no blue check** + older inactive phases (3.0 → 1.5y)
3. **Non-mutual + blue check** (still inactive)
4. **Mutuals** — manual / careful (never auto)
5. **1.0 year phase** — always **needs approval** (even non-mutual)

## Auto-unfollow vs approval

| Condition | Action |
|-----------|--------|
| Non-mutual + inactive 3.0 / 2.5 / 2.0 / 1.5y (phases 1–4) | **Auto-unfollow OK** (no approval) |
| Phase 5 / 1.0y inactive | **Needs approval** |
| Mutual (follows the owner back) | **Manual / careful** (not auto) |
| Dead / suspended | Highest priority; treat like auto-eligible once listed (still batch-email ≤12) |

## Suggested `priority_score` bands (stub integers; higher = sooner)

| Band | `priority_band` | Score range | Notes |
|------|-----------------|-------------|-------|
| Dead/suspended | `dead_suspended` | 900–999 | Top of queue |
| Non-mutual, no blue, phase 1 (3.0y) | `nonmutual_noblue` | 850–899 | Older phases score higher within band |
| Non-mutual, no blue, phase 2 (2.5y) | `nonmutual_noblue` | 800–849 | |
| Non-mutual, no blue, phase 3 (2.0y) | `nonmutual_noblue` | 750–799 | |
| Non-mutual, no blue, phase 4 (1.5y) | `nonmutual_noblue` | 700–749 | |
| Non-mutual + blue | `nonmutual_blue` | 500–599 | |
| Mutual (any phase 1–4) | `mutual_manual` | 200–299 | Manual review |
| Phase 5 / 1.0y | `phase1y_approval` | 100–199 | Needs owner approval |

Within a band, break ties by older `decoded_last_at` (staler first).

## Stub formula (for when wired)

```
has_blue_check = verified_type not in ("", "none", "null")
is_mutual      = they_follow_owner == true
account_state  = dead | suspended | active | unknown

if account_state in (dead, suspended):
    priority_band, priority_score = dead_suspended, 950
elif years >= 1.0 and phase == 5:  # 1.0y
    priority_band, needs_approval = phase1y_approval, True
    priority_score = 150
elif is_mutual:
    priority_band, auto_unfollow_ok = mutual_manual, False
    priority_score = 250
elif not has_blue_check:
    priority_band = nonmutual_noblue
    auto_unfollow_ok = years >= 1.5  # phases 1–4
    priority_score = 700 + int((years - 1.5) * 50)  # illustrative
else:
    priority_band = nonmutual_blue
    auto_unfollow_ok = years >= 1.5
    priority_score = 550
```

Exact weights can be tuned; schema fields are the contract.

## Batch email

Every executed batch (≤12): name/handle list → `the owner`  
The batch email template is not included in this public copy.
