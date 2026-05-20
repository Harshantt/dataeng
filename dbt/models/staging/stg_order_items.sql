select
    order_id,
    line_number,
    product_id,
    quantity,
    unit_price,
    discount_pct,
    line_total
from {{ source('warehouse', 'fact_order_items') }}
