-- Was each email about the step the advertiser was actually on?
-- already done: they had finished that step before the email went out
-- not reached: they had not yet finished the step before it
WITH order_map(step, prev_step) AS (
  VALUES ('business_verified', 'signed_up'), ('pixel_installed', 'business_verified'),
         ('payment_added', 'pixel_installed'), ('campaign_launched', 'payment_added'),
         ('performance', 'campaign_launched')
), tagged AS (
  SELECT a.arm, m.*,
         CASE WHEN m.about_step <> 'performance' AND done.day <= m.day_sent THEN 'Already done'
              WHEN prev.day IS NULL OR prev.day > m.day_sent THEN 'Not reached yet'
              ELSE 'Current step' END AS relevance
  FROM emails m
  JOIN advertisers a USING (advertiser_id)
  JOIN order_map o ON o.step = m.about_step
  LEFT JOIN event_days done ON done.advertiser_id = m.advertiser_id AND done.event = m.about_step
  LEFT JOIN event_days prev ON prev.advertiser_id = m.advertiser_id AND prev.event = o.prev_step
)
SELECT arm, relevance, COUNT(*) AS emails,
       COUNT(*) / SUM(COUNT(*)) OVER (PARTITION BY arm) AS share_of_arm_emails,
       AVG(unsubscribed::INT) AS unsubscribe_rate
FROM tagged
GROUP BY arm, relevance
ORDER BY arm, relevance;
