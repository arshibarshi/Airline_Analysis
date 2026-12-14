# Connect Streamlit to pagila
import streamlit as st
from database import run_query
import pandas as pd

# Our Queries 
query1 = run_query("""
WITH monthly_bookings AS(
SELECT
DATE_TRUNC('month', book_date)::date AS month,
COUNT(*) AS total_bookings,
SUM(total_amount) AS total_revenue,
ROUND(AVG(total_amount), 2) AS avg_booking_value
FROM bookings
GROUP BY DATE_TRUNC('month', book_date) :: date
)

SELECT * FROM monthly_bookings
ORDER BY month;
""")

query2 = run_query("""          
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
                
                """)



query3 = run_query("""
WITH booking_detail AS (
    SELECT
        book_date, total_amount, segments_booked, first_departure,
        EXTRACT(DOW FROM book_date)::int AS dow,
        CASE
            WHEN EXTRACT(HOUR FROM book_date) BETWEEN 5 AND 11 THEN '1-Morning'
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
""")


query4 = run_query( """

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
                
                   """
    
)



## STREAMLIT DESIGN

st.title("Airline Revenue Dashboard")
st.write("Analyze airline bookings, revenue, ticket prices, and route performance.")



## Interactive section 1

## Analyzing monthly bookings and revenue 
st.header("Monthly Booking Analysis")


selected_month = st.selectbox( "Select a Month", query1["month"].tolist())

month_data = query1[query1["month"] == selected_month].iloc[0]

col1, col2, col3 = st.columns(3)

col1.metric(
    "Total Bookings (RUB)",
    f"₽{month_data['total_bookings']:,}"
)

col2.metric(
    "Total Revenue (RUB)",
    f"₽{month_data['total_revenue']:,.2f}"
)

col3.metric(
    "Average Booking Value (RUB)",
    f"₽{month_data['avg_booking_value']:,.2f}"
)


## Interactive section 2

st.header("Route Price Analysis")

query2["route"] = (
    query2["departure_airport"] + " → " +
    query2["arrival_airport"]
)

selected_route = st.selectbox(
    "Select a Route",
    query2["route"].tolist()
)

route_data = query2[
    query2["route"] == selected_route
]

st.dataframe(
    route_data,
    use_container_width=True
)




## INteraction 3

st.header("Bookings by Day of the Week")

daily_bookings = query3.groupby("day_name")["bookings"].sum()

st.bar_chart(
    daily_bookings,
    height=400,
    x_label="Day of the Week",
    y_label="Total Bookings"
)



## Interaction 4

st.header("Hourly Booking Analysis")

selected_hour = st.slider(
    "Select Booking Hour",
    min_value=0,
    max_value=23,
    value=12,
    step=1
)

hour_data = query4[query4["booking_hour"] == selected_hour].iloc[0]

st.subheader(f"Booking Statistics at {selected_hour:02d}:00")

col1, col2, col3 = st.columns(3)

col1.metric(
    "Total Bookings",
    f"{hour_data['total_bookings']:,}"
)

col2.metric(
    "Total Revenue",
    f"₽{hour_data['total_revenue']:,.2f}"
)

col3.metric(
    "Booking Percentage",
    f"{hour_data['booking_percentage']:.2f}%"
)

st.bar_chart(
    query4.set_index("booking_hour")["total_bookings"],
    height=400,
    x_label="Hour of the Day",
    y_label="Total Bookings"
)