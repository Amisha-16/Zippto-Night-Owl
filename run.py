import duckdb, json, re, os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
c=duckdb.connect(); c.execute(open('sql/clean.sql').read())
ans=[]
for block in re.split(r'-- Q\d+\n',open('sql/questions.sql').read())[1:]:
    df=c.execute(block).df(); ans.append((block.strip(),df.to_string(index=False)))
json.dump(ans,open('data/answers.json','w'))
c.execute("copy (select order_id,customer_id,store_id,city,hr,week,grp,since_launch,is_night,gmv,refund,net_rev,rider,packaging,store_cost,on_time from orders_clean order by ts_ist) to 'data/dash.parquet' (compression zstd)")