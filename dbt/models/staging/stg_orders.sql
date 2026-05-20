select
    order_id,
    customer_id,
    cast(order_ts as timestamp) as order_ts,
    channel,
    region,
    status
from {{ source('warehouse', 'fact_orders') }}
