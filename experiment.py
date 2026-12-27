import duckdb, numpy as np, pandas as pd
from scipy import stats

c = duckdb.connect()
c.execute(open('sql/clean.sql').read())

# One row per assigned user: group, city, signup date, pre-launch and post-launch behaviour
u = c.execute("""
with a as (
  select e.customer_id, e.experiment_group as grp, cu.city, cu.signup_date
  from read_csv('data/experiment_assignment.csv') e
  join read_csv('data/customers.csv') cu using (customer_id)
),
o as (
  select customer_id,
    count(*) filter (where not since_launch) as pre_orders,
    sum(gmv) filter (where not since_launch) as pre_gmv,
    count(*) filter (where since_launch and is_night) as night_orders,
    sum(gmv) filter (where since_launch and is_night) as night_gmv,
    count(*) filter (where since_launch and not is_night) as day_orders,
    sum(net_rev - rider - packaging) filter (where since_launch and is_night) as night_margin
  from orders_clean group by 1
)
select * from a left join o using (customer_id)
""").df().fillna(0)

u['converted'] = (u.night_orders > 0).astype(float)
u['signup_days'] = (pd.to_datetime(u.signup_date) - pd.Timestamp('2026-01-01')).dt.days
free, ctl = u[u.grp == 'free_delivery'], u[u.grp == 'control']

print("\n--- 1. RANDOMISATION CHECKS ---")
print("users: free", len(free), " control", len(ctl))
print("group size 50/50 test p =", round(stats.chisquare([len(free), len(ctl)]).pvalue, 3))
print("city mix p =", round(stats.chi2_contingency(pd.crosstab(u.city, u.grp))[1], 3))

def compare(col, den=None):
    """Free minus control, with a 95% confidence interval and p-value."""
    if den is None:
        ma, mb = free[col].mean(), ctl[col].mean()
        va, vb = free[col].var() / len(free), ctl[col].var() / len(ctl)
    else:  # ratio metric, e.g. margin per night order, handled at user level
        def r(x):
            m = x[col].sum() / x[den].sum()
            return m, ((x[col] - m * x[den]) / x[den].mean()).var() / len(x)
        (ma, va), (mb, vb) = r(free), r(ctl)
    d = ma - mb
    se = np.sqrt(va + vb)
    return [col + ('/' + den if den else ''), round(ma, 3), round(mb, 3), round(d, 3),
            round(d - 1.96 * se, 3), round(d + 1.96 * se, 3),
            round(2 * stats.norm.sf(abs(d / se)), 4), round(100 * d / mb, 1)]

cols = ['metric', 'free', 'control', 'diff', 'ci_low', 'ci_high', 'p_value', 'lift_%']
print("\nBalance on things measured BEFORE the experiment (should show no real difference):")
print(pd.DataFrame([compare(x) for x in ['pre_orders', 'pre_gmv', 'signup_days']], columns=cols).to_string(index=False))

print("\n--- 2. EFFECT OF FREE DELIVERY (since launch) ---")
rows = [compare('converted'), compare('night_orders'), compare('night_gmv', 'night_orders'),
        compare('night_margin', 'night_orders'), compare('night_margin'), compare('day_orders')]
print(pd.DataFrame(rows, columns=cols).to_string(index=False))
print("converted = share of users with 1+ night order | night_orders = per assigned user")
print("night_gmv/night_orders = AOV | night_margin = before the fixed store cost")

print("\n--- 3. NOVELTY CHECK: lift by week ---")
w = c.execute("""
with wk as (select distinct week from orders_clean where since_launch),
s as (
  select e.customer_id, e.experiment_group as grp, wk.week, count(o.order_id) as n
  from read_csv('data/experiment_assignment.csv') e cross join wk
  left join orders_clean o on o.customer_id = e.customer_id and o.week = wk.week and o.is_night
  group by all
)
select week, grp, avg(n) as m, var_samp(n) / count(*) as v from s group by all order by week
""").df()
p = w.pivot(index='week', columns='grp')
d = p.m.free_delivery - p.m.control
se = np.sqrt(p.v.sum(axis=1))
out = pd.DataFrame({'free': p.m.free_delivery.round(4), 'control': p.m.control.round(4),
                    'lift_%': (100 * d / p.m.control).round(1),
                    'ci_low_%': (100 * (d - 1.96 * se) / p.m.control).round(1),
                    'ci_high_%': (100 * (d + 1.96 * se) / p.m.control).round(1)})
print(out.to_string())
slope = np.polyfit(range(len(out)), out['lift_%'], 1)[0]
print("lift changes by about", round(slope, 1), "percentage points per week")