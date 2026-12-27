-- 1. Load raw orders (keep created_at as text so we can see which rows end in Z = UTC)
create or replace table raw as
select * from read_csv('data/orders.csv', types={'created_at':'VARCHAR'});

-- 2. Fix timestamps to IST, then remove duplicates
create or replace table dedup as
with t as (
  select *,
    created_at like '%Z' as is_utc,
    cast(replace(replace(created_at,'T',' '),'Z','') as timestamp)
      + case when created_at like '%Z' then interval 330 minute else interval 0 minute end as ts_ist
  from raw
)
select * from t
qualify row_number() over (partition by order_id order by is_utc, city) = 1;

-- 3. Refunds are separate rows with order_id like O123-R. Strip the -R and total them per order
create or replace table refunds as
select regexp_replace(order_id, '-R$', '') as order_id, -sum(gmv) as refund
from dedup
where status = 'REFUNDED' and not is_test
group by 1;

-- 4. Delivered, non-test orders with city, experiment group, costs and refunds attached
create or replace table base as
select d.order_id, d.customer_id, d.store_id, s.city, d.ts_ist,
  hour(d.ts_ist) as hr,
  hour(d.ts_ist) < 4 as is_night,
  d.ts_ist >= timestamp '2026-09-28' as since_launch,
  cast(date_trunc('week', d.ts_ist) as date) as week,
  e.experiment_group as grp,
  d.gmv, d.discount, d.delivery_fee,
  coalesce(r.refund, 0) as refund,
  (d.delivered_minutes <= d.promised_minutes)::int as on_time,
  0.22 * (d.gmv - d.discount) + d.delivery_fee as net_rev,
  h.rider_cost_per_order as rider,
  7.0::double as packaging
from dedup d
join read_csv('data/stores.csv') s using (store_id)
join read_csv('data/experiment_assignment.csv') e using (customer_id)
join read_csv('data/cost_rider_by_hour.csv') h on h.hour = hour(d.ts_ist)
left join refunds r using (order_id)
where d.status = 'DELIVERED' and not d.is_test;

-- 5. Night store cost: Rs 2,300 for every night-enabled store, every night since launch,
--    including nights with no orders. Totalled per city per week.
create or replace table nightcost as
select s.city, cast(date_trunc('week', n.d) as date) as week, count(*) * 2300::double as cost
from read_csv('data/stores.csv') s,
  (select unnest(generate_series(date '2026-09-28', date '2026-11-22', interval 1 day)) as d) n
where s.night_enabled
group by 1, 2;

-- 6. Final clean table. Each night order carries its share of its city-week store cost
create or replace table orders_clean as
select b.*,
  case when is_night and since_launch
       then n.cost / count(*) over (partition by b.city, b.week, is_night)
       else 0 end as store_cost
from base b
left join nightcost n using (city, week);