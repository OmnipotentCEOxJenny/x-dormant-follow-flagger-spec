#!/usr/bin/env python3
"""PAUSED, INCOMPLETE DESIGN SCRIPT (scoring parts are stubs, no tests). NOT A WORKING PRODUCT.

Score followed accounts for inactivity (offline scaffolding).
Scrubbed for public release (Dec 7, 2026): the batch notification email address
and the owner's handle were removed; no data is included.
Policy (owner R&D) — phased plan:
  Candidate = no posts AND no replies since the phase cutoff.
  Reference date: 2026-10-06 (ET / America/New_York calendar day; cutoffs stored as UTC midnight).
  Priority (highest first): dead/suspended → non-mutual+no blue+older phases
    → non-mutual+blue → mutuals (manual) → 1.0y phase needs approval.
  Auto-unfollow OK (no approval): non-mutuals inactive 3/2.5/2/1.5y (phases 1–4).
  Phase 5 (1.0y) always needs approval. Mutuals = manual/careful.
  Batch email ≤12 name/handle lines → the owner (audit notification only).
  Never call unfollow APIs (none available). No live unfollows from this toolkit.

Phases (years inactive → cutoff UTC → snowflake floor):
  1  3.0y  2023-10-06T00:00:00Z  1710082439377846272  (auto if non-mutual)
  2  2.5y  2024-04-06T00:00:00Z  1776399418782646272  (auto if non-mutual)
  3  2.0y  2024-10-06T00:00:00Z  1842716398187446272  (auto if non-mutual)
  4  1.5y  2025-04-06T00:00:00Z  1908670989726646272  (auto if non-mutual)
  5  1.0y  2025-10-06T00:00:00Z  1974987969131446272  (needs approval)

When wired to user-X MCP (NOT required for this scaffolding):
  1. get_users_by_id → username, name, protected, most_recent_tweet_id, verified_type
  2. Mutual / dead-suspended signals → is_mutual, account_state, has_blue_check
  3. Decode snowflake → decoded_last_at; compare to phase snowflake floor
  4. Confirm with get_users_posts(id=..., start_time=CUTOFF_ISO) — include replies
  5. Candidate iff tweet_count == 0; fill priority_band / priority_score stubs
  6. Pace: ≤12/batch, ~12/hour random hours; email batches; log refollow_log.csv

Usage:
    python3 score_inactive.py --help
    python3 score_inactive.py --list-phases
    python3 score_inactive.py --phase 1 --dry-run
    python3 score_inactive.py --years 2.5 --dry-run
    python3 score_inactive.py --phase 1 data/following_ids.csv -o candidates/phase1.csv
"""

from __future__ import annotations

import argparse
import csv
import sys
from calendar import monthrange
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

# --- Policy constants ---------------------------------------------------------

REFERENCE_DATE = datetime(2026, 10, 6, 0, 0, 0, tzinfo=timezone.utc)
TWITTER_EPOCH_MS = 1288834974657

# Phase number → years inactive (must run in order 1→5)
PHASE_YEARS: dict[int, float] = {
    1: 3.0,
    2: 2.5,
    3: 2.0,
    4: 1.5,
    5: 1.0,
}

CANDIDATE_FIELDS = [
    "phase",
    "years",
    "cutoff_iso",
    "snowflake_floor",
    "user_id",
    "username",
    "name",
    "most_recent_tweet_id",
    "decoded_last_at",
    "tweet_count_since_cutoff",
    "protected",
    "status",  # candidate | active | unknown | protected | error
    # Priority stubs (see docs/criteria-priority.md) — empty until MCP/mutual graph wired
    "account_state",  # active | dead | suspended | unknown
    "is_mutual",
    "verified_type",  # none/empty = no blue check
    "has_blue_check",
    "priority_band",  # dead_suspended | nonmutual_noblue | nonmutual_blue | mutual_manual | phase1y_approval
    "priority_score",  # higher = unfollow sooner
    "auto_unfollow_ok",  # non-mutual + phases 1–4
    "needs_approval",  # phase 5 (1.0y) or mutuals / holds
    "notes",
]

# Phases that may auto-unfollow non-mutuals without owner approval
AUTO_UNFOLLOW_PHASES = {1, 2, 3, 4}  # 3.0, 2.5, 2.0, 1.5 years
# Batch notification email removed for public release (see README).
BATCH_MAX = 12


@dataclass(frozen=True)
class PhasePolicy:
    phase: int | None
    years: float
    cutoff: datetime
    cutoff_iso: str
    snowflake_floor: int


# --- Date / snowflake helpers -------------------------------------------------

def add_months(dt: datetime, months: int) -> datetime:
    """Shift calendar months, clamping day to end-of-month when needed."""
    y = dt.year + (dt.month - 1 + months) // 12
    m = (dt.month - 1 + months) % 12 + 1
    d = min(dt.day, monthrange(y, m)[1])
    return dt.replace(year=y, month=m, day=d)


def snowflake_to_datetime(snowflake_id: int | str) -> datetime:
    """Decode a Twitter/X snowflake id to UTC datetime."""
    sid = int(snowflake_id)
    ms = (sid >> 22) + TWITTER_EPOCH_MS
    return datetime.fromtimestamp(ms / 1000.0, tz=timezone.utc)


def datetime_to_snowflake_floor(dt: datetime) -> int:
    """Lowest snowflake id that could be minted at or after dt (UTC)."""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    else:
        dt = dt.astimezone(timezone.utc)
    ms = int(dt.timestamp() * 1000)
    return max(0, (ms - TWITTER_EPOCH_MS) << 22)


def years_to_cutoff(years: float, reference: datetime = REFERENCE_DATE) -> datetime:
    """Cutoff = reference minus years (half-years via whole months: years * 12)."""
    if years <= 0:
        raise ValueError(f"years must be positive, got {years}")
    months = -int(round(years * 12))
    if abs(years * 12 - round(years * 12)) > 1e-9:
        raise ValueError(
            f"years={years} is not a multiple of 0.5 (need whole months); "
            "use 3.0, 2.5, 2.0, 1.5, or 1.0"
        )
    return add_months(reference, months)


def resolve_policy(
    phase: int | None = None,
    years: float | None = None,
) -> PhasePolicy:
    """Build PhasePolicy from --phase and/or --years (default phase 1 / 3.0y)."""
    if phase is not None and years is not None:
        expected = PHASE_YEARS.get(phase)
        if expected is None:
            raise ValueError(f"unknown phase {phase}; valid: {sorted(PHASE_YEARS)}")
        if abs(expected - years) > 1e-9:
            raise ValueError(
                f"--phase {phase} is {expected}y but --years {years} was given"
            )
        y = expected
        p: int | None = phase
    elif phase is not None:
        if phase not in PHASE_YEARS:
            raise ValueError(f"unknown phase {phase}; valid: {sorted(PHASE_YEARS)}")
        y = PHASE_YEARS[phase]
        p = phase
    elif years is not None:
        y = float(years)
        # Map known years back to phase number when it matches a plan phase
        p = next((k for k, v in PHASE_YEARS.items() if abs(v - y) < 1e-9), None)
    else:
        y = PHASE_YEARS[1]
        p = 1

    cutoff = years_to_cutoff(y)
    floor = datetime_to_snowflake_floor(cutoff)
    iso = cutoff.strftime("%Y-%m-%dT%H:%M:%SZ")
    return PhasePolicy(
        phase=p,
        years=y,
        cutoff=cutoff,
        cutoff_iso=iso,
        snowflake_floor=floor,
    )


def is_before_cutoff(
    snowflake_id: int | str | None,
    snowflake_floor: int,
) -> bool | None:
    """True if snowflake is strictly before floor; None if unknown."""
    if snowflake_id is None or str(snowflake_id).strip() == "":
        return None
    try:
        return int(snowflake_id) < snowflake_floor
    except (TypeError, ValueError):
        return None


def list_phases_table() -> str:
    lines = [
        "Phased inactive plan (reference 2026-10-06 ET → cutoffs UTC midnight)",
        "Run in order; clear/approve each phase before the next.",
        "",
        f"{'Phase':<6} {'Years':<6} {'Cutoff (UTC)':<22} {'Snowflake floor'}",
        f"{'-'*6} {'-'*6} {'-'*22} {'-'*19}",
    ]
    for phase, years in PHASE_YEARS.items():
        pol = resolve_policy(phase=phase)
        lines.append(
            f"{phase:<6} {years:<6} {pol.cutoff_iso:<22} {pol.snowflake_floor}"
        )
    lines.append("")
    lines.append("Auto-unfollow (non-mutuals only): phases 1–4 (3.0–1.5y). Phase 5 needs approval.")
    lines.append("Priority: dead/suspended > nonmutual+noblue+older > nonmutual+blue > mutuals > 1.0y.")
    lines.append(f"Batch email ≤{BATCH_MAX} name/handle → the owner (audit notification only).")
    lines.append("Pace: ~12/hour random hours. Log → logs/refollow_log.csv. No unfollow APIs.")
    return "\n".join(lines)


# --- Offline scoring stub -----------------------------------------------------

def load_ids(path: Path) -> list[str]:
    """Load user_id column from CSV (or one-id-per-line)."""
    ids: list[str] = []
    with path.open(encoding="utf-8", errors="replace") as fh:
        sample = fh.read(4096)
        fh.seek(0)
        if "user_id" in sample.splitlines()[0] if sample else False:
            reader = csv.DictReader(fh)
            for row in reader:
                uid = (row.get("user_id") or "").strip()
                if uid:
                    ids.append(uid)
        else:
            for line in fh:
                uid = line.strip().split(",")[0].strip()
                if uid and uid.lower() != "user_id":
                    ids.append(uid)
    return ids


def phase_needs_approval(policy: PhasePolicy) -> bool:
    """Phase 5 (1.0y) always needs owner approval."""
    if policy.phase == 5 or abs(policy.years - 1.0) < 1e-9:
        return True
    return False


def phase_auto_unfollow_eligible(policy: PhasePolicy) -> bool:
    """Phases 1–4 (3.0–1.5y) may auto-unfollow *non-mutuals* without approval."""
    if policy.phase is not None:
        return policy.phase in AUTO_UNFOLLOW_PHASES
    return policy.years >= 1.5 and abs(policy.years - 1.0) > 1e-9


def priority_score_stub(
    *,
    account_state: str = "",
    is_mutual: bool | None = None,
    has_blue_check: bool | None = None,
    policy: PhasePolicy,
) -> tuple[str, str, str, str]:
    """Offline priority stub → (band, score, auto_ok, needs_approval).

    Returns empty strings when signals unknown (default offline path).
    When signals are provided, applies docs/criteria-priority.md bands.
    """
    # Offline default: leave blank except phase-5 approval flag hint in notes
    if not account_state and is_mutual is None and has_blue_check is None:
        needs = "true" if phase_needs_approval(policy) else ""
        auto = ""
        return "", "", auto, needs

    state = (account_state or "unknown").lower()
    if state in ("dead", "suspended"):
        return "dead_suspended", "950", "true", "false"

    if phase_needs_approval(policy):
        return "phase1y_approval", "150", "false", "true"

    if is_mutual is True:
        return "mutual_manual", "250", "false", "true"

    auto_ok = "true" if phase_auto_unfollow_eligible(policy) else "false"
    if has_blue_check is True:
        return "nonmutual_blue", "550", auto_ok, "false" if auto_ok == "true" else "true"

    # non-mutual, no blue — older phases score higher within 700–899
    years = policy.years
    # illustrative: 3.0→880, 2.5→830, 2.0→780, 1.5→730
    score = int(730 + (years - 1.5) * 100)
    return "nonmutual_noblue", str(score), auto_ok, "false" if auto_ok == "true" else "true"


def score_offline_stub(user_ids: list[str], policy: PhasePolicy) -> list[dict]:
    """Produce empty/unknown candidate rows — no live MCP."""
    phase_label = str(policy.phase) if policy.phase is not None else ""
    band, score, auto_ok, needs = priority_score_stub(policy=policy)
    rows: list[dict] = []
    for uid in user_ids:
        rows.append(
            {
                "phase": phase_label,
                "years": str(policy.years),
                "cutoff_iso": policy.cutoff_iso,
                "snowflake_floor": str(policy.snowflake_floor),
                "user_id": uid,
                "username": "",
                "name": "",
                "most_recent_tweet_id": "",
                "decoded_last_at": "",
                "tweet_count_since_cutoff": "",
                "protected": "",
                "status": "unknown",
                "account_state": "",
                "is_mutual": "",
                "verified_type": "",
                "has_blue_check": "",
                "priority_band": band,
                "priority_score": score,
                "auto_unfollow_ok": auto_ok,
                "needs_approval": needs,
                "notes": (
                    "offline stub — wire user-X MCP + mutual/blue/dead signals; "
                    f"get_users_posts since {policy.cutoff_iso} (include replies); "
                    f"floor {policy.snowflake_floor}; phase={phase_label or 'n/a'} "
                    f"years={policy.years}; batch ≤{BATCH_MAX} → the owner; "
                    "priority: dead/suspended > nonmutual+noblue+older > "
                    "nonmutual+blue > mutuals manual > 1.0y approval"
                ),
            }
        )
    return rows


def write_candidates(rows: list[dict], out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=CANDIDATE_FIELDS)
        writer.writeheader()
        writer.writerows(rows)


def default_output_path(policy: PhasePolicy) -> Path:
    if policy.phase is not None:
        return Path(f"candidates/phase{policy.phase}_candidates.csv")
    label = str(policy.years).replace(".", "p")
    return Path(f"candidates/years{label}_candidates.csv")


def mcp_scoring_plan(policy: PhasePolicy) -> str:
    """Human-readable plan for when MCP is wired (no API calls here)."""
    phase_s = str(policy.phase) if policy.phase is not None else "custom"
    auto = phase_auto_unfollow_eligible(policy)
    needs = phase_needs_approval(policy)
    return f"""
When wiring user-X MCP (do not call unfollow — APIs unavailable):

  phase            = {phase_s}
  years            = {policy.years}
  CUTOFF_ISO       = {policy.cutoff_iso}
  SNOWFLAKE_FLOOR  = {policy.snowflake_floor}
  verified floor   = {datetime_to_snowflake_floor(policy.cutoff)}
  reference date   = {REFERENCE_DATE.strftime('%Y-%m-%d')} (ET calendar / UTC midnight cutoffs)
  auto_unfollow_ok (if non-mutual) = {auto}
  needs_approval (phase 5 / 1.0y)   = {needs}
  batch email      = the owner (≤{BATCH_MAX} name/handle lines)

  Priority (highest first):
    dead/suspended → non-mutual+no blue+older phases → non-mutual+blue
    → mutuals (manual) → 1.0y needs approval

  For each user_id in following_ids.csv:
    A. get_users_by_id → username, name, protected, most_recent_tweet_id,
       verified_type; detect dead/suspended → account_state
    B. Mutual check → is_mutual; has_blue_check from verified_type
    C. decoded_last_at = snowflake_to_datetime(most_recent_tweet_id)
    D. get_users_posts(id=..., start_time={policy.cutoff_iso}, max_results=5)
       — do NOT pass exclude=replies (replies = activity)
    E. Candidate iff tweet_count_since_cutoff == 0
    F. Fill priority_band / priority_score / auto_unfollow_ok / needs_approval
       (docs/criteria-priority.md); sort highest first
    G. Batches of ≤{BATCH_MAX}: email name/handle list to the owner;
       pace ~12/hour random hours; log logs/refollow_log.csv
    H. Auto-OK only for non-mutuals in phases 1–4; approve phase 5 + mutuals
""".strip()


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description=(
            "Offline scaffolding: score inactive follows by phase "
            "(3.0→1.0 years). Documents user-X MCP wiring; no live calls / "
            "no unfollow."
        )
    )
    p.add_argument(
        "ids_csv",
        nargs="?",
        type=Path,
        default=Path("data/following_ids.csv"),
        help="CSV with user_id column (default: data/following_ids.csv)",
    )
    p.add_argument(
        "-o",
        "--output",
        type=Path,
        default=None,
        help=(
            "Candidate CSV output (default: candidates/phaseN_candidates.csv "
            "or candidates/yearsXpY_candidates.csv)"
        ),
    )
    p.add_argument(
        "--phase",
        type=int,
        choices=sorted(PHASE_YEARS),
        default=None,
        help="Plan phase 1..5 (1=3.0y … 5=1.0y). Default phase 1 if neither set.",
    )
    p.add_argument(
        "--years",
        type=float,
        default=None,
        help="Inactivity threshold in years (e.g. 2.5). Multiples of 0.5.",
    )
    p.add_argument(
        "--dry-run",
        action="store_true",
        help="Print plan + counts; do not write candidates CSV",
    )
    p.add_argument(
        "--show-plan",
        action="store_true",
        help="Print MCP wiring plan for selected phase and exit",
    )
    p.add_argument(
        "--list-phases",
        action="store_true",
        help="Print all phases, cutoffs, snowflake floors and exit",
    )
    p.add_argument(
        "--verify-snowflake",
        action="store_true",
        help="Print snowflake floor math for selected phase and exit",
    )
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if args.list_phases:
        print(list_phases_table())
        return 0

    try:
        policy = resolve_policy(phase=args.phase, years=args.years)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    out_path = args.output or default_output_path(policy)

    if args.verify_snowflake:
        computed = datetime_to_snowflake_floor(policy.cutoff)
        decoded = snowflake_to_datetime(policy.snowflake_floor)
        print(f"phase               = {policy.phase}")
        print(f"years               = {policy.years}")
        print(f"CUTOFF_ISO          = {policy.cutoff_iso}")
        print(f"SNOWFLAKE_FLOOR     = {policy.snowflake_floor}")
        print(f"computed floor      = {computed}")
        print(f"floor decoded_at    = {decoded.isoformat().replace('+00:00', 'Z')}")
        print(f"delta (floor-computed) = {policy.snowflake_floor - computed}")
        return 0

    if args.show_plan:
        print(mcp_scoring_plan(policy))
        return 0

    path: Path = args.ids_csv
    phase_s = str(policy.phase) if policy.phase is not None else "custom"
    print(
        f"Phase {phase_s}: {policy.years}y inactive | "
        f"cutoff {policy.cutoff_iso} | floor {policy.snowflake_floor}"
    )

    if not path.exists():
        print(
            f"[empty-run] {path} not found — scaffolding OK. "
            "Run parse_following.py first once the archive arrives."
        )
        if not args.dry_run:
            write_candidates([], out_path)
            print(f"Wrote header-only {out_path}")
        else:
            print("[dry-run] no CSV written")
        print(mcp_scoring_plan(policy))
        return 0

    user_ids = load_ids(path)
    print(f"Loaded {len(user_ids)} ids from {path}")
    rows = score_offline_stub(user_ids, policy)
    print(
        f"Offline stub: {len(rows)} rows marked status=unknown "
        "(wire MCP for real scoring)"
    )

    if args.dry_run:
        print(mcp_scoring_plan(policy))
        print("[dry-run] no CSV written")
        return 0

    write_candidates(rows, out_path)
    print(f"Wrote {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
