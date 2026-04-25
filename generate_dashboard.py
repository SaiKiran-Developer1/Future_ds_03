import pandas as pd
import numpy as np
import json
from datetime import datetime, timedelta
import random

# ── 1. Synthetic Data Generation ──────────────────────────────────────────────
np.random.seed(42)
random.seed(42)

channels = ["Organic Search", "Paid Social", "Email", "Referral", "Direct", "Paid Search"]
months   = pd.date_range("2024-01-01", periods=12, freq="MS").strftime("%b %Y").tolist()

# Funnel stage multipliers per channel (realistic drop-off rates)
channel_params = {
    "Organic Search": dict(ctr=0.045, lead=0.28, opp=0.42, close=0.35),
    "Paid Social":    dict(ctr=0.030, lead=0.18, opp=0.35, close=0.28),
    "Email":          dict(ctr=0.120, lead=0.40, opp=0.55, close=0.45),
    "Referral":       dict(ctr=0.080, lead=0.50, opp=0.60, close=0.50),
    "Direct":         dict(ctr=0.060, lead=0.35, opp=0.48, close=0.40),
    "Paid Search":    dict(ctr=0.055, lead=0.25, opp=0.40, close=0.32),
}

records = []
for month in months:
    for ch in channels:
        p = channel_params[ch]
        impressions = int(np.random.normal(50000, 8000))
        spend       = round(np.random.uniform(3000, 15000), 2)
        clicks      = int(impressions * p["ctr"] * np.random.uniform(0.9, 1.1))
        leads       = int(clicks * p["lead"] * np.random.uniform(0.85, 1.15))
        opps        = int(leads * p["opp"]  * np.random.uniform(0.85, 1.15))
        customers   = int(opps  * p["close"]* np.random.uniform(0.85, 1.15))
        revenue     = round(customers * np.random.uniform(180, 350), 2)
        records.append(dict(Month=month, Channel=ch, Impressions=impressions,
                            Clicks=clicks, Leads=leads, Opportunities=opps,
                            Customers=customers, Spend=spend, Revenue=revenue))

df = pd.DataFrame(records)

# ── 2. Aggregated metrics ──────────────────────────────────────────────────────
agg = df.groupby("Channel").agg(
    Impressions=("Impressions","sum"), Clicks=("Clicks","sum"),
    Leads=("Leads","sum"), Opportunities=("Opportunities","sum"),
    Customers=("Customers","sum"), Spend=("Spend","sum"), Revenue=("Revenue","sum")
).reset_index()

agg["CTR"]          = (agg["Clicks"]        / agg["Impressions"] * 100).round(2)
agg["Click_Lead"]   = (agg["Leads"]         / agg["Clicks"]      * 100).round(2)
agg["Lead_Opp"]     = (agg["Opportunities"] / agg["Leads"]       * 100).round(2)
agg["Opp_Close"]    = (agg["Customers"]     / agg["Opportunities"]* 100).round(2)
agg["Overall_Conv"] = (agg["Customers"]     / agg["Impressions"] * 100).round(4)
agg["ROAS"]         = (agg["Revenue"]       / agg["Spend"]).round(2)
agg["CPA"]          = (agg["Spend"]         / agg["Customers"]).round(2)

# Overall funnel
total = agg[["Impressions","Clicks","Leads","Opportunities","Customers"]].sum()

# Monthly trend
monthly = df.groupby("Month").agg(
    Customers=("Customers","sum"), Revenue=("Revenue","sum"), Leads=("Leads","sum")
).reset_index()
# Preserve month order
month_order = months
monthly["sort_key"] = monthly["Month"].apply(lambda x: month_order.index(x))
monthly = monthly.sort_values("sort_key").drop("sort_key", axis=1)

# ── 3. Build HTML Dashboard ───────────────────────────────────────────────────
# Serialize data for JS
agg_js     = agg.to_dict(orient="list")
monthly_js = monthly.to_dict(orient="list")
total_js   = total.to_dict()

# Key insights
best_roas    = agg.loc[agg["ROAS"].idxmax(), "Channel"]
lowest_cpa   = agg.loc[agg["CPA"].idxmin(),  "Channel"]
biggest_drop = "Click → Lead"   # generally highest % drop universally
best_conv    = agg.loc[agg["Overall_Conv"].idxmax(), "Channel"]

html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Marketing Funnel & Conversion Performance Dashboard</title>
<script src="https://cdn.plot.ly/plotly-2.32.0.min.js"></script>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;600;700;800&display=swap" rel="stylesheet">
<style>
*{{margin:0;padding:0;box-sizing:border-box}}
body{{font-family:'Inter',sans-serif;background:#0d1117;color:#e6edf3;min-height:100vh}}
header{{background:linear-gradient(135deg,#1a1f2e 0%,#161b2e 100%);border-bottom:1px solid #30363d;padding:28px 40px}}
header h1{{font-size:1.9rem;font-weight:800;background:linear-gradient(90deg,#58a6ff,#bc8cff);-webkit-background-clip:text;-webkit-text-fill-color:transparent}}
header p{{color:#8b949e;margin-top:6px;font-size:.95rem}}
.container{{max-width:1400px;margin:0 auto;padding:32px 40px}}
.kpi-grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:18px;margin-bottom:36px}}
.kpi-card{{background:#161b27;border:1px solid #21262d;border-radius:14px;padding:22px;transition:transform .2s,border-color .2s}}
.kpi-card:hover{{transform:translateY(-3px);border-color:#58a6ff}}
.kpi-card .label{{font-size:.78rem;text-transform:uppercase;letter-spacing:.08em;color:#8b949e;margin-bottom:8px}}
.kpi-card .value{{font-size:2rem;font-weight:800;background:linear-gradient(135deg,#58a6ff,#bc8cff);-webkit-background-clip:text;-webkit-text-fill-color:transparent}}
.kpi-card .sub{{font-size:.8rem;color:#8b949e;margin-top:4px}}
.section-title{{font-size:1.1rem;font-weight:700;color:#e6edf3;margin-bottom:16px;padding-bottom:8px;border-bottom:1px solid #21262d}}
.chart-grid{{display:grid;grid-template-columns:1fr 1fr;gap:24px;margin-bottom:36px}}
.chart-card{{background:#161b27;border:1px solid #21262d;border-radius:14px;padding:24px}}
.chart-card.full{{grid-column:1/-1}}
.insights-grid{{display:grid;grid-template-columns:1fr 1fr;gap:24px;margin-bottom:36px}}
.insight-card{{background:#161b27;border:1px solid #21262d;border-radius:14px;padding:24px}}
.insight-card h3{{font-size:1rem;font-weight:700;color:#58a6ff;margin-bottom:14px}}
.insight-item{{display:flex;align-items:flex-start;gap:12px;margin-bottom:12px;padding:10px;background:#0d1117;border-radius:8px;border-left:3px solid #58a6ff}}
.insight-item.warn{{border-left-color:#f85149}}
.insight-item.success{{border-left-color:#3fb950}}
.insight-icon{{font-size:1.2rem}}
.insight-text{{font-size:.85rem;color:#c9d1d9;line-height:1.5}}
.insight-text strong{{color:#e6edf3}}
.table-wrap{{overflow-x:auto}}
table{{width:100%;border-collapse:collapse;font-size:.85rem}}
th{{background:#0d1117;color:#8b949e;font-weight:600;text-transform:uppercase;font-size:.72rem;letter-spacing:.06em;padding:10px 14px;text-align:left;border-bottom:1px solid #21262d}}
td{{padding:10px 14px;border-bottom:1px solid #161b27;color:#c9d1d9}}
tr:hover td{{background:#1c2333}}
.badge{{display:inline-block;padding:2px 8px;border-radius:20px;font-size:.72rem;font-weight:600}}
.badge.green{{background:#1a3a22;color:#3fb950}}
.badge.red{{background:#3a1a1a;color:#f85149}}
.badge.blue{{background:#1a2a3a;color:#58a6ff}}
footer{{text-align:center;padding:24px;color:#8b949e;font-size:.82rem;border-top:1px solid #21262d;margin-top:24px}}
</style>
</head>
<body>
<header>
  <h1>📊 Marketing Funnel & Conversion Performance Dashboard</h1>
  <p>Full-year analysis across 6 channels · Jan 2024 – Dec 2024</p>
</header>
<div class="container">

  <!-- KPI CARDS -->
  <div class="kpi-grid">
    <div class="kpi-card"><div class="label">Total Impressions</div><div class="value">{int(total_js['Impressions']):,}</div><div class="sub">All Channels · 2024</div></div>
    <div class="kpi-card"><div class="label">Total Clicks</div><div class="value">{int(total_js['Clicks']):,}</div><div class="sub">Overall CTR {total_js['Clicks']/total_js['Impressions']*100:.2f}%</div></div>
    <div class="kpi-card"><div class="label">Total Leads</div><div class="value">{int(total_js['Leads']):,}</div><div class="sub">Click→Lead {total_js['Leads']/total_js['Clicks']*100:.1f}%</div></div>
    <div class="kpi-card"><div class="label">Opportunities</div><div class="value">{int(total_js['Opportunities']):,}</div><div class="sub">Lead→Opp {total_js['Opportunities']/total_js['Leads']*100:.1f}%</div></div>
    <div class="kpi-card"><div class="label">Customers Won</div><div class="value">{int(total_js['Customers']):,}</div><div class="sub">Opp→Close {total_js['Customers']/total_js['Opportunities']*100:.1f}%</div></div>
    <div class="kpi-card"><div class="label">Best ROAS Channel</div><div class="value" style="font-size:1.1rem;padding-top:4px">{best_roas}</div><div class="sub">Highest return on ad spend</div></div>
  </div>

  <!-- CHARTS ROW 1 -->
  <div class="chart-grid">
    <div class="chart-card full">
      <div class="section-title">Overall Marketing Funnel – Stage-by-Stage Drop-off</div>
      <div id="funnelChart" style="height:380px"></div>
    </div>
    <div class="chart-card">
      <div class="section-title">Conversion Rate by Channel</div>
      <div id="convChart" style="height:360px"></div>
    </div>
    <div class="chart-card">
      <div class="section-title">ROAS vs CPA by Channel</div>
      <div id="roasChart" style="height:360px"></div>
    </div>
  </div>

  <!-- CHARTS ROW 2 -->
  <div class="chart-grid">
    <div class="chart-card">
      <div class="section-title">Monthly Customers Won Trend</div>
      <div id="trendChart" style="height:320px"></div>
    </div>
    <div class="chart-card">
      <div class="section-title">Monthly Revenue Trend</div>
      <div id="revenueChart" style="height:320px"></div>
    </div>
    <div class="chart-card full">
      <div class="section-title">Funnel Stage Conversion Rates by Channel (%)</div>
      <div id="stageBar" style="height:360px"></div>
    </div>
  </div>

  <!-- INSIGHTS & RECOMMENDATIONS -->
  <div class="insights-grid">
    <div class="insight-card">
      <h3>🔍 Key Drop-off Insights</h3>
      <div class="insight-item warn">
        <span class="insight-icon">⚠️</span>
        <div class="insight-text"><strong>Biggest Drop: Click → Lead ({total_js['Leads']/total_js['Clicks']*100:.1f}%)</strong><br>More than half of clicks never convert into leads. Landing page optimization and offer clarity are critical here.</div>
      </div>
      <div class="insight-item warn">
        <span class="insight-icon">📉</span>
        <div class="insight-text"><strong>Paid Social has the lowest CTR</strong><br>Creative fatigue or audience mismatch may be causing low engagement rates on Paid Social campaigns.</div>
      </div>
      <div class="insight-item">
        <span class="insight-icon">🔎</span>
        <div class="insight-text"><strong>Lead → Opportunity drop varies widely</strong><br>Channels like Referral and Email convert leads to opportunities far more efficiently than Paid channels.</div>
      </div>
    </div>
    <div class="insight-card">
      <h3>✅ Actionable Recommendations</h3>
      <div class="insight-item success">
        <span class="insight-icon">🚀</span>
        <div class="insight-text"><strong>Scale Referral & Email channels</strong><br>{best_roas} delivers the best ROAS. Invest more budget here and build referral programs to amplify organic growth.</div>
      </div>
      <div class="insight-item success">
        <span class="insight-icon">🎯</span>
        <div class="insight-text"><strong>Optimize landing pages for Paid Social</strong><br>A/B test ad creatives and improve post-click experiences to lift the Click→Lead rate by even 5–10%.</div>
      </div>
      <div class="insight-item success">
        <span class="insight-icon">📧</span>
        <div class="insight-text"><strong>Nurture leads more aggressively</strong><br>Implement automated email sequences and retargeting to push more leads into the Opportunity stage.</div>
      </div>
      <div class="insight-item success">
        <span class="insight-icon">💰</span>
        <div class="insight-text"><strong>Cut CPA on underperforming channels</strong><br>Audit campaigns with high CPA. Reallocate spend toward {lowest_cpa} which has the lowest cost-per-acquisition.</div>
      </div>
    </div>
  </div>

  <!-- DATA TABLE -->
  <div class="chart-card" style="margin-bottom:36px">
    <div class="section-title">Channel Performance Summary Table</div>
    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Channel</th><th>Impressions</th><th>Clicks</th><th>Leads</th>
            <th>Opportunities</th><th>Customers</th><th>CTR %</th>
            <th>Overall Conv %</th><th>ROAS</th><th>CPA ($)</th>
          </tr>
        </thead>
        <tbody id="tableBody"></tbody>
      </table>
    </div>
  </div>

</div>
<footer>Marketing Funnel & Conversion Performance Analysis · Generated {datetime.now().strftime("%B %d, %Y")}</footer>

<script>
const agg = {json.dumps(agg_js)};
const monthly = {json.dumps(monthly_js)};
const plotCfg = {{responsive:true, displayModeBar:false}};
const getDark = () => ({{paper_bgcolor:'rgba(0,0,0,0)', plot_bgcolor:'rgba(0,0,0,0)',
  font:{{family:'Inter',color:'#8b949e'}},
  xaxis:{{gridcolor:'#21262d',zerolinecolor:'#21262d'}},
  yaxis:{{gridcolor:'#21262d',zerolinecolor:'#21262d'}},
  margin:{{t:20,r:20,l:60,b:60}}}});

// 1. Funnel
const stages = ['Impressions','Clicks','Leads','Opportunities','Customers'];
const totals  = stages.map(s=>agg[s].reduce((a,b)=>a+b,0));
Plotly.newPlot('funnelChart',[{{
  type:'funnel', y:stages, x:totals, textinfo:'value+percent initial',
  marker:{{color:['#58a6ff','#bc8cff','#3fb950','#f0883e','#f85149']}},
  textfont:{{color:'#e6edf3'}}
}}],{{...getDark(),margin:{{t:20,r:20,l:140,b:20}}}},plotCfg);

// 2. Conv Rate bar
Plotly.newPlot('convChart',[{{
  type:'bar', x:agg.Channel, y:agg.Overall_Conv,
  marker:{{color:'#58a6ff',opacity:0.85}},
  text:agg.Overall_Conv.map(v=>v.toFixed(4)+'%'), textposition:'outside',
  textfont:{{color:'#8b949e',size:11}}
}}],{{...getDark(),yaxis:{{...getDark().yaxis,title:'Overall Conv %'}}}},plotCfg);

// 3. ROAS scatter
Plotly.newPlot('roasChart',[{{
  type:'scatter', mode:'markers+text', x:agg.CPA, y:agg.ROAS,
  text:agg.Channel, textposition:'top center',
  marker:{{size:16,color:agg.ROAS,colorscale:'Viridis',showscale:true,
    colorbar:{{title:'ROAS',tickfont:{{color:'#8b949e'}}}}}},
  textfont:{{color:'#e6edf3',size:10}}
}}],{{...getDark(),xaxis:{{...getDark().xaxis,title:'CPA ($)'}},yaxis:{{...getDark().yaxis,title:'ROAS'}}}},plotCfg);

// 4. Monthly Customers
Plotly.newPlot('trendChart',[{{
  type:'scatter', mode:'lines+markers', x:monthly.Month, y:monthly.Customers,
  line:{{color:'#3fb950',width:3}}, marker:{{size:7,color:'#3fb950'}},
  fill:'tozeroy', fillcolor:'rgba(63,185,80,0.1)'
}}],{{...getDark(),xaxis:{{...getDark().xaxis,tickangle:-45}},yaxis:{{...getDark().yaxis,title:'Customers'}}}},plotCfg);

// 5. Monthly Revenue
Plotly.newPlot('revenueChart',[{{
  type:'scatter', mode:'lines+markers', x:monthly.Month, y:monthly.Revenue,
  line:{{color:'#bc8cff',width:3}}, marker:{{size:7,color:'#bc8cff'}},
  fill:'tozeroy', fillcolor:'rgba(188,140,255,0.1)'
}}],{{...getDark(),xaxis:{{...getDark().xaxis,tickangle:-45}},yaxis:{{...getDark().yaxis,title:'Revenue ($)'}}}},plotCfg);

// 6. Stage bars grouped
const stageKeys  = ['CTR','Click_Lead','Lead_Opp','Opp_Close'];
const stageNames = ['CTR (Imp→Click)','Click→Lead','Lead→Opportunity','Opp→Close'];
const colors     = ['#58a6ff','#bc8cff','#3fb950','#f0883e'];
const stageTraces = stageKeys.map((k,i)=>{{
  return {{type:'bar', name:stageNames[i], x:agg.Channel, y:agg[k],
    marker:{{color:colors[i]}}, text:agg[k].map(v=>v.toFixed(1)+'%'),
    textposition:'outside', textfont:{{color:'#8b949e',size:10}}}};
}});
Plotly.newPlot('stageBar', stageTraces,
  {{...getDark(), barmode:'group', yaxis:{{...getDark().yaxis,title:'Conversion Rate (%)'}},
    legend:{{font:{{color:'#8b949e'}}}}}}, plotCfg);

// 7. Table
const tbody = document.getElementById('tableBody');
agg.Channel.forEach((ch,i)=>{{
  const roas = agg.ROAS[i];
  const badge = roas>=4?'green':roas>=2.5?'blue':'red';
  tbody.innerHTML += `<tr>
    <td><strong>${{ch}}</strong></td>
    <td>${{agg.Impressions[i].toLocaleString()}}</td>
    <td>${{agg.Clicks[i].toLocaleString()}}</td>
    <td>${{agg.Leads[i].toLocaleString()}}</td>
    <td>${{agg.Opportunities[i].toLocaleString()}}</td>
    <td>${{agg.Customers[i].toLocaleString()}}</td>
    <td>${{agg.CTR[i]}}%</td>
    <td>${{agg.Overall_Conv[i]}}%</td>
    <td><span class="badge ${{badge}}">${{roas}}x</span></td>
    <td>$${{agg.CPA[i].toFixed(0)}}</td>
  </tr>`;
}});
</script>
</body>
</html>"""

out_path = r"c:\Users\saiba\OneDrive\Desktop\Power BI\Project 3\Funnel_Performance_Dashboard.html"
with open(out_path, "w", encoding="utf-8") as f:
    f.write(html)

print(f"Dashboard saved to: {out_path}")
print(f"   Channels   : {len(channels)}")
print(f"   Months     : {len(months)}")
print(f"   Total rows : {len(df)}")
print(f"   Best ROAS  : {best_roas}")
print(f"   Lowest CPA : {lowest_cpa}")

csv_path = r"c:\Users\saiba\OneDrive\Desktop\Power BI\Project 3\marketing_funnel_data.csv"
df.to_csv(csv_path, index=False)
print(f"Data saved to CSV at: {csv_path}")
