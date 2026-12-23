WITH sessions AS (

    SELECT
        session_id,
        CAST(MIN(event_timestamp) AS DATE) AS session_date,

        COUNT(*) AS event_count,

        MIN(CASE WHEN event_name = 'app_opened'
            THEN event_timestamp END) AS app_opened_at,

        MIN(CASE WHEN event_name = 'restaurant_viewed'
            THEN event_timestamp END) AS restaurant_viewed_at,

        MIN(CASE WHEN event_name = 'item_added'
            THEN event_timestamp END) AS item_added_at,

        MIN(CASE WHEN event_name = 'checkout_started'
            THEN event_timestamp END) AS checkout_started_at,

        MIN(CASE WHEN event_name = 'order_placed'
            THEN event_timestamp END) AS order_placed_at

    FROM {{ ref('int_app_events_current') }}

    WHERE session_id IS NOT NULL

    GROUP BY session_id

)

SELECT
    *,

    app_opened_at IS NOT NULL AS opened_app,

    COALESCE(
        restaurant_viewed_at >= app_opened_at,
        FALSE
    ) AS reached_restaurant,

    COALESCE(
        restaurant_viewed_at >= app_opened_at
        AND item_added_at >= restaurant_viewed_at,
        FALSE
    ) AS reached_cart,

    COALESCE(
        restaurant_viewed_at >= app_opened_at
        AND item_added_at >= restaurant_viewed_at
        AND checkout_started_at >= item_added_at,
        FALSE
    ) AS reached_checkout,

    COALESCE(
        restaurant_viewed_at >= app_opened_at
        AND item_added_at >= restaurant_viewed_at
        AND checkout_started_at >= item_added_at
        AND order_placed_at >= checkout_started_at,
        FALSE
    ) AS completed_funnel

FROM sessions
