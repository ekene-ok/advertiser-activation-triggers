"""Run the queries, put ranges on the test results, and size the second-order effects.

Writes every number used in the README to results/. Run from the repo root:
    python src/generate_data.py && python src/run_analysis.py
"""
import os
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SQL, RES = ROOT / "sql", ROOT / "results"
B, SEED = 2000, 2026
SIGNUPS_PER_YEAR = 18_000          # the test's pace: 9,000 signups in six months
HOLDOUT_SHARE = 0.05               # recommended permanent holdout (the test used a third)
CALLS_PER_MONTH = 25               # assumed setup-call capacity, below the ~58 a month that would be accepted
WINBACK_MONTHS = 3


def boot_gap(a, b, rng):
    a, b = np.asarray(a, float), np.asarray(b, float)
    g = [rng.choice(a, a.size).mean() - rng.choice(b, b.size).mean() for _ in range(B)]
    return np.percentile(g, [5, 95])


def main():
    os.chdir(ROOT)
    RES.mkdir(exist_ok=True)
    con = duckdb.connect()
    con.sql((SQL / "00_views.sql").read_text())
    names = {"funnel_holdout": "01_funnel_holdout.sql", "pixel_by_platform": "02_pixel_by_platform.sql",
             "arm_results": "03_arm_results.sql", "email_relevance": "04_email_relevance.sql",
             "setup_calls": "05_setup_calls.sql", "winback_reach": "06_winback_reach.sql"}
    f = {k: con.sql((SQL / v).read_text()).df() for k, v in names.items()}
    for k, d in f.items():
        d.to_csv(RES / f"{k}.csv", index=False)

    adv = con.sql("SELECT * FROM advertisers").df()
    rng = np.random.default_rng(SEED)
    arm = {k: adv[adv.arm == k] for k in ["Holdout", "Day-based", "Stall-triggered"]}
    gaps = []
    for x, y in [("Stall-triggered", "Day-based"), ("Stall-triggered", "Holdout"), ("Day-based", "Holdout")]:
        for metric in ["launched", "campaign_working", "spend_90_days"]:
            lo, hi = boot_gap(arm[x][metric], arm[y][metric], rng)
            gaps.append({"comparison": f"{x} minus {y}", "metric": metric,
                         "gap": arm[x][metric].astype(float).mean() - arm[y][metric].astype(float).mean(),
                         "low_5pct": lo, "high_95pct": hi})
    gaps = pd.DataFrame(gaps)
    gaps.to_csv(RES / "test_gaps.csv", index=False)
    g = gaps.set_index(["comparison", "metric"])

    r = f["arm_results"].set_index("arm")
    rel = f["email_relevance"]
    day_rel = rel[rel.arm == "Day-based"].set_index("relevance")
    cur = rel[rel.relevance == "Current step"]
    off = rel[rel.relevance != "Current step"]
    unsub_current = (cur.emails * cur.unsubscribe_rate).sum() / cur.emails.sum()
    unsub_off = (off.emails * off.unsubscribe_rate).sum() / off.emails.sum()
    fun = f["funnel_holdout"].set_index("label")
    biggest = f["funnel_holdout"].dropna().sort_values("advertisers_lost").iloc[-1]
    pix = f["pixel_by_platform"].query("arm == 'Holdout'").set_index("store_platform")
    calls = f["setup_calls"].set_index("budget_band")
    wb = f["winback_reach"].set_index("arm")

    # Second-order: win-back value lost to unsubscribes (paused and unsubscribed x win-back rate x spend)
    wb_rate = adv[adv.paused & ~adv.unsubscribed].won_back.mean()
    lost = {}
    for k, d in arm.items():
        unreachable = d[d.paused & d.unsubscribed]
        lost[k] = (unreachable.monthly_spend * WINBACK_MONTHS).sum() * wb_rate / len(d)

    # Second-order: routing limited setup calls to the stores where a call is worth most
    held = calls.calls_held
    offered_mix = (calls.calls_held + calls.offered_not_held) / (calls.calls_held + calls.offered_not_held).sum()
    first_come = (offered_mix * calls.spend_per_call).sum()     # calls go to whoever accepts first
    by_value = calls.spend_per_call.sort_values(ascending=False)
    offered_month = (calls.calls_held + calls.offered_not_held) / 6 * 0.30       # calls that would be accepted each month
    cap, routed_total = CALLS_PER_MONTH, 0.0
    for band, v in by_value.items():
        take = min(cap, offered_month[band]); routed_total += take * v; cap -= take
    routed = routed_total / min(CALLS_PER_MONTH, offered_month.sum())

    trig_vs_hold = g.loc[("Stall-triggered minus Holdout", "spend_90_days"), "gap"]
    h = {
        "signups": len(adv),
        "biggest_stall_step": biggest.label, "biggest_stall_lost_share": biggest.lost_at_this_step,
        "pixel_rate_shopify": pix.loc["Shopify", "pixel_install_rate"],
        "pixel_rate_custom": pix.loc["Custom site", "pixel_install_rate"],
        "holdout_launch": r.loc["Holdout", "launch_rate"], "day_launch": r.loc["Day-based", "launch_rate"],
        "trig_launch": r.loc["Stall-triggered", "launch_rate"],
        "holdout_working": r.loc["Holdout", "working_rate"], "day_working": r.loc["Day-based", "working_rate"],
        "trig_working": r.loc["Stall-triggered", "working_rate"],
        "day_working_share_of_launches": r.loc["Day-based", "working_share_of_launches"],
        "trig_working_share_of_launches": r.loc["Stall-triggered", "working_share_of_launches"],
        "holdout_working_share_of_launches": r.loc["Holdout", "working_share_of_launches"],
        "day_rushed_launches": r.loc["Day-based", "rushed_launches"],
        "spend_holdout": r.loc["Holdout", "spend_90_days_per_signup"], "spend_day": r.loc["Day-based", "spend_90_days_per_signup"],
        "spend_trig": r.loc["Stall-triggered", "spend_90_days_per_signup"],
        "trig_vs_day_spend_low": g.loc[("Stall-triggered minus Day-based", "spend_90_days"), "low_5pct"],
        "trig_vs_day_spend_high": g.loc[("Stall-triggered minus Day-based", "spend_90_days"), "high_95pct"],
        "trig_vs_day_working_low": g.loc[("Stall-triggered minus Day-based", "campaign_working"), "low_5pct"],
        "trig_vs_day_working_high": g.loc[("Stall-triggered minus Day-based", "campaign_working"), "high_95pct"],
        "day_vs_hold_working_low": g.loc[("Day-based minus Holdout", "campaign_working"), "low_5pct"],
        "day_vs_hold_working_high": g.loc[("Day-based minus Holdout", "campaign_working"), "high_95pct"],
        "emails_day": r.loc["Day-based", "emails_per_signup"], "emails_trig": r.loc["Stall-triggered", "emails_per_signup"],
        "day_share_current_step": day_rel.loc["Current step", "share_of_arm_emails"],
        "day_share_already_done": day_rel.loc["Already done", "share_of_arm_emails"],
        "day_share_not_reached": day_rel.loc["Not reached yet", "share_of_arm_emails"],
        "unsub_current_step": unsub_current, "unsub_off_step": unsub_off, "unsub_ratio": unsub_off / unsub_current,
        "unsub_rate_day": r.loc["Day-based", "unsubscribe_rate"], "unsub_rate_trig": r.loc["Stall-triggered", "unsubscribe_rate"],
        "day_paused_unreachable_share": wb.loc["Day-based", "share_unreachable"],
        "trig_paused_unreachable_share": wb.loc["Stall-triggered", "share_unreachable"],
        "lost_winback_per_signup_day": lost["Day-based"], "lost_winback_per_signup_trig": lost["Stall-triggered"],
        "lost_winback_year_day": lost["Day-based"] * SIGNUPS_PER_YEAR,
        "call_value_under_1k": calls.loc["Under $1K", "spend_per_call"], "call_value_1k_5k": calls.loc["$1K to $5K", "spend_per_call"],
        "call_value_over_5k": calls.loc["Over $5K", "spend_per_call"],
        "call_value_first_come": first_come, "call_value_routed": routed,
        "calls_per_month_assumed": CALLS_PER_MONTH,
        "routing_gain_year": (routed - first_come) * CALLS_PER_MONTH * 12,
        "trig_vs_day_spend_year": (r.loc["Stall-triggered", "spend_90_days_per_signup"] - r.loc["Day-based", "spend_90_days_per_signup"]) * SIGNUPS_PER_YEAR,
        "trig_vs_holdout_spend_year": trig_vs_hold * SIGNUPS_PER_YEAR,
        "holdout_cost_year": trig_vs_hold * SIGNUPS_PER_YEAR * HOLDOUT_SHARE,
        "holdout_signups_year": SIGNUPS_PER_YEAR * HOLDOUT_SHARE,
        "accepted_calls_per_month": offered_month.sum(),
        "holdout_share": HOLDOUT_SHARE, "signups_per_year": SIGNUPS_PER_YEAR,
    }
    s = pd.Series(h, name="value")
    s.to_csv(RES / "headline_numbers.csv", index_label="metric")
    for k, v in h.items():
        print(f"{k:38s} {v if isinstance(v, str) else f'{v:,.4f}'}")


if __name__ == "__main__":
    main()
