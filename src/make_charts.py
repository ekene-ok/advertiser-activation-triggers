"""README charts: one message per chart, one highlight colour, direct labels.
Run twice for light and dark: python src/make_charts.py && CHART_THEME=dark python src/make_charts.py
"""
from pathlib import Path
import sys

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import brand_style as b

ROOT = Path(__file__).resolve().parents[1]
RES, OUT = ROOT / "results", ROOT / "charts"
OUT.mkdir(exist_ok=True)
HL = b.PROJECT["advertiser-activation-triggers"]
SRC = "made-up data, 9,000 new advertisers on Fernway Ads over six months, randomly split three ways"
h = pd.read_csv(RES / "headline_numbers.csv", index_col=0)["value"]
num = lambda k: float(h[k])

# Chart 1: stall-triggered emails got more advertisers to a campaign that works
r = pd.read_csv(RES / "arm_results.csv").set_index("arm")
arms = ["Holdout", "Day-based", "Stall-triggered"]
labels = ["No lifecycle emails", "Emails by day", "Emails when stuck"]
vals = [r.loc[a, "working_rate"] * 100 for a in arms]
subs = [f"{r.loc[a, 'launch_rate']:.0%} launched a campaign" for a in arms]
fig, ax = b.chart(height=3.9, label_in=2.2)
b.hbar(ax, labels, vals, {2}, lambda v: f"{v:.0f}%", HL, sublabels=subs, room=0.45)
b.titles(fig, "Emails sent when advertisers got stuck led to more campaigns that work",
         "Share of new advertisers whose first campaign hit its goal within 14 days, by onboarding approach")
b.credit(fig, SRC)
b.note_after(ax, f"{vals[2]:.0f}%", f"+{(num('trig_working') - num('day_working')) * 100:.0f} points on emails by day")
b.save(fig, OUT / "01_working_campaigns_by_approach.png")

# Chart 2: where advertisers stall without help
f = pd.read_csv(RES / "funnel_holdout.csv").dropna(subset=["lost_at_this_step"])
names = {"Verified business": "Verify the business", "Installed pixel": "Install the pixel", "Added payment": "Add payment",
         "Launched a campaign": "Launch a campaign", "First campaign working": "Get the campaign working"}
labs = [names[l] for l in f.label]
signups = pd.read_csv(RES / "funnel_holdout.csv").advertisers.iloc[0]
vals = list(f.advertisers_lost / signups * 1000)
subs = [f"{x:.0%} of those who got here" for x in f.lost_at_this_step]
hl = {labs.index("Install the pixel")}
fig, ax = b.chart(height=4.6, label_in=2.3)
b.hbar(ax, labs, vals, hl, lambda v: f"{v:.0f}", HL, sublabels=subs, room=0.45)
b.titles(fig, "Installing the pixel loses more new advertisers than any other step",
         "Advertisers lost at each step per 1,000 signups, with no lifecycle emails")
b.credit(fig, SRC)
b.note_after(ax, f"{vals[hl.pop()]:.0f}", f"custom-built stores: {1 - num('pixel_rate_custom'):.0%} stuck")
b.save(fig, OUT / "02_where_advertisers_stall.png")

# Chart 3: emails about the wrong step cost subscribers
vals = [num("unsub_off_step") * 100, num("unsub_current_step") * 100]
fig, ax = b.chart(height=3.4, label_in=2.4)
b.hbar(ax, ["About a different step", "About the step they're on"], vals, {0}, lambda v: f"{v:.1f}%", HL,
       sublabels=[f"{1 - num('day_share_current_step'):.0%} of emails sent by day", f"every email sent when stuck"], room=0.45)
b.titles(fig, "Emails about the wrong step were five times as likely to lose a subscriber",
         "Share of emails that led to an unsubscribe, by whether the email matched the advertiser's current step")
b.credit(fig, SRC)
b.note_after(ax, f"{vals[0]:.1f}%", "lost for win-back too")
b.save(fig, OUT / "03_unsubscribes_by_relevance.png")

# Chart 4: who a setup call is worth most for
c = pd.read_csv(RES / "setup_calls.csv").set_index("budget_band")
bands = ["Over $5K", "$1K to $5K", "Under $1K"]
vals = [c.loc[x, "spend_per_call"] for x in bands]
fig, ax = b.chart(height=3.6, label_in=1.9)
b.hbar(ax, [f"{x} a month".replace("$", r"\$") for x in bands], vals, {0}, lambda v: f"\\${v:,.0f}", HL, room=0.35)
b.titles(fig, "A setup call is worth five times as much for the biggest stores",
         "Extra ad spend in the first 90 days per setup call held, by the store's planned monthly budget")
b.credit(fig, SRC)
b.note_after(ax, f"\\${vals[0]:,.0f}", f"{vals[0] / vals[2]:.1f} times a small store")
b.save(fig, OUT / "04_setup_call_value.png")
print("charts saved")
