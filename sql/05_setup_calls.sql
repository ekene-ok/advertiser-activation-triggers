-- Setup calls for WooCommerce and custom-site stores stuck on the pixel (stall-triggered group).
-- Acceptance was random, so accepted vs not shows what a call is worth, by budget.
SELECT budget_band,
       COUNT(*) FILTER (WHERE setup_call_accepted) AS calls_held,
       COUNT(*) FILTER (WHERE NOT setup_call_accepted) AS offered_not_held,
       AVG(launched::INT) FILTER (WHERE setup_call_accepted) AS launch_rate_with_call,
       AVG(launched::INT) FILTER (WHERE NOT setup_call_accepted) AS launch_rate_without_call,
       AVG(spend_90_days) FILTER (WHERE setup_call_accepted) AS spend_with_call,
       AVG(spend_90_days) FILTER (WHERE NOT setup_call_accepted) AS spend_without_call,
       AVG(spend_90_days) FILTER (WHERE setup_call_accepted) - AVG(spend_90_days) FILTER (WHERE NOT setup_call_accepted) AS spend_per_call
FROM advertisers
WHERE arm = 'Stall-triggered' AND setup_call_offered
GROUP BY budget_band
ORDER BY CASE budget_band WHEN 'Under $1K' THEN 1 WHEN '$1K to $5K' THEN 2 ELSE 3 END;
