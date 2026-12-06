-- Where advertisers stall when nobody nudges them: the holdout group's funnel.
WITH steps(step, step_order, label) AS (
  VALUES ('signed_up', 1, 'Signed up'), ('business_verified', 2, 'Verified business'),
         ('pixel_installed', 3, 'Installed pixel'), ('payment_added', 4, 'Added payment'),
         ('campaign_launched', 5, 'Launched a campaign'), ('campaign_working', 6, 'First campaign working')
), reached AS (
  SELECT s.step_order, s.label, COUNT(DISTINCT d.advertiser_id) AS advertisers
  FROM steps s
  JOIN event_days d ON d.event = s.step
  JOIN advertisers a ON a.advertiser_id = d.advertiser_id AND a.arm = 'Holdout'
  GROUP BY ALL
)
SELECT step_order, label, advertisers,
       advertisers / FIRST_VALUE(advertisers) OVER (ORDER BY step_order) AS share_of_signups,
       1 - advertisers / LAG(advertisers) OVER (ORDER BY step_order) AS lost_at_this_step,
       LAG(advertisers) OVER (ORDER BY step_order) - advertisers AS advertisers_lost
FROM reached
ORDER BY step_order;
