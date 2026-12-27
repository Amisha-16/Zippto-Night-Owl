import duckdb

c = duckdb.connect()
c.execute(open('sql/clean.sql').read())
c.execute("""
copy (
  select order_id, customer_id, store_id, city, hr, week, grp, since_launch, is_night,
         gmv, refund, net_rev, rider, packaging, store_cost, on_time
  from orders_clean order by ts_ist
) to 'data/dash.parquet' (compression zstd)
""")
print("saved data/dash.parquet")