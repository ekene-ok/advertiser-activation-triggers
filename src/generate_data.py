"""Generate six months of made-up signups, product events and lifecycle emails for Fernway Ads.

Fernway Ads is a fictional self-serve ad platform opening to online stores. New advertisers were
randomly split three ways for onboarding messages:
- Holdout: no lifecycle messages (account and billing emails only)
- Day-based: six emails on days 1, 3, 5, 7, 10 and 14, each about the step most people are on by then
- Stall-triggered: a message when someone has been stuck on a step for two days, about that step,
  stopped as soon as they finish it; plus a performance nudge if the first campaign is not working,
  and a setup call offered to stores on WooCommerce or custom sites stuck on installing the pixel

All data is synthetic and seeded. Effects planted for the analysis to find:
- Pixel install is the biggest stall, worst for custom-built stores
- Day-based "launch now" emails push extra launches, but those rushed campaigns rarely work
- Emails about a step already done are five times as likely to cause an unsubscribe
- Unsubscribed advertisers cannot be reached by win-back emails months later
- A setup call is worth far more for high-budget stores than for small ones
"""
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 2026
N = 9_000
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data"

ARMS = ["Holdout", "Day-based", "Stall-triggered"]
PLATFORMS = (["Shopify", "WooCommerce", "Custom site"], [0.55, 0.20, 0.25])
BUDGETS = (["Under $1K", "$1K to $5K", "Over $5K"], [0.50, 0.35, 0.15])
MONTHLY_SPEND = {"Under $1K": 500, "$1K to $5K": 2200, "Over $5K": 8500}   # median spend once running

STEPS = ["signed_up", "business_verified", "pixel_installed", "payment_added", "campaign_launched"]
BASE = {"business_verified": 0.85, "payment_added": 0.80, "campaign_launched": 0.85}
PIXEL_BASE = {"Shopify": 0.70, "WooCommerce": 0.55, "Custom site": 0.35}
LIFT = {  # added to the chance of finishing each step
    "Day-based": {"business_verified": 0.02, "pixel_installed": 0.02, "payment_added": 0.04, "campaign_launched": 0.0},
    "Stall-triggered": {"business_verified": 0.03, "pixel_installed": 0.05, "payment_added": 0.05, "campaign_launched": 0.04},
}
RUSHED_LAUNCH = 0.55          # day-based: chance a would-be non-launcher launches anyway after "launch now" emails
CALL_ACCEPT, CALL_LIFT = 0.30, 0.35
WORKING = {"Under $1K": 0.35, "$1K to $5K": 0.50, "Over $5K": 0.62}  # first campaign hits its goal within 14 days
WORKING_RUSHED, WORKING_TRIGGER_LIFT = 0.12, 0.10
RETAIN = {True: 0.78, False: 0.22}  # still spending at day 60, by whether the first campaign worked
RETAIN_TRIGGER_LIFT = 0.04
STEP_DAYS = {"business_verified": 1.0, "pixel_installed": 4.0, "payment_added": 2.0, "campaign_launched": 3.0}
SPEED = {"Holdout": 1.0, "Day-based": 0.85, "Stall-triggered": 0.7}
DAY_EMAILS = [(1, "business_verified"), (3, "pixel_installed"), (5, "payment_added"), (7, "campaign_launched"),
              (10, "campaign_launched"), (14, "performance")]
UNSUB_RELEVANT, UNSUB_ALREADY_DONE = 0.004, 0.02
WINBACK_RESPONSE, WINBACK_MONTHS = 0.12, 3


def simulate(seed=SEED):
    rng = np.random.default_rng(seed)
    signup = pd.Timestamp("2026-05-01") + pd.to_timedelta(np.sort(rng.integers(0, 184, N)), unit="D")
    adv = pd.DataFrame({
        "advertiser_id": np.arange(1, N + 1), "signup_date": signup,
        "arm": rng.choice(ARMS, N), "store_platform": rng.choice(PLATFORMS[0], N, p=PLATFORMS[1]),
        "budget_band": rng.choice(BUDGETS[0], N, p=BUDGETS[1]),
    })
    events, emails, rows = [], [], []
    for a in adv.itertuples(index=False):
        arm, t, done = a.arm, 0.0, {"signed_up": 0.0}
        call_offered = call_accepted = rushed = False
        for step in STEPS[1:]:
            p = PIXEL_BASE[a.store_platform] if step == "pixel_installed" else BASE[step]
            p += LIFT.get(arm, {}).get(step, 0.0)
            if step == "pixel_installed" and arm == "Stall-triggered" and a.store_platform != "Shopify":
                call_offered = True
                call_accepted = rng.random() < CALL_ACCEPT
                p += CALL_LIFT if call_accepted else 0.0
            ok = rng.random() < min(p, 0.98)
            if not ok and step == "campaign_launched" and arm == "Day-based" and rng.random() < RUSHED_LAUNCH:
                ok, rushed = True, True
            if not ok:
                break
            mean = STEP_DAYS[step] * (1.75 if step == "pixel_installed" and a.store_platform == "Custom site" else 1.0)
            t += rng.exponential(mean * SPEED[arm]) + 0.1
            done[step] = round(t, 2)
        launched = "campaign_launched" in done
        working = False
        if launched:
            pw = WORKING_RUSHED if rushed else WORKING[a.budget_band] + (WORKING_TRIGGER_LIFT if arm == "Stall-triggered" else 0)
            working = rng.random() < pw
            if working:
                done["campaign_working"] = round(done["campaign_launched"] + rng.uniform(3, 14), 2)
        retained = launched and rng.random() < RETAIN[working] + (RETAIN_TRIGGER_LIFT if arm == "Stall-triggered" else 0)

        # Lifecycle emails
        sent = []
        if arm == "Day-based":
            for day, about in DAY_EMAILS:
                if about == "performance":
                    relevant = launched and done["campaign_launched"] <= day
                else:
                    relevant = done.get(about, 1e9) > day and done.get(STEPS[STEPS.index(about) - 1], 1e9) <= day
                sent.append((day, about, relevant))
        elif arm == "Stall-triggered":
            prev = 0.0
            for step in STEPS[1:]:
                finish = done.get(step, 1e9)
                for k, gap in enumerate([2, 5]):
                    if prev + gap < finish and prev + gap <= 30:
                        sent.append((round(prev + gap, 2), step, True))
                if step not in done:
                    break
                prev = finish
            if launched and not working:
                sent.append((round(done["campaign_launched"] + 5, 2), "performance", True))
        unsub_day = None
        for day, about, relevant in sorted(sent):
            if unsub_day is not None:
                break
            u = rng.random() < (UNSUB_RELEVANT if relevant else UNSUB_ALREADY_DONE)
            emails.append((a.advertiser_id, day, about, relevant, u))
            if u:
                unsub_day = day

        # Spend over the first 90 days, and a win-back email months later to paused advertisers
        monthly = MONTHLY_SPEND[a.budget_band] * rng.lognormal(0, 0.5) if launched else 0.0
        if launched:
            months_live = max(0.0, (90 - done["campaign_launched"]) / 30)
            spend90 = monthly * (months_live if retained else min(1.0, months_live) * 0.6)
        else:
            spend90 = 0.0
        paused = launched and not retained
        reachable = paused and unsub_day is None
        won_back = reachable and rng.random() < WINBACK_RESPONSE
        rows.append((a.advertiser_id, launched, rushed, working, retained, call_offered, call_accepted,
                     round(monthly, 2), round(spend90, 2), paused, unsub_day is not None, won_back,
                     round(monthly * WINBACK_MONTHS if won_back else 0.0, 2)))
        for step, day in done.items():
            events.append((a.advertiser_id, step, a.signup_date + pd.Timedelta(days=day)))

    out = pd.DataFrame(rows, columns=["advertiser_id", "launched", "rushed_launch", "campaign_working", "spending_day_60",
                                      "setup_call_offered", "setup_call_accepted", "monthly_spend", "spend_90_days",
                                      "paused", "unsubscribed", "won_back", "winback_spend"])
    adv = adv.merge(out, on="advertiser_id")
    events = pd.DataFrame(events, columns=["advertiser_id", "event", "timestamp"])
    emails = pd.DataFrame(emails, columns=["advertiser_id", "day_sent", "about_step", "about_current_step", "unsubscribed"])
    return adv, events, emails


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    adv, events, emails = simulate()
    adv.to_csv(OUT / "advertisers.csv", index=False)
    events.to_csv(OUT / "events.csv", index=False)
    emails.to_csv(OUT / "emails.csv", index=False)
    print(f"{len(adv):,} advertisers, {len(events):,} events, {len(emails):,} emails written to {OUT}")
