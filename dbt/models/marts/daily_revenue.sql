select
    cast(o.order_ts as date) as order_date,
    o.channel,
    o.region,
    count(distinct o.order_id) as orders,
    count(distinct o.customer_id) as customers,
    round(sum(i.line_total), 2) as revenue
from {{ ref('stg_orders') }} o
join {{ ref('stg_order_items') }} i using (order_id)
where o.status = 'completed'
group by 1, 2, 3
