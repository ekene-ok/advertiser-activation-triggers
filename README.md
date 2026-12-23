# When should an ad platform message a new advertiser?

**In one line:** messaging advertisers when they got stuck led to 56% more working first campaigns than messaging them on set days, and it took 62% fewer emails.

Fernway Ads is a made-up ad platform for online stores. To get started, an advertiser verifies the business, installs a tracking pixel, adds payment and launches a campaign. Over six months, 9,000 new advertisers were put into three random groups. One got no onboarding emails, one got emails on set days, and one got an email when they were stuck on a step.

## What I found

- **The pixel is where most people get stuck.** It loses more new advertisers than any other step, and two in three custom-built stores never get past it
- **Emails on set days got more launches, but that's about it.** Launches went from 34% to 41%. Campaigns that worked only went from 16% to 17%
- **Emails sent when someone was stuck got the most campaigns working.** 26% of those advertisers had a working first campaign. Each signup also spent \$334 more over 90 days than with set-day emails
- **Emailing people about the wrong step costs you later.** 70% of set-day emails were about a step the advertiser wasn't on. Those were five times as likely to lose a subscriber, and once someone unsubscribes you can't win them back by email months later
- **Setup calls are worth the most with big stores.** A call added \$2,056 of spend for the largest stores and \$387 for the smallest

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/01_working_campaigns_by_approach_dark.png">
  <img alt="Emails sent when advertisers got stuck led to more campaigns that work" src="charts/01_working_campaigns_by_approach.png">
</picture>

**How to read it:** each bar is the share of new advertisers whose first campaign hit its goal within 14 days. The smaller text under each name shows how many launched at all.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/02_where_advertisers_stall_dark.png">
  <img alt="Installing the pixel loses more new advertisers than any other step" src="charts/02_where_advertisers_stall.png">
</picture>

**How to read it:** each bar counts advertisers lost at that step per 1,000 signups, with no onboarding emails.

## What I'd do

1. **Message people when they're stuck,** and only about that step. Judge it by first campaigns that work, because launches can go up while spend stays the same ([trigger spec](docs/trigger_spec.md))
2. **Give setup calls to the biggest stores first.** With 25 calls a month, that adds about \$162K of ad spend a year
3. **Always leave out 5% of new advertisers to compare against.** That costs about \$587K of ad spend a year, but without it nobody can tell what the emails add once the test is over

## Why it matters

At 18,000 signups a year, emailing people when they're stuck adds about \$6.0M of ad spend over set-day emails (likely \$1.1M to \$10.7M). Set-day emails would also put about \$183K a year of win-back spend out of reach, because those people have unsubscribed.

## Words used here

- **Pixel:** a small piece of code a store adds to its website so the platform can see sales from ads
- **Working campaign:** a first campaign that hits the advertiser's goal within 14 days
- **Win-back:** messages to advertisers who stopped spending, asking them to come back
- **Ad spend:** money advertisers spend on the platform, which the platform shares with publishers

<details>
<summary><b>The full analysis: method, detail and how to run it</b> (for technical readers)</summary>

### Data

`src/generate_data.py` (seed 2026) writes three tables of synthetic data for May to October 2026:

| Table | Rows | Shape |
|---|---|---|
| `advertisers.csv` | 9,000 | One row per signup: test group, store platform, planned budget, outcomes |
| `events.csv` | 31,173 | One row per product event, like a product analytics export |
| `emails.csv` | 23,719 | One row per lifecycle email: day sent, step it was about, unsubscribe |

Store platforms: Shopify 55%, WooCommerce 20%, custom site 25%. Planned monthly budget: under \$1K 50%, \$1K to \$5K 35%, over \$5K 15%.

**The three groups:**
- **Holdout:** account and billing emails only
- **Set days:** six emails on days 1, 3, 5, 7, 10 and 14, each about the step most people are on by then, sent to everyone
- **When stuck:** a message after two and five days stuck on a step, about that step, stopped once it is done; a performance nudge five days after launch if the campaign isn't working; a setup call offered to WooCommerce and custom-site stores stuck on the pixel

**Planted effects:** pixel install rates of 70%, 55% and 35% by platform; set-day "launch now" emails push extra launches that work 12% of the time; unsubscribe chances of 0.4% for an email about the current step and 2% otherwise; a setup call adds 35 points to pixel install; win-back reaches only subscribed advertisers and brings back 12%.

### Method

1. `sql/01_funnel_holdout.sql` builds the funnel from the event table for the holdout group
2. `sql/03_arm_results.sql` compares the randomized groups on launches, working campaigns, day-60 spending and 90-day spend
3. `sql/04_email_relevance.sql` tags each email as about the current step, a step already done, or one not reached yet, by joining send day to event times
4. `sql/05_setup_calls.sql` compares stores that took the offered call with those that did not (acceptance was random)
5. `sql/06_winback_reach.sql` counts paused advertisers who unsubscribed and can no longer be reached
6. `src/run_analysis.py` bootstraps 90% ranges (2,000 resamples), sizes lost win-back spend, compares call routing at a 25-call monthly limit, and costs the holdout

### Results

| Group | Launched | Working | Working share of launches | Spending at day 60 | 90-day spend per signup | Emails per signup | Unsubscribed |
|---|---|---|---|---|---|---|---|
| Holdout | 34.4% | 16.2% | 47% | 16.5% | \$1,521 | 0 | 0% |
| Set days | 41.1% | 16.6% | 41% | 18.1% | \$1,839 | 5.8 | 8.9% |
| When stuck | 46.1% | 26.0% | 56% | 26.3% | \$2,173 | 2.2 | 1.0% |

| Comparison | Working campaigns | 90% range | 90-day spend per signup | 90% range |
|---|---|---|---|---|
| When stuck minus set days | +9.3 pts | +7.6 to +11.1 | +\$334 | +\$61 to +\$595 |
| When stuck minus holdout | +9.8 pts | +8.1 to +11.5 | +\$652 | +\$405 to +\$897 |
| Set days minus holdout | +0.4 pts | -1.2 to +2.0 | +\$319 | +\$73 to +\$579 |

Set-day emails did add spend over no emails, mostly by moving people through verification and payment. The extra launches they pushed (108 rushed launches) rarely worked, so the share of launches that worked fell from 47% to 41%.

| Set-day emails | Share | Unsubscribe rate |
|---|---|---|
| About the current step | 30% | 0.3% |
| About a step already done | 24% | 2.1% |
| About a step not reached yet | 47% | 2.0% |

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/03_unsubscribes_by_relevance_dark.png">
  <img alt="Emails about the wrong step were five times as likely to lose a subscriber" src="charts/03_unsubscribes_by_relevance.png">
</picture>

Of advertisers who later paused, 6.8% in the set-day group had unsubscribed and couldn't get a win-back email, against 0.8% in the stuck group. At the win-back rate seen when reached, that is about \$10 of spend per signup, or \$183K a year.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/04_setup_call_value_dark.png">
  <img alt="A setup call is worth five times as much for the biggest stores" src="charts/04_setup_call_value.png">
</picture>

About 59 calls a month were accepted in the test. At 25 calls a month, giving them to the highest-budget stores first raises the average call from \$837 to \$1,377 of extra spend. The over-\$5K group held only 35 calls, so its figure is the least certain.

### What would change the answer

- **Event delays:** if product events reach the email tool a day late, triggers behave more like set days
- **A different first-campaign goal:** a looser definition of "working" would narrow the gap between the groups
- **Call capacity:** with enough calls for everyone who accepts, routing stops mattering
- **Platform share of ad spend:** revenue to the platform is a share of these figures, so check the gains against the cost of calls and tools

### Limitations

- The data is synthetic, with effects planted at known rates, so it shows the method works and not what real advertisers will do
- Spend is followed for 90 days and win-back for one round; longer windows would change the totals
- The holdout cost assumes every held-out advertiser would have responded like the test group

### How to run it

```bash
pip install -r requirements.txt
python src/generate_data.py
python src/run_analysis.py
python src/make_charts.py && CHART_THEME=dark python src/make_charts.py
python -m pytest tests
```

### Repo contents

| Path | What it holds |
|---|---|
| `src/generate_data.py` | Seeded synthetic advertisers, events and emails |
| `sql/` | DuckDB queries, numbered in order |
| `src/run_analysis.py` | Runs the queries, bootstrap ranges and the second-order sizing |
| `src/make_charts.py`, `src/brand_style.py` | Charts in light and dark |
| `results/` | Every number in this README |
| `docs/trigger_spec.md` | The lifecycle program: metrics, triggers, suppression, channels, call routing and holdout |
| `tests/` | Checks that the pipeline reproduces the findings |

### Tools

Python (pandas, NumPy), DuckDB SQL, matplotlib, pytest

</details>
