import streamlit as st, pandas as pd, numpy as np, os, plotly.graph_objects as go, plotly.express as px
st.set_page_config("Zippto Night Owl", page_icon="🌙", layout="wide")
NIGHT, DAY, LOSS, GAIN, MUTED = "#8FA3FF", "#F2C75C", "#FF6B6B", "#4FD6A8", "#9FB0CC"
HERE = os.path.dirname(os.path.abspath(__file__))
PLAY_CSS = """<style>
@import url('https://fonts.googleapis.com/css2?family=Fraunces:wght@600;700&family=DM+Sans:wght@400;500;700&display=swap');
html, body, [class*="css"] {font-family:'DM Sans',sans-serif;}
h1,h2,h3 {font-family:'Fraunces',serif !important; font-weight:600 !important;}
.stApp {background:linear-gradient(180deg,#0A1122 0%,#0F1A2E 60%);}
[data-testid="stSidebar"] {background:#0D1830; border-right:1px solid #1E2E52;}
.stApp, .stApp p, .stApp label, .stApp span, .stApp li {color:#E8ECF4;}
[data-testid="stHeader"] {background:transparent;}
.block-container {padding-top:1.2rem; max-width:1300px;}
.hero {display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; gap:28px; border:1px solid #2C3E6B; border-radius:18px; padding:30px 36px; margin-bottom:20px;
  background-color:#14204A;
  background-image:radial-gradient(1.5px 1.5px at 20px 30px,#fff,transparent),radial-gradient(1px 1px at 90px 70px,#cfd8ff,transparent),radial-gradient(1.5px 1.5px at 160px 20px,#fff,transparent),radial-gradient(1px 1px at 130px 90px,#9fb4ff,transparent),linear-gradient(120deg,#2A3C80 0%,#16213F 60%,#0E1730 100%);
  background-size:200px 110px,200px 110px,200px 110px,200px 110px,100% 100%;}
.hero h1 {margin:0; font-size:2.4rem; color:#fff;}
.hero p {margin:8px 0 0; color:#C4D0EA; font-size:1.05rem; max-width:520px;}
.stats {display:flex; gap:34px;}
.stats div {text-align:right;}
.stats small {color:#B7C4E4; font-size:.95rem;}
.stats b {display:block; font-family:'Fraunces',serif; font-size:3rem; line-height:1.1; color:var(--v);}
.stats span {color:#B7C4E4; font-size:.85rem;}
.kpi {background:#142039; border:1px solid #243556; border-radius:12px; padding:14px 16px;}
.kpi small {color:#9FB0CC;} .kpi b {display:block; font-size:1.35rem; color:#fff; margin-top:2px; white-space:nowrap;}
div[data-testid="stMetric"] {background:#142039; border:1px solid #243556; border-radius:12px; padding:12px 16px;}
button[data-baseweb="tab"] {font-size:1rem;}
[data-stale="true"] {opacity:1 !important; transition:none !important;}
[data-testid="stStatusWidget"] {visibility:hidden;}
.intro {background:#142039; border:1px solid #2C3E6B; border-left:6px solid #8FA3FF; border-radius:12px; padding:16px 22px; margin-bottom:14px;}
.intro b {color:#fff;}
.owl {background:#142039; border:1px solid #2C3E6B; border-left:6px solid #F2C75C; border-radius:12px; padding:14px 22px; margin:12px 0;}
.owl h4 {margin:0 0 6px; color:#F2C75C; font-family:'DM Sans',sans-serif;}
.owl li {margin-bottom:5px; color:#E8ECF4;}
.kpi, div[data-testid="stMetric"] {transition:transform .15s, border-color .15s;}
.kpi:hover, div[data-testid="stMetric"]:hover {transform:translateY(-3px); border-color:#8FA3FF;}
</style>"""

@st.cache_data
def load():
    d = pd.read_parquet(os.path.join(HERE, 'data/dash.parquet'))
    d['week'] = pd.to_datetime(d.week).dt.date
    d['band'] = np.select([d.hr < 4, d.hr < 6, d.hr < 22], ['00-04', '04-06', '06-22'], '22-24')
    d['margin'] = d.net_rev - d.rider - d.packaging - d.store_cost
    d['period'] = np.where(d.is_night, 'night', 'day')
    return d

@st.cache_data
def pg_base():
    f = load(); c = f[(f.grp == 'control') & f.since_launch & f.is_night]
    st_ = pd.read_csv(os.path.join(HERE, 'data/stores.csv')); stores = st_[st_.night_enabled].groupby('city').size()
    u = pd.read_csv(os.path.join(HERE, 'data/experiment_assignment.csv')).merge(pd.read_csv(os.path.join(HERE, 'data/customers.csv'))[['customer_id', 'city']], on='customer_id')
    scale = u.groupby('city').size() / u[u.experiment_group == 'control'].groupby('city').size()
    g = c.groupby('city').agg(n=('gmv', 'size'), rider=('rider', 'mean'), refund=('refund', 'mean'), v=('net_rev', 'mean'), pk=('packaging', 'mean'))
    b = pd.DataFrame({'stores': stores, 'ops': g.n * scale / (stores * 56), 'rider': g.rider, 'refund': g.refund, 'var_ex_fee': g.v - g.rider - g.pk - 25})
    return b.dropna()


SCENE = """<style>
body{margin:0;font-family:'DM Sans',sans-serif;color:#E8ECF4}
.sky{position:relative;height:430px;border-radius:18px;overflow:hidden;border:1px solid #2C3E6B;
 background:radial-gradient(ellipse at 80% 0%,#2A3C80 0%,#16213F 45%,#0A1122 100%)}
.stars{position:absolute;inset:0;background-image:radial-gradient(1.5px 1.5px at 30px 40px,#fff,transparent),radial-gradient(1px 1px at 110px 90px,#cfd8ff,transparent),radial-gradient(1.5px 1.5px at 190px 25px,#fff,transparent),radial-gradient(1px 1px at 70px 150px,#9fb4ff,transparent);background-size:220px 170px;animation:tw 3.5s ease-in-out infinite alternate}
@keyframes tw{from{opacity:.35}to{opacity:1}}
.moon{position:absolute;right:34px;top:14px;font-size:3.4rem;filter:drop-shadow(0 0 18px #cfd8ff);animation:gl 4s ease-in-out infinite alternate}
@keyframes gl{from{transform:scale(.95)}to{transform:scale(1.07)}}
.total{position:absolute;left:28px;top:14px}
.total small{color:#B7C4E4}.total b{display:block;font-family:Fraunces,serif;font-size:3.2rem;line-height:1.1}
.city{position:absolute;left:0;right:0;top:110px;height:300px;display:flex;justify-content:space-around;align-items:flex-start;padding:0 30px}
.col{position:relative;width:20%;height:300px}
.line{position:absolute;left:-10%;right:-10%;top:150px;border-top:1px dashed #5B6C99}
.t{position:absolute;left:18%;right:18%;border-radius:6px 6px 0 0;transition:top 1s cubic-bezier(.2,.9,.2,1),height 1s cubic-bezier(.2,.9,.2,1);
 background-image:repeating-linear-gradient(90deg,transparent 0 9px,rgba(10,17,34,.35) 9px 12px),repeating-linear-gradient(0deg,transparent 0 11px,rgba(10,17,34,.35) 11px 14px),linear-gradient(var(--c1),var(--c2));box-shadow:0 0 26px var(--g)}
.lbl{position:absolute;left:0;right:0;top:283px;text-align:center;color:#C9D4EA;font-size:.95rem}
.v{position:absolute;left:0;right:0;text-align:center;font-weight:700;font-size:1.05rem}
</style>
<div class="sky"><div class="stars"></div><div class="moon">🌙</div>
<div class="total"><small>Night profit per week, all cities</small><b id="tot"></b></div>
<div class="city">__COLS__</div></div>
<script>
const H=150,els=[...document.querySelectorAll('.t')];
function fmt(x){return (x<0?'−':'+')+'₹'+Math.abs(Math.round(x)).toLocaleString('en-IN')}
function setT(e,h){e.style.top=(H-Math.max(h,0))+'px';e.style.height=Math.abs(h)+'px'}
function setV(e,h,val){const v=e.parentNode.querySelector('.v');v.style.top=(h>=0?H-h-26:H+Math.abs(h)+6)+'px';v.style.color=val>=0?'#4FD6A8':'#FF6B6B'}
els.forEach(e=>{const p=+e.dataset.prev,t=+e.dataset.to,val=+e.dataset.val,pv=+e.dataset.pv;
 const good=val>=0;e.style.setProperty('--c1',good?'#4FD6A8':'#FF6B6B');e.style.setProperty('--c2',good?'#1C7F66':'#9E2F3A');e.style.setProperty('--g',good?'rgba(79,214,168,.55)':'rgba(255,107,107,.55)');
 setT(e,p);setV(e,p,pv);requestAnimationFrame(()=>requestAnimationFrame(()=>{setT(e,t);setV(e,t,val)}));
 count(e.parentNode.querySelector('.v'),pv,val)});
function count(el,a,b){const t0=performance.now();(function f(t){const k=Math.min(1,(t-t0)/1000),e=1-Math.pow(1-k,3);el.textContent=fmt(a+(b-a)*e);if(k<1)requestAnimationFrame(f)})(t0)}
const T=document.getElementById('tot');const tv=+'__TOT__',tp=+'__PTOT__';count(T,tp,tv);T.style.color=tv>=0?'#4FD6A8':'#FF6B6B';
</script>"""


def money(x): return f"{'−' if x < 0 else '+'}₹{abs(x):,.0f}"

def explain(base, r, prev, pset, cur):
    """Plain-language commentary on what the user just did and why the towers moved."""
    L, tot, ptot = [], float(r.profit.sum()), float(sum(prev.values()))
    op = [c for c in r.index if c in cur['open']]
    mult = lambda f, l: max(0.2, 1 - l / 100 * (f - 25) / 10)
    if pset is not None:
        if cur['fee'] != pset['fee']:
            d = cur['fee'] - pset['fee']; ch = 100 * (mult(cur['fee'], cur['loss']) / mult(pset['fee'], pset['loss']) - 1)
            L.append(f"You {'raised' if d > 0 else 'cut'} the fee from ₹{pset['fee']} to ₹{cur['fee']}. Every order now brings ₹{abs(d)} {'more' if d > 0 else 'less'}, but the model expects {abs(ch):.0f}% {'fewer' if ch < 0 else 'more'} orders, because customers react to price.")
            if cur['fee'] > 25: L.append("Careful: only fees of ₹0 and ₹25 were really tested, so anything above ₹25 is a guess.")
        if cur['loss'] != pset['loss']:
            L.append("That sensitivity slider has no effect at ₹25, because ₹25 is the price today's demand was measured at. Move the fee away from ₹25 to see it work." if cur['fee'] == 25 else
                     f"You told the model customers are {'more' if cur['loss'] > pset['loss'] else 'less'} sensitive to price ({cur['loss']:.1f}% of orders lost per ₹10). That decides how many orders a fee change wins or costs.")
        if cur['rider'] != pset['rider']:
            n = sum(r.ops[c] * base.stores[c] * 7 for c in op); d = cur['rider'] - pset['rider']
            L.append(f"Rider cost {'rose' if d > 0 else 'fell'} by ₹{abs(d)} per order. With about {n:,.0f} night orders a week, that moves profit by roughly ₹{abs(d) * n:,.0f} a week, and it hits every city the same way.")
        if cur['refunds'] != pset['refunds']:
            L.append("Refunds are now subtracted: about ₹13 comes off every night order, so cities that looked fine can turn red." if cur['refunds'] else "Refunds are no longer subtracted, so this is the cost-sheet view of margin.")
        for c in set(pset['open']) - set(cur['open']):
            p = prev.get(c, 0); L.append(f"You closed {c}, which was {'making' if p > 0 else 'losing'} about ₹{abs(p):,.0f} a week. A store costs ₹2,300 a night whether or not anyone orders, so closing a loser removes that cost completely.")
        for c in set(cur['open']) - set(pset['open']):
            L.append(f"You opened {c}. It now pays ₹2,300 a night per store, and needs about {2300 / r['var'][c]:.0f} orders per store-night to cover it.")
        flips = [c for c in r.index if c in op and c in pset['open'] and prev.get(c, 0) * r.profit[c] < 0]
        for c in flips: L.append(f"{c} flipped from {'red to green' if r.profit[c] > 0 else 'green to red'}.")
    if op:
        w, b = r.loc[op].profit.idxmin(), r.loc[op].profit.idxmax()
        for c, tag in ([(b, 'strongest'), (w, 'weakest')] if w != b else [(w, 'only open city')]):
            L.append(f"{c} is the {tag}: {r.ops[c]:.0f} orders per store-night against {2300 / r['var'][c]:.0f} needed to break even. The fixed ₹2,300 store cost works out to ₹{2300 / r.ops[c]:.0f} per order, against ₹{r['var'][c]:.0f} of margin before store cost.")
    else: L.append("No city is open at night, so night delivery costs and earns nothing.")
    if pset is None: L.insert(0, "This is the starting picture: night delivery with a ₹25 fee in every city, using real order volumes from the control group.")
    elif len(L) == 0 or abs(tot - ptot) < 1: L.insert(0, "Nothing moved. Try a different slider or a button above.")
    else: L.append(f"Net effect: weekly profit moved from {money(ptot)} to {money(tot)}.")
    return L

@st.fragment
def playground():
    base = pg_base(); cities = list(base.index)
    for k, v in dict(fee=25, loss=6.0, rider=58, refunds=False, open=cities).items():
        st.session_state.setdefault(k, v)
    def sim(fee, loss, rider, open_c, refunds):
        rows = []
        for c in cities:
            b = base.loc[c]
            if c not in open_c: rows.append((c, 0, 0, 0, 0)); continue
            ops = b.ops * max(0.2, 1 - loss / 100 * (fee - 25) / 10)
            var = b.var_ex_fee + fee + (b.rider - rider) - (b.refund if refunds else 0)
            rows.append((c, ops, var, var - 2300 / ops, (ops * var - 2300) * b.stores * 7))
        return pd.DataFrame(rows, columns=['city', 'ops', 'var', 'cm', 'profit']).set_index('city')
    def preset(**kw):
        for k, v in kw.items(): st.session_state[k] = v
    def best():
        import itertools; top = None
        for f in range(0, 26, 5):
            for n in range(1, len(cities) + 1):
                for oc in itertools.combinations(cities, n):
                    p = sim(f, st.session_state.loss, st.session_state.rider, list(oc), st.session_state.refunds).profit.sum()
                    if top is None or p > top[0]: top = (p, f, list(oc))
        preset(fee=top[1], open=top[2])
    b1, b2, b3, b4 = st.columns(4)
    b1.button("Free delivery for all", on_click=preset, kwargs=dict(fee=0, open=cities), width='stretch')
    b2.button("Charge ₹25 everywhere", on_click=preset, kwargs=dict(fee=25, open=cities), width='stretch')
    b3.button("Only the 2 biggest cities", on_click=preset, kwargs=dict(fee=25, open=list(base.ops.sort_values().index[-2:])), width='stretch')
    b4.button("✨ Best setup (fee ₹0-25)", on_click=best, width='stretch')
    L, R = st.columns([1, 2])
    L.slider("Night delivery fee (₹)", 0, 60, key="fee")
    L.slider("Orders lost per ₹10 fee increase (%)", 0.0, 15.0, key="loss", step=0.5, help="6% is the short-run effect measured in the experiment. Real long-run demand may be lower.")
    L.slider("Rider cost per night order (₹)", 30, 80, key="rider")
    L.multiselect("Cities open at night", cities, key="open")
    L.checkbox("Subtract refunds from margin", key="refunds")
    r = sim(st.session_state.fee, st.session_state.loss, st.session_state.rider, st.session_state.open, st.session_state.refunds)
    prev = st.session_state.get('pg_prev', {c: 0 for c in cities}); ptot = st.session_state.get('pg_ptot', 0)
    tot = float(r.profit.sum()); H = 150; cap = 60000
    h = lambda v: max(-1, min(1, v / cap)) * H
    cols = ''.join(f'<div class="col"><div class="line"></div><div class="t" data-prev="{h(prev.get(c, 0)):.1f}" data-to="{h(r.profit[c]):.1f}" data-val="{r.profit[c]:.0f}" data-pv="{prev.get(c, 0):.0f}"></div><div class="v"></div><div class="lbl">{c}</div></div>' for c in cities)
    html = SCENE.replace('__COLS__', cols).replace('__TOT__', f'{tot:.0f}').replace('__PTOT__', f'{ptot:.0f}')
    with R:
        if hasattr(st, 'iframe'): st.iframe(html, height=440)
        else:
            import streamlit.components.v1 as components
            components.html(html, height=440)
    cur = dict(fee=st.session_state.fee, loss=st.session_state.loss, rider=st.session_state.rider, refunds=st.session_state.refunds, open=list(st.session_state.open))
    pset = st.session_state.get('pg_pset')
    note = ''.join(f'<li>{x}</li>' for x in explain(base, r, prev, pset, cur))
    st.markdown(f'<div class="owl"><h4>🦉 Night Owl explains what just happened</h4><ul>{note}</ul></div>', unsafe_allow_html=True)
    st.session_state['pg_pset'] = cur
    st.session_state['pg_prev'] = {c: float(r.profit[c]) for c in cities}; st.session_state['pg_ptot'] = tot
    n_open = len(st.session_state.open); n_good = int((r.profit > 0).sum())
    st.markdown(f"**{'Night delivery makes' if tot >= 0 else 'Night delivery loses'} about ₹{abs(tot):,.0f} a week.** {n_good} of {n_open} open cities make money.")
    t = r[r.ops > 0].assign(breakeven=lambda x: 2300 / x['var']).round(1)
    if len(t): st.dataframe(t.rename(columns={'ops': 'orders per store-night', 'var': 'margin per order before store cost', 'cm': 'margin per order', 'profit': 'profit per week', 'breakeven': 'orders needed to break even'}), width='stretch')
    st.caption("A projection, not a test. It assumes every user behaves like today's control group, and that demand moves in a straight line with the fee. Only two fee levels (₹0 and ₹25) were actually tested.")

full = load(); d = full
page = st.sidebar.radio("Section", ["📊 Dashboard", "🎮 Playground"], label_visibility="collapsed")
if page == "🎮 Playground":
    st.markdown(PLAY_CSS, unsafe_allow_html=True)
    st.title("🎮 Playground")
    with st.expander("💭 Why I built this playground", expanded=False):
        st.markdown("""
**1. The dashboard shows what happened. A decision needs what would happen if.** The numbers say nights lost ₹21.52 per order. The next question is what to change, and a single number cannot answer that.

**2. Three things decide whether night delivery pays, and they pull against each other.** Price (the fee), volume (orders per store-night) and a fixed cost (₹2,300 per store per night). A higher fee earns more per order but loses orders. A quiet store cannot spread its fixed cost over enough orders.

**3. The CFO and Growth argue from one number each.** The CFO sees the loss. Growth sees the repeat rate. I wanted either of them to move the levers and see which side the evidence supports, instead of trusting my slide.

**4. Only real measurements go in the model.** Order volumes, margins and the effect of free delivery come from the data. Everything else is a slider, so the assumptions are visible and can be changed.

**5. Honest limits.** Only two fees (₹0 and ₹25) were tested, so the model draws a straight line between them. The free-delivery effect also faded over the 8 weeks, so the default sensitivity is probably too generous. Treat it as a way to think, not a forecast.
""")
    st.markdown('<div class="intro"><b>See how it changes.</b> Each tower is one city. A <b>green tower above the line</b> means night delivery makes money there every week. A <b>red tower below the line</b> means it loses money. Drag the sliders or press a button and watch the towers grow, shrink or flip. <br><br>Try this: press <b>Charge ₹25 everywhere</b>, then <b>Only the 2 biggest cities</b>, then <b>Best setup</b>.</div>', unsafe_allow_html=True)
    playground(); st.stop()

s = st.sidebar
s.markdown("### 🔎 Filters"); s.caption("Leave a filter empty to include everything")
for col, name in [('city', 'City'), ('band', 'Hour band'), ('week', 'Week starting'), ('grp', 'Experiment group')]:
    pick = s.multiselect(name, sorted(full[col].unique()))
    if pick: d = d[d[col].isin(pick)]

by = d.groupby('period').margin.agg(['mean', 'size'])
st.markdown("""<style>
.skybar{position:relative;overflow:hidden;border-radius:14px;padding:22px 30px;margin-bottom:8px;border:1px solid #2C3E6B;background:linear-gradient(120deg,#25356B 0%,#16213F 60%,#0E1730 100%)}
.skybar h1{margin:0;color:#fff;font-size:2rem;position:relative;z-index:2}
.skybar p{margin:4px 0 0;color:#C4D0EA;position:relative;z-index:2}
.sb-stars{position:absolute;inset:0;background-image:radial-gradient(1.5px 1.5px at 30px 40px,#fff,transparent),radial-gradient(1px 1px at 110px 80px,#cfd8ff,transparent),radial-gradient(1.5px 1.5px at 190px 25px,#fff,transparent),radial-gradient(1px 1px at 70px 95px,#9fb4ff,transparent);background-size:220px 110px;animation:sbtw 3s ease-in-out infinite alternate}
.sb-stars.two{background-position:90px 40px;animation-duration:4.4s;animation-delay:1s}
@keyframes sbtw{from{opacity:.25}to{opacity:1}}
.sb-moon{position:absolute;right:30px;top:10px;font-size:3.2rem;z-index:1;filter:drop-shadow(0 0 16px #cfd8ff)}
</style>
<div class="skybar"><div class="sb-stars"></div><div class="sb-stars two"></div><div class="sb-moon">🌙</div>
<h1>Zippto dashboard</h1><p>Orders, GMV, margin and the night delivery experiment</p></div>""", unsafe_allow_html=True)
night, day = (by['mean'].get(k, float('nan')) for k in ('night', 'day'))
st.caption(f"Cleaned, delivered orders in IST, 3 Aug to 22 Nov 2026. Margin per order: night ₹{night:,.2f}, day ₹{day:,.2f}. Use the filters on the left.")
if d.empty:
    st.warning("No orders match these filters. Clear one of them."); st.stop()

def kpi(g):
    a = g.agg(orders=('gmv', 'size'), gmv=('gmv', 'sum'), refunds=('refund', 'sum'), aov=('gmv', 'mean'),
              margin_per_order=('margin', 'mean'), on_time_pct=('on_time', 'mean'))
    a['on_time_pct'] *= 100
    a['repeat_pct'] = g.apply(lambda x: (x.customer_id.value_counts() >= 2).mean() * 100, include_groups=False)
    return a.round(2)

t = kpi(d.assign(a='a').groupby('a')).iloc[0]
for col, (l, v) in zip(st.columns(6), [("Orders", f"{t.orders:,.0f}"), ("GMV", f"₹{t.gmv/1e6:,.1f}M"), ("Avg order value", f"₹{t.aov:,.0f}"),
        ("Margin per order", f"₹{t.margin_per_order:,.2f}"), ("Repeat rate", f"{t.repeat_pct:.1f}%"), ("On-time", f"{t.on_time_pct:.1f}%")]):
    col.metric(l, v)

def style(fig, h=380):
    fig.update_layout(height=h,
                      margin=dict(l=10, r=10, t=80, b=60), title=dict(x=0, y=0.96), legend=dict(orientation="h", y=-0.18, x=0))
    return fig
COL = {'night': NIGHT, 'day': DAY}
t1, t2, t3, t4 = st.tabs(["📈 Trend", "💰 Unit economics", "🧪 Experiment", "🔍 Drill down"])

with t1:
    m = st.selectbox("Metric", ['orders', 'gmv', 'aov', 'margin_per_order', 'repeat_pct', 'on_time_pct'])
    w = kpi(d.groupby(['week', 'period']))[m].reset_index()
    st.plotly_chart(style(px.line(w, x='week', y=m, color='period', markers=True, color_discrete_map=COL)), width='stretch')
    cm = kpi(d.groupby(['city', 'period'])).margin_per_order.reset_index()
    st.plotly_chart(style(px.bar(cm, x='city', y='margin_per_order', color='period', barmode='group', color_discrete_map=COL, title="Margin per order by city (₹)")), width='stretch')

with t2:
    st.write("Where each rupee goes, per order. Night is hurt most by rider and store cost.")
    cols = st.columns(2)
    for cc, p in zip(cols, ['night', 'day']):
        x = d[d.period == p]
        if x.empty: cc.info(f"No {p} orders."); continue
        v = [x.net_rev.mean(), -x.rider.mean(), -x.packaging.mean(), -x.store_cost.mean()]
        f = go.Figure(go.Waterfall(x=["Net revenue", "Rider", "Packaging", "Night store", "Margin"], y=v + [0],
            measure=["relative"] * 4 + ["total"], text=[f"{a:,.0f}" for a in v] + [f"{sum(v):,.1f}"], textposition="outside", cliponaxis=False,
            increasing=dict(marker_color=GAIN), decreasing=dict(marker_color=LOSS), totals=dict(marker_color=COL[p])))
        f.update_layout(title=f"{p.title()} orders (₹ per order)", showlegend=False)
        cc.plotly_chart(style(f, 400), width='stretch')
    hb = d[d.is_night].groupby('hr').margin.mean().reset_index()
    if len(hb): st.plotly_chart(style(px.bar(hb, x='hr', y='margin', title="Night margin per order by hour (₹)", color_discrete_sequence=[NIGHT]), 300), width='stretch')

with t3:
    st.write("Free night delivery vs control, since launch (all users; filters not applied).")
    users = pd.read_csv(os.path.join(HERE, 'data/experiment_assignment.csv')).experiment_group.value_counts()
    n = full[full.since_launch & full.is_night].groupby(['week', 'grp']).size().unstack() / users
    lift = (100 * (n.free_delivery / n.control - 1)).round(1)
    tot = (n.sum() * 0 + full[full.since_launch & full.is_night].groupby('grp').size() / users)
    a, b, c = st.columns(3)
    a.metric("Night orders per user, free", f"{tot.free_delivery:.3f}"); b.metric("Control", f"{tot.control:.3f}")
    c.metric("Average lift", f"{100*(tot.free_delivery/tot.control-1):.1f}%")
    f = go.Figure(go.Bar(x=[str(i) for i in lift.index], y=lift.values, marker_color=[GAIN if v > 5 else MUTED for v in lift.values], text=lift.values, textposition="outside", cliponaxis=False))
    f.update_layout(title="Weekly lift from free delivery (%): the novelty fades", yaxis_title="% lift vs control")
    st.plotly_chart(style(f), width='stretch')
    st.caption("Lift starts near 37% and is about zero by week 8. Free delivery also costs ₹25 of fee on every night order.")

with t4:
    city = st.selectbox("City", ['All'] + sorted(d.city.unique()))
    if city == 'All': st.dataframe(kpi(d.groupby('city')), width='stretch')
    else:
        x = d[d.city == city]; store = st.selectbox("Store", ['All'] + sorted(x.store_id.unique()))
        if store == 'All': st.dataframe(kpi(x.groupby('store_id')), width='stretch')
        else:
            x = x[x.store_id == store]; st.dataframe(kpi(x.groupby('hr')), width='stretch')
            with st.expander("Order rows (first 500)"): st.dataframe(x.head(500))
st.caption("Margin = 22% × (GMV − discount) + delivery fee − rider − packaging − night store cost. Store cost is a city-week total spread over night orders, so filtered views show a pro rata share. Refunds are not deducted.")