import duckdb, pandas as pd
pd.set_option('display.width', 200)

c = duckdb.connect()
c.execute(open('sql/clean.sql').read())

# Average Rs per order, from GMV down to contribution margin. Since launch only.
cols = """count(*) as orders,
  round(avg(gmv), 1) as gmv,
  round(avg(gmv - discount), 1) as after_discount,
  round(avg(net_rev), 1) as net_revenue,
  round(avg(rider), 1) as rider,
  round(avg(packaging), 1) as packaging,
  round(avg(store_cost), 1) as store_cost,
  round(sum(net_rev - rider - packaging - store_cost) / count(*), 2) as margin"""

def run(title, key, extra=""):
    print(f"\n--- {title} ---")
    print(c.execute(f"select {key} as grp, {cols} from orders_clean where since_launch {extra} group by 1 order by 1").df().to_string(index=False))

run("1. NIGHT vs DAY", "case when is_night then 'night' else 'day' end")
run("2. BY HOUR BAND", "case when hr < 4 then '00-04 night' when hr < 6 then '04-06' when hr < 22 then '06-22' else '22-24' end")
run("3. BY CITY AND PERIOD", "city || case when is_night then ' night' else ' day' end")
run("4. NIGHT, EACH HOUR", "hr", "and is_night")

print("\n--- 5. STORE-NIGHTS ---")
print(c.execute("""select count(*) filter (where night_enabled) as night_stores,
  count(*) filter (where night_enabled) * 56 as store_nights,
  count(*) filter (where night_enabled) * 56 * 2300 as total_store_cost
  from read_csv('data/stores.csv')""").df().to_string(index=False))

print("\n--- 6. BREAK-EVEN: what if every user paid the Rs 25 night fee? ---")
print("(uses the control group's behaviour, scaled up to all users in the city)")
sc = c.execute("""
with st as (select city, count(*) filter (where night_enabled) * 56 as store_nights
            from read_csv('data/stores.csv') group by 1),
u as (select cu.city, count(*) as users,
        count(*) filter (where e.experiment_group = 'control') as control_users
      from read_csv('data/experiment_assignment.csv') e
      join read_csv('data/customers.csv') cu using (customer_id) group by 1),
o as (select city, count(*) as n,
        avg(net_rev - rider - packaging) as before_store,
        sum(refund) / count(*) as refund
      from orders_clean where since_launch and is_night and grp = 'control' group by 1)
select city,
  round(n * users / control_users / store_nights, 1) as orders_per_store_night,
  round(before_store, 1) as margin_before_store_cost,
  round(2300 / before_store, 1) as breakeven_orders,
  round(before_store - 2300 / (n * users / control_users / store_nights), 1) as margin_per_order,
  round(before_store - 2300 / (n * users / control_users / store_nights) - refund, 1) as after_refunds
from o join st using (city) join u using (city) order by margin_per_order desc
""").df()
print(sc.to_string(index=False))