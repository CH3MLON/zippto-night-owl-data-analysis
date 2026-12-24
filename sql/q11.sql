-- Q11: How many raw rows have timestamps in UTC?
-- Counted on raw orders.csv before dedupe or filtering, logged in cleaning_log.csv.
SELECT
    CAST(REPLACE(SPLIT_PART(note, ' ', 1), ',', '') AS BIGINT) AS raw_utc_rows,
    note
FROM read_csv_auto('data/clean/cleaning_log.csv')
WHERE step LIKE '1. Count raw UTC%';
