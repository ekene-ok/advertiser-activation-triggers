-- Load the three tables. events is shaped like a product analytics export (one row per event).
CREATE OR REPLACE VIEW advertisers AS SELECT * FROM read_csv_auto('data/advertisers.csv');
CREATE OR REPLACE VIEW events AS SELECT * FROM read_csv_auto('data/events.csv');
CREATE OR REPLACE VIEW emails AS SELECT * FROM read_csv_auto('data/emails.csv');
-- Days from signup to each event
CREATE OR REPLACE VIEW event_days AS
SELECT e.advertiser_id, e.event,
       date_diff('second', a.signup_date::TIMESTAMP, e.timestamp::TIMESTAMP) / 86400.0 AS day
FROM events e JOIN advertisers a USING (advertiser_id);
