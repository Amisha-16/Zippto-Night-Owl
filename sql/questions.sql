-- Q1
select count(*) as delivered_orders from orders_clean;
-- Q2
select city, round(sum(gmv - refund), 2) as net_gmv from orders_clean where since_launch group by 1 order by 2 desc;
-- Q3
select round(100 * avg(is_night::int), 3) as night_share_pct from orders_clean where since_launch;
-- Q4
select is_night, round(avg(gmv), 2) as aov from orders_clean where since_launch group by 1 order by 1;
-- Q5
select is_night, round(100 * avg(on_time), 3) as on_time_pct from orders_clean where since_launch group by 1 order by 1;
-- Q6
select is_night, round(sum(net_rev - rider - packaging - store_cost) / count(*), 2) as cm_per_order, round(sum(net_rev - rider - packaging - store_cost - refund) / count(*), 2) as cm_if_refunds_deducted from orders_clean where since_launch group by 1 order by 1;
-- Q7
select city, round(sum(net_rev - rider - packaging - store_cost) / count(*), 2) as night_cm_per_order from orders_clean where since_launch and is_night group by 1 order by 2;
-- Q8
select round(100 * avg((n >= 2)::int), 3) as night_repeat_pct, count(*) as night_customers from (select customer_id, count(*) as n from orders_clean where since_launch and is_night group by 1);
-- Q9
select is_night, round(100 * sum(refund) / sum(gmv), 3) as refund_rate_pct from orders_clean where since_launch group by 1 order by 1;
-- Q10
select (select count(*) from raw) - (select count(*) from dedup) as duplicate_rows_removed;
-- Q11
select count(*) as utc_rows from raw where created_at like '%Z';
-- Q12
with a as (select experiment_group as grp, count(*) as users from read_csv('data/experiment_assignment.csv') group by 1),
o as (select grp, count(*) as night_orders from orders_clean where since_launch and is_night group by 1)
select grp, night_orders, users, round(night_orders / users, 5) as per_user,
  round(100 * (night_orders / users / (min(night_orders / users) over ()) - 1), 2) as lift_vs_lower_pct
from a join o using (grp) order by grp;