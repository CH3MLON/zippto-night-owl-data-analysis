-- Q10: How many duplicate order rows did you remove?
-- Option A (dedupe FIRST -> drop test): 3,702 (3,685 non-test + 17 inside C_TEST_QA).
SELECT
    ABS(rows_delta) AS duplicate_rows_removed,
    note
FROM read_csv_auto('data/clean/cleaning_log.csv')
WHERE step LIKE '4. Dedupe%';
