# Lifecycle trigger spec: new advertiser activation

This is the onboarding program the test supports, written to be built in a marketing automation tool (for example HubSpot workflows) that receives product events (for example from PostHog). Figures quoted come from the test in this repo.

## What we measure, in order

| Level | Metric | Why it is not enough alone |
|---|---|---|
| 1 | Emails sent, opened, clicked | Says nothing about whether advertisers moved |
| 2 | Campaigns launched | Can be pushed up with campaigns that fail (emails by day added launches but almost no working campaigns) |
| 3 | First campaign working (hits its goal within 14 days) | **The main metric.** An advertiser whose first campaign works is far more likely to keep spending |
| 4 | Ad spend in the first 90 days, and still spending at day 60 | The money, and the check that level 3 holds |
| Guardrail | Unsubscribe rate, spam complaints, setup calls used against capacity | The costs that show up later |

## Events the program listens to

`signed_up`, `business_verified`, `pixel_installed`, `payment_added`, `campaign_launched`, `campaign_working`, plus daily spend. Each advertiser carries `store_platform`, `budget_band`, `current_step` and `days_on_step`.

## Triggers

| Trigger | Wait | Message | Exit (stop at once) |
|---|---|---|---|
| Stuck on verification | 2 days, then 5 | What documents are needed, link back to the form | `business_verified` |
| Stuck on pixel, Shopify | 2 days, then 5 | One-click app install guide | `pixel_installed` |
| Stuck on pixel, WooCommerce or custom site | 2 days | Platform-specific guide, then a setup call offer at day 5 (see routing) | `pixel_installed` |
| Stuck on payment | 2 days, then 5 | Billing options, what the first charge will be | `payment_added` |
| Ready but not launched | 2 days, then 5 | A launch checklist with a budget floor for the platform's learning period | `campaign_launched` |
| Launched but not working by day 5 | Day 5 after launch | Performance nudge: what is off (budget too low to learn, pixel not firing, one creative) and one fix | `campaign_working` |
| Win-back | Spend falls to zero for 14 days | What changed since they paused, plus a reason-specific offer | Spend resumes |

## Suppression rules

- Never send a message about a step the advertiser has already finished, or one they have not reached yet. In the test, emails about the wrong step were five times as likely to lose a subscriber, and 70% of emails sent by day were about the wrong step
- One lifecycle message per advertiser per 48 hours across all programs
- Advertisers in an open sales conversation (a Salesforce opportunity) get no automated nudges
- Anyone who unsubscribes from lifecycle email stays reachable for account and billing messages only

## Channels

- **Email and in-app** for every trigger
- **SMS** only for advertisers planning over \$5K a month who opted in, and only for the pixel and performance triggers, where speed matters most
- **Setup calls** are limited, so route them (below)
- **LinkedIn and direct mail** for outbound and for high-budget win-back, outside this onboarding flow

## Setup call routing

The test held about 59 calls a month. With fewer available (25 assumed), offer them in this order: over \$5K a month, then \$1K to \$5K, then everyone else through self-serve guides. A call was worth \$2,056 in extra 90-day spend for the biggest stores against \$387 for the smallest.

## Holdout

Keep 5% of new advertisers on account emails only, for good. It costs ad spend (estimated in the README). Without it, the program can't show what it adds once the test is over, and product changes will shift the baseline with nobody noticing.

## Data checks before launch

- Events arrive in the automation tool within an hour, or the triggers fire late and look like the day-based sequence
- `current_step` comes from product events, never from a field a rep edits by hand
- Salesforce and HubSpot agree on who is in an open opportunity, checked weekly
