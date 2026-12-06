"""Run: python -m pytest tests"""
from pathlib import Path
import subprocess
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def headline():
    return pd.read_csv(ROOT / "results" / "headline_numbers.csv", index_col=0)["value"]


def test_pipeline_reproduces_headline_numbers():
    for script in ["src/generate_data.py", "src/run_analysis.py"]:
        subprocess.run([sys.executable, script], cwd=ROOT, check=True, capture_output=True)
    h = headline()
    assert int(float(h["signups"])) == 9_000
    assert round(float(h["trig_working"]), 4) == 0.2599
    assert round(float(h["day_launch"]), 4) == 0.4108
    assert h["biggest_stall_step"] == "Installed pixel"


def test_day_based_adds_launches_but_not_working_campaigns():
    h = headline().drop("biggest_stall_step").astype(float)
    assert h["day_launch"] - h["holdout_launch"] > 0.05
    assert h["day_vs_hold_working_low"] < 0 < h["day_vs_hold_working_high"]   # no clear lift in working campaigns
    assert h["trig_vs_day_working_low"] > 0                                   # stall-triggered clearly ahead


def test_wrong_step_emails_cost_subscribers():
    h = headline().drop("biggest_stall_step").astype(float)
    assert 4 < h["unsub_ratio"] < 6
    assert h["day_paused_unreachable_share"] > h["trig_paused_unreachable_share"]


def test_triggered_emails_always_match_the_current_step():
    rel = pd.read_csv(ROOT / "results" / "email_relevance.csv")
    trig = rel[rel.arm == "Stall-triggered"]
    assert set(trig.relevance) == {"Current step"}
