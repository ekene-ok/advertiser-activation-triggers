-- Pixel install among verified advertisers, by store platform and onboarding approach.
SELECT a.store_platform, a.arm,
       COUNT(*) AS verified,
       AVG((p.advertiser_id IS NOT NULL)::INT) AS pixel_install_rate
FROM advertisers a
JOIN event_days v ON v.advertiser_id = a.advertiser_id AND v.event = 'business_verified'
LEFT JOIN event_days p ON p.advertiser_id = a.advertiser_id AND p.event = 'pixel_installed'
GROUP BY ALL
ORDER BY a.store_platform, a.arm;
