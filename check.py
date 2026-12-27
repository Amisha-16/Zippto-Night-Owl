import duckdb

c = duckdb.connect()
c.execute(open('sql/clean.sql').read())
print(c.execute("""
    select
      (select count(*) from raw)         as raw_rows,
      (select count(*) from dedup)       as after_dedup,
      (select count(*) from orders_clean) as delivered
""").df())