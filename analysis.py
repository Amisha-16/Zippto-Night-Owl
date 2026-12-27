import duckdb, numpy as np, pandas as pd, os
from scipy import stats
os.chdir(os.path.dirname(os.path.abspath(__file__)))
c=duckdb.connect(); c.execute(open('sql/clean.sql').read())
q=lambda s:c.execute(s).df()
def show(t,s): print('\n##',t); print(q(s).to_string(index=False) if isinstance(s,str) else s.to_string())
show('counts',"select (select count(*) from raw) raw,(select count(*) from dedup) dedup,(select count(*) from raw where is_test) test_raw,(select count(*) from dedup where is_test) test,(select count(*) from dedup where status='CANCELLED' and not is_test) cancelled,(select count(*) from dedup where status='REFUNDED') refund_rows,(select count(*) from raw where city not in ('Mumbai','Bengaluru','Gurugram','Hyderabad')) bad_city,(select count(*) from raw where order_id in (select order_id from raw group by all having count(*)>1)) x")
show('exact dups',"select (select count(*) from raw)-(select count(*) from (select distinct * from raw)) exact")
cm="sum(net_rev-rider-packaging-store_cost)/count(*)"
build=f"count(*) n,avg(gmv) gmv,avg(discount) disc,avg(net_rev) net_rev,avg(rider) rider,avg(packaging) pack,avg(store_cost) store,{cm} cm"
for k in ["is_night","case when hr<4 then '00-04' when hr<6 then '04-06' when hr<22 then '06-22' else '22-24' end","city,is_night","hr<4,hr"]:
    show(k,f"select {k},{build} from orders_clean where since_launch {'and is_night' if k=='hr<4,hr' else ''} group by all order by all")
show('breakeven',"select grp,avg(net_rev-rider-packaging) var_cm,count(*)/(16*56.0) per_store_night,2300/avg(net_rev-rider-packaging) breakeven,sum(net_rev-rider-packaging-store_cost) total_cm, avg(delivery_fee) fee from orders_clean where since_launch and is_night group by grp")
show('total night',"select sum(net_rev-rider-packaging-store_cost) cm,sum(store_cost) store,count(*) n, avg(net_rev-delivery_fee+25-rider-packaging) var_if_all_fee25 from orders_clean where since_launch and is_night")
show('store nights empty',"select 16*56 total, 16*56-count(distinct (store_id,ts_ist::date)) empty from orders_clean where is_night")
# experiment
u=q("""with a as (select customer_id, experiment_group grp, c.city, signup_date from read_csv('data/experiment_assignment.csv') join read_csv('data/customers.csv') c using(customer_id)),
o as (select customer_id,
 count(*) filter(not since_launch) pre_orders, sum(gmv) filter(not since_launch) pre_gmv,
 count(*) filter(since_launch and is_night) n_orders, coalesce(sum(gmv) filter(since_launch and is_night),0) n_gmv,
 count(*) filter(since_launch and not is_night) d_orders,
 coalesce(sum(net_rev-rider-packaging) filter(since_launch and is_night),0) n_cm,
 coalesce(sum(net_rev-rider-packaging) filter(since_launch),0) all_cm from orders_clean group by 1)
select * from a left join o using(customer_id) order by customer_id""").fillna({k:0 for k in ['pre_orders','pre_gmv','n_orders','n_gmv','d_orders','n_cm','all_cm']})
u['conv']=(u.n_orders>0)*1.0;u['all_orders']=u.n_orders+u.d_orders;u['signup']=pd.to_datetime(u.signup_date).astype('int64')/8.64e13
t,k=u[u.grp=='free_delivery'],u[u.grp=='control']
print('\n## balance n',len(t),len(k),'SRM p',stats.chisquare([len(t),len(k)]).pvalue,'city p',stats.chi2_contingency(pd.crosstab(u.city,u.grp))[1])
def diff(name,a,b,den=None):
    if den is None:
        ma,mb=a[name].mean(),b[name].mean(); va,vb=a[name].var()/len(a),b[name].var()/len(b)
    else:
        def r(x):
            m=x[name].sum()/x[den].sum(); return m,((x[name]-m*x[den])/x[den].mean()).var()/len(x)
        (ma,va),(mb,vb)=r(a),r(b)
    d=ma-mb; se=np.sqrt(va+vb); return dict(metric=name+('/'+den if den else ''),free=ma,control=mb,diff=d,lo=d-1.96*se,hi=d+1.96*se,p=2*stats.norm.sf(abs(d/se)),lift=100*d/mb)
rows=[diff(m,t,k) for m in ['pre_orders','pre_gmv','signup','conv','n_orders','n_cm','d_orders','all_orders','all_cm']]+[diff('n_orders',t,k,'conv'),diff('n_gmv',t,k,'n_orders'),diff('n_cm',t,k,'n_orders')]
res=pd.DataFrame(rows);print(res.to_string(index=False));res.to_csv('data/experiment.csv',index=False)
w=q("select week,grp,count(*)/21000.0 x, count(distinct customer_id) buyers from orders_clean where since_launch and is_night group by 1,2")
w=q("""with s as (select e.customer_id,experiment_group grp,w.week, count(o.order_id) n from read_csv('data/experiment_assignment.csv') e cross join (select distinct week from orders_clean where since_launch) w left join orders_clean o on o.customer_id=e.customer_id and o.week=w.week and o.is_night group by all)
select grp,week,avg(n) m,var_samp(n)/count(*) v from s group by 1,2 order by 2,1""")
p=w.pivot(index='week',columns='grp')
wk=pd.DataFrame({'free':p.m.free_delivery,'control':p.m.control});d=wk.free-wk.control;se=np.sqrt(p.v.sum(axis=1))
wk['lift']=100*d/wk.control;wk['lo']=100*(d-1.96*se)/wk.control;wk['hi']=100*(d+1.96*se)/wk.control
show('weekly',wk);wk.to_csv('data/weekly.csv')
s=np.polyfit(range(len(wk)),wk.lift,1,cov=True);print('slope pts/wk',s[0][0],'se',s[1][0,0]**.5)
show('night users day orders pre/post',"""with n as (select distinct customer_id from orders_clean where is_night)
select (customer_id in (select * from n)) night_user, count(*) filter(not since_launch and not is_night)/count(distinct customer_id) pre, count(*) filter(since_launch and not is_night)/count(distinct customer_id) post, count(distinct customer_id) users from orders_clean group by 1""")
# forecast: weekday mean of last 4 weeks
x=q("select city,ts_ist::date d,count(*) n from orders_clean where is_night group by all")
x['d']=pd.to_datetime(x.d);x=x.pivot(index='d',columns='city',values='n').fillna(0)
def fc(h,days):
    m=h.tail(28).groupby(h.tail(28).index.dayofweek).mean(); return pd.DataFrame([m.loc[i.dayofweek] for i in days],index=days)
test=x.tail(14);pred=fc(x.iloc[:-14],test.index);print('\nbacktest WAPE',(pred.sum(axis=1)-test.sum(axis=1)).abs().sum()/test.values.sum())
f=fc(x,pd.date_range('2026-11-23',periods=28)).resample('W-SUN').sum().round();show('forecast',f);f.to_csv('data/forecast.csv')
show('weekly actual',x.resample('W-SUN').sum())
# robustness: regression-adjusted lift; scenario: everyone pays the Rs 25 night fee (control behaviour)
import statsmodels.formula.api as smf
m=smf.ols('n_orders ~ C(grp,Treatment("control"))+pre_orders+pre_gmv+signup',u).fit(cov_type='HC1')
print('\nadjusted diff',m.params.iloc[1],m.conf_int().iloc[1].tolist(),'signup SMD',(t.signup.mean()-k.signup.mean())/u.signup.std())
sc=q("""with st as (select city,count(*) filter(night_enabled)*56 nights from read_csv('data/stores.csv') group by 1),
u as (select c.city, count(*) users, count(*) filter(experiment_group='control') ctl from read_csv('data/experiment_assignment.csv') join read_csv('data/customers.csv') c using(customer_id) group by 1),
o as (select city,count(*) n,avg(net_rev-rider-packaging) var_cm,sum(refund)/count(*) refund from orders_clean where since_launch and is_night and grp='control' group by 1)
select city,n*users/ctl/nights orders_per_store_night,var_cm,2300/var_cm breakeven,var_cm-2300/(n*users/ctl/nights) cm_at_fee25,var_cm-2300/(n*users/ctl/nights)-refund cm_after_refunds,
 (var_cm*n*users/ctl-2300*nights)/8 weekly_total from o join st using(city) join u using(city) order by cm_at_fee25 desc""")
show('scenario fee25',sc);sc.to_csv('data/scenario.csv',index=False)