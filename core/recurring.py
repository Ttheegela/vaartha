"""Detect recurring outflows (subscriptions and bills) from transactions.

Our own detector, because Plaid's recurring add-on is not on the Trial plan.
A stream = normalized merchant (across cards, since cards get switched) and, for subscriptions,
one exact amount (a merchant can bill several subscriptions, or mix a membership with one-off
charges), charged on a regular cadence. Monthly tolerates an extra charge and a skipped month
(cancel and resubscribe), and a later price change is followed when it lands on schedule.
"""

import calendar
import hashlib
import statistics
from collections import Counter
from datetime import date, timedelta

import polars as pl

STREAM_SCHEMA = {
    "stream_id": pl.Utf8, "account_id": pl.Utf8, "direction": pl.Utf8, "kind": pl.Utf8,
    "merchant": pl.Utf8, "avg_amount": pl.Float64, "last_amount": pl.Float64,
    "frequency": pl.Utf8, "last_date": pl.Date, "predicted_next_date": pl.Date,
    "status": pl.Utf8, "is_active": pl.Boolean,
}
STREAM_COLUMNS = list(STREAM_SCHEMA)
WEEK_DAYS = 7
WEEKLY_TOLERANCE_DAYS = 3
MONTHLY_TOLERANCE_DAYS = 3
ANNUAL_DAYS = 365
ANNUAL_TOLERANCE_DAYS = 10
MIN_WEEKLY = 4
MIN_MONTHLY = 3
MIN_ANNUAL = 2
TOLERANCE = {"WEEKLY": WEEKLY_TOLERANCE_DAYS, "MONTHLY": MONTHLY_TOLERANCE_DAYS,
             "ANNUALLY": ANNUAL_TOLERANCE_DAYS}
CADENCE_WINDOW = 6  # cadence and avg_amount use only the most recent charges / charge months
MAX_RUN_MONTH_GAP = 2  # charge months 2 apart stay one run (one skipped month)
MONTHLY_GAP_DAYS = (25, 36)  # a run needs MIN_MONTHLY - 1 charge gaps this long (not random days)
MAX_MEDIAN_CHARGES_PER_MONTH = 1  # fares and coffee repeat within a month; subscriptions do not
MONTH_END_ANCHOR = 31
BILL_PRIMARY = {"RENT_AND_UTILITIES", "LOAN_PAYMENTS"}
BILL_DETAILED_PREFIX = "GENERAL_SERVICES_INSURANCE"
# Mirrors the spending exclusions in api/finance.py (EXCLUDED_PRIMARY / EXCLUDED_DETAILED),
# plus INCOME. Kept local because core must not import from api.
RECURRING_EXCLUDED_PRIMARY = ("TRANSFER_IN", "TRANSFER_OUT", "INCOME")
RECURRING_EXCLUDED_DETAILED = "LOAN_PAYMENTS_CREDIT_CARD_PAYMENT"
# Subscriptions charge an identical amount each period, so a band is one exact amount; a later
# price change is followed by schedule (see detect_recurring), not by band.
STREAM_ID_LENGTH = 16
AMOUNT_DECIMALS = 2


def _add_months(first_of_month: date, months: int) -> date:
    y, m = divmod(first_of_month.month - 1 + months, 12)
    return date(first_of_month.year + y, m + 1, 1)


def _next_date(last: date, frequency: str, anchor_day: int) -> date:
    """Next expected charge: +7 days, or +1/+12 months on anchor_day clamped to month length."""
    if frequency == "WEEKLY":
        return last + timedelta(days=WEEK_DAYS)
    target = _add_months(last.replace(day=1), 1 if frequency == "MONTHLY" else 12)
    return target.replace(day=min(anchor_day, calendar.monthrange(target.year, target.month)[1]))


def _is_monthly(dates: list[date]) -> bool:
    """Some run of 3+ nearly consecutive charge months, about one charge each, a month apart.

    A run tolerates one skipped month and extra charges; any run counts, so
    cancel-and-resubscribe still matches.
    """
    lo, hi = MONTHLY_GAP_DAYS
    run: list[date] = []
    for d in dates:
        if run and (d.year - run[-1].year) * 12 + d.month - run[-1].month > MAX_RUN_MONTH_GAP:
            run = []
        run.append(d)
        per_month = Counter((r.year, r.month) for r in run)
        month_gaps = sum(lo <= (b - a).days <= hi for a, b in zip(run, run[1:], strict=False))
        if (len(per_month) >= MIN_MONTHLY and month_gaps >= MIN_MONTHLY - 1
                and statistics.median(per_month.values()) <= MAX_MEDIAN_CHARGES_PER_MONTH):
            return True
    return False


def _cadence(dates: list[date]) -> str | None:
    recent = dates[-CADENCE_WINDOW:]
    gaps = [(b - a).days for a, b in zip(recent, recent[1:], strict=False)]
    if not gaps:
        return None
    if len(recent) >= MIN_WEEKLY and all(abs(g - WEEK_DAYS) <= WEEKLY_TOLERANCE_DAYS for g in gaps):
        return "WEEKLY"
    if _is_monthly(dates):
        return "MONTHLY"
    if len(recent) >= MIN_ANNUAL and all(abs(g - ANNUAL_DAYS) <= ANNUAL_TOLERANCE_DAYS
                                         for g in gaps):
        return "ANNUALLY"
    return None


def _anchor(last: date, frequency: str) -> int:
    """Day of month for the next charge; a month-end charge stays at month end."""
    month_end = calendar.monthrange(last.year, last.month)[1]
    return MONTH_END_ANCHOR if frequency == "MONTHLY" and last.day == month_end else last.day


def _bands(amounts: list[float]) -> list[list[int]]:
    """Group charge indexes by exact amount (to the cent)."""
    bands: dict[float, list[int]] = {}
    for i, amount in enumerate(amounts):
        bands.setdefault(round(amount, AMOUNT_DECIMALS), []).append(i)
    return list(bands.values())


def _kind(primary: str | None, detailed: str | None) -> str:
    if primary in BILL_PRIMARY or (detailed or "").startswith(BILL_DETAILED_PREFIX):
        return "bill"
    return "subscription"


def detect_recurring(txns: pl.DataFrame, today: date) -> pl.DataFrame:
    """Return one row per detected outflow stream (columns: STREAM_COLUMNS)."""
    rows = []
    # Null categories are not excluded (fill_null keeps them in the stream).
    excluded = (pl.col("pfc_primary").is_in(RECURRING_EXCLUDED_PRIMARY).fill_null(False)
                | (pl.col("pfc_detailed") == RECURRING_EXCLUDED_DETAILED).fill_null(False))
    outflows = txns.filter((pl.col("amount") > 0) & pl.col("merchant").is_not_null() & ~excluded)
    if outflows.height:
        grouped = (
            outflows.with_columns(pl.col("merchant").str.strip_chars().str.to_lowercase().alias("key"))
            .sort("date")
            .group_by("key", maintain_order=True)
            .agg(pl.col("date"), pl.col("amount"), pl.col("account_id"), pl.col("merchant").last(),
                 pl.col("pfc_primary").last(), pl.col("pfc_detailed").last())
        )
        for g in grouped.iter_rows(named=True):
            kind = _kind(g["pfc_primary"], g["pfc_detailed"])
            charges = list(zip(g["date"], g["amount"], g["account_id"], strict=True))
            # bills (utilities) vary in price, so they stay one stream per merchant
            bands = ([charges] if kind == "bill"
                     else [[charges[i] for i in b] for b in _bands(g["amount"])])
            for band in bands:
                # one charge per day (last wins); input is date-sorted
                per_day = {d: (amount, account) for d, amount, account in band}
                dates = list(per_day)
                frequency = _cadence(dates)
                if frequency is None:
                    continue
                amounts = [per_day[d][0] for d in dates]
                last, account = dates[-1], per_day[dates[-1]][1]
                # follow price changes: a later charge at any price that lands on schedule
                while True:
                    nxt = _next_date(last, frequency, _anchor(last, frequency))
                    hit = next((c for c in charges if c[0] > last
                                and abs((c[0] - nxt).days) <= TOLERANCE[frequency]), None)
                    if hit is None:
                        break
                    last, account = hit[0], hit[2]
                    amounts.append(hit[1])
                amounts = amounts[-CADENCE_WINDOW:]
                band_floor = min(amount for _, amount, _ in band)
                digest = hashlib.sha1(f"{g['key']}|{band_floor:.2f}".encode()).hexdigest()
                rows.append({
                    "stream_id": digest[:STREAM_ID_LENGTH], "account_id": account,
                    "direction": "outflow", "kind": kind, "merchant": g["merchant"],
                    "avg_amount": round(statistics.fmean(amounts), AMOUNT_DECIMALS),
                    "last_amount": amounts[-1], "frequency": frequency, "last_date": last,
                    "predicted_next_date": nxt, "status": "MATURE",
                    "is_active": today <= nxt + timedelta(days=TOLERANCE[frequency]),
                })
    return pl.DataFrame(rows, schema=STREAM_SCHEMA)
