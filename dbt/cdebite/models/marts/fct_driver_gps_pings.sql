SELECT
    ping_id,
    courier_id,
    order_id,
    ping_timestamp,
    received_at,
    latitude,
    longitude,
    speed_kmh,
    heading_deg,
    accuracy_m,
    courier_status,
    battery_pct,
    source_record_count
FROM {{ ref('int_driver_gps_pings_current') }}
