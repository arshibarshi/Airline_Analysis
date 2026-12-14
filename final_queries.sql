--- Final Project Queries


/* 
Using CTE and trying to figure out which routes/segments have the highest average prices
*/
WITH route_prices AS (
    SELECT r.departure_airport,  r.arrival_airport,
        AVG(s.price) AS average_ticket_price,
        COUNT(s.ticket_no) AS total_tickets
    FROM segments s
    JOIN flights f
        ON s.flight_id = f.flight_id
    JOIN routes r
        ON f.route_no = r.route_no
    GROUP BY
        r.departure_airport,
        r.arrival_airport
)
SELECT
    departure_airport, arrival_airport,
    ROUND(average_ticket_price, 2) AS average_ticket_price, total_tickets
FROM route_prices
ORDER BY average_ticket_price DESC
LIMIT 10;


/* Ademir Ferreyra
Determining how different seasons affect booking performance
*/

WITH monthly_bookings AS(
SELECT
		COUNT(*) AS total_bookings,
		SUM(total_amount) AS total_revenue,
		ROUND(AVG(total_amount), 2) AS avg_booking_value
		FROM bookings
		GROUP BY DATE_TRUNC('month', book_date) :: date
)

SELECT * FROM monthly_bookings;

-- Query 7: When do passengers book, and how far ahead of departure?
-- Joins bookings -> tickets -> segments -> flights 
-- Drops the view if previously exists.

DROP MATERIALIZED VIEW IF EXISTS mv_booking_facts;
--Needs to be loaded once then it speeds up the process, compared to the orginial 
CREATE MATERIALIZED VIEW mv_booking_facts AS
SELECT
    b.book_ref,
    b.book_date,
    b.total_amount,
    COUNT(s.flight_id) AS segments_booked,
    MIN(f.scheduled_departure) AS first_departure
FROM bookings b
JOIN tickets  t ON t.book_ref  = b.book_ref
JOIN segments s ON s.ticket_no = t.ticket_no
JOIN flights  f ON f.flight_id = s.flight_id
GROUP BY b.book_ref, b.book_date, b.total_amount;

CREATE UNIQUE INDEX idx_mv_booking_facts_ref ON mv_booking_facts (book_ref);
ANALYZE mv_booking_facts;
REFRESH MATERIALIZED VIEW CONCURRENTLY mv_booking_facts;

-- Query 
WITH booking_detail AS (
    SELECT
        book_date, total_amount, segments_booked, first_departure,
        EXTRACT(DOW FROM book_date)::int AS dow,
        CASE
            WHEN EXTRACT(HOUR FROM book_date) BETWEEN 5 AND 11  THEN '1-Morning'
            WHEN EXTRACT(HOUR FROM book_date) BETWEEN 12 AND 16 THEN '2-Afternoon'
            WHEN EXTRACT(HOUR FROM book_date) BETWEEN 17 AND 21 THEN '3-Evening'
            ELSE '4-Night'
        END AS period
    FROM mv_booking_facts
),
slot_stats AS (
    SELECT dow, TO_CHAR(book_date, 'Dy') AS day_name, period,
           COUNT(*) AS bookings,
           ROUND(AVG(total_amount), 2) AS avg_booking_value,
           ROUND(AVG(segments_booked), 2) AS avg_segments,
           ROUND(AVG(EXTRACT(EPOCH FROM (first_departure - book_date)) / 86400), 1) AS avg_lead_days
    FROM booking_detail
    GROUP BY dow, TO_CHAR(book_date, 'Dy'), period
),
ranked AS (
    SELECT *,
        RANK() OVER (PARTITION BY dow ORDER BY bookings DESC) AS rank_in_day,
        RANK() OVER (ORDER BY bookings DESC) AS overall_rank,
        ROUND(100.0 * bookings / SUM(bookings) OVER (PARTITION BY dow), 2) AS pct_of_day,
        AVG(bookings) OVER () AS overall_avg,
        LAG(bookings) OVER (PARTITION BY period ORDER BY dow) AS prev_day_same_period
    FROM slot_stats
)
SELECT day_name, SUBSTRING(period FROM 3) AS period, bookings, avg_booking_value,
       avg_segments, avg_lead_days, rank_in_day, overall_rank, pct_of_day,
       bookings - prev_day_same_period AS change_vs_prev_day
FROM ranked
WHERE bookings > overall_avg
ORDER BY overall_rank;


/* Ademir Ferreyra 

What times are passengers more likely to make bookings?

*/

WITH hourly_bookings AS(
SELECT
		EXTRACT(HOUR FROM book_date) AS booking_hour,
		COUNT(*) AS total_bookings,
		SUM(total_amount) AS total_revenue,
		ROUND(AVG(total_amount), 2) AS avg_booking_value
		FROM bookings
		GROUP BY EXTRACT(HOUR FROM book_date)
)

SELECT *,
ROUND(100.0 * total_bookings / SUM(total_bookings) OVER(), 2) AS booking_percentage 
FROM hourly_bookings
ORDER BY total_bookings DESC;
