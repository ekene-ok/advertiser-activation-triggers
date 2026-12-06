-- Months later: advertisers who stopped spending get a win-back email, but only if still subscribed.
SELECT arm,
       SUM(paused::INT) AS paused_advertisers,
       SUM((paused AND unsubscribed)::INT) AS paused_and_unsubscribed,
       SUM((paused AND unsubscribed)::INT) / NULLIF(SUM(paused::INT), 0) AS share_unreachable,
       SUM(won_back::INT) AS won_back,
       SUM(won_back::INT) / NULLIF(SUM((paused AND NOT unsubscribed)::INT), 0) AS winback_rate_when_reached,
       AVG(monthly_spend) FILTER (WHERE paused) AS paused_monthly_spend
FROM advertisers
GROUP BY arm
ORDER BY CASE arm WHEN 'Holdout' THEN 1 WHEN 'Day-based' THEN 2 ELSE 3 END;
