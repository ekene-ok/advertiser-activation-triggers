-- The onboarding test: each new advertiser was randomly given one approach.
-- Launches are the easy number; a first campaign that works and 90-day spend are the ones that pay.
SELECT a.arm,
       COUNT(*) AS advertisers,
       AVG(launched::INT) AS launch_rate,
       AVG(campaign_working::INT) AS working_rate,
       AVG(campaign_working::INT) / NULLIF(AVG(launched::INT), 0) AS working_share_of_launches,
       AVG(spending_day_60::INT) AS still_spending_day_60,
       AVG(spend_90_days) AS spend_90_days_per_signup,
       COALESCE(SUM(m.emails), 0) / COUNT(*) AS emails_per_signup,
       AVG(unsubscribed::INT) AS unsubscribe_rate,
       SUM(rushed_launch::INT) AS rushed_launches
FROM advertisers a
LEFT JOIN (SELECT advertiser_id, COUNT(*) AS emails FROM emails GROUP BY 1) m USING (advertiser_id)
GROUP BY a.arm
ORDER BY CASE a.arm WHEN 'Holdout' THEN 1 WHEN 'Day-based' THEN 2 ELSE 3 END;
