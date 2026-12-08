"""Public portfolio dashboard using a fixed warehouse export; no database required."""
from pathlib import Path
import base64
import gzip
import io
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title='Agmarknet Price Warehouse', page_icon='📊', layout='wide')
ROOT = Path(__file__).parent

@st.cache_data
def table(name):
    packed = (ROOT / 'data' / (name + '.csv.gz.b64')).read_text()
    return pd.read_csv(io.BytesIO(gzip.decompress(base64.b64decode(packed))))

st.title('Agmarknet Price Warehouse')
st.caption('Interactive portfolio demo • Warehouse snapshot exported 28 November 2026 • January 2025–October 2026')
st.info('This demo reads exported warehouse tables. It does not connect to a live PostgreSQL database or refresh automatically. The original pipeline and Power BI report are available in the repository.')
st.markdown('[View project and SQL pipeline](https://github.com/divyansh2204-bit/Data-Warehouse-and-Business-Intelligence-System)')
monthly = table('monthly')
monthly['month_start'] = pd.to_datetime(monthly['month_start'])
with st.sidebar:
    st.header('Explore prices')
    units = sorted(monthly.price_unit.unique())
    unit = st.selectbox('Price unit', units, index=units.index('Rs/quintal'))
    pool = monthly[monthly.price_unit.eq(unit)]
    commodities = sorted(pool.commodity_name.unique())
    commodity = st.selectbox('Commodity', commodities, index=commodities.index('Onion') if 'Onion' in commodities else 0)
    states = st.multiselect('States', sorted(pool.state.unique()))
    geo = pool[pool.state.isin(states)] if states else pool
    districts = st.multiselect('Districts', sorted(geo.district.unique()))
    months = sorted(monthly.month_start.dt.strftime('%Y-%m').unique())
    period = st.select_slider('Month range', options=months, value=(months[0], months[-1]))
    st.caption('Filters affect the price tabs. Overview and quality checks describe the entire exported warehouse.')
if unit != 'Rs/quintal':
    st.warning('Keep price units separate. Unverified units may differ between reports and should not be used for reliable price comparisons.')
x = pool[pool.commodity_name.eq(commodity)].copy()
if states:
    x = x[x.state.isin(states)]
if districts:
    x = x[x.district.isin(districts)]
x = x[x.month_start.dt.strftime('%Y-%m').between(*period)]
st.caption('Prices are unweighted averages of market reports, not transaction-weighted prices. No sales volumes or revenue are available. Monthly means are combined using their report counts.')
overview, trends, geography, variation, quality = st.tabs(['Overview', 'Commodity trends', 'Geographic comparison', 'Price variation', 'Data quality'])

def weighted(frame, keys):
    frame = frame.copy()
    frame['price_total'] = frame.avg_modal_price * frame.n_observations
    result = frame.groupby(keys, as_index=False).agg(price_total=('price_total','sum'), reports=('n_observations','sum'))
    result['average_price'] = result.price_total / result.reports
    return result

with overview:
    k = table('overview').iloc[0]
    cols = st.columns(4)
    for c, label, field in zip(cols, ['Price records', 'Markets', 'Commodities', 'Districts'], ['n_observations','n_reporting_markets','n_commodities','n_districts']):
        c.metric(label, f'{int(k[field]):,}')
    coverage = table('coverage')
    st.subheader('Reporting activity across the full warehouse')
    st.plotly_chart(px.bar(coverage, x='year_month', y='n_observations', labels={'year_month':'Month','n_observations':'Reports'}), width='stretch')
    st.caption('More reports indicate more recorded observations, not higher trading volume.')
    st.dataframe(coverage, hide_index=True)
with trends:
    st.subheader(f'{commodity}: monthly price trend')
    if x.empty:
        st.info('No reports match these filters.')
    else:
        trend = weighted(x, ['month_start'])
        st.plotly_chart(px.line(trend, x='month_start', y='average_price', markers=True, labels={'month_start':'Month','average_price':f'Average modal price ({unit})'}), width='stretch')
        st.dataframe(trend.drop(columns='price_total'), hide_index=True)
        st.caption('Changes may reflect a different mix of reporting markets or varieties as well as price movements.')
with geography:
    st.subheader(f'{commodity}: district comparison')
    if x.empty:
        st.info('No reports match these filters.')
    else:
        district = weighted(x, ['state','district']).sort_values('average_price')
        st.plotly_chart(px.bar(district, x='district', y='average_price', color='state', labels={'average_price':f'Average modal price ({unit})'}), width='stretch')
        st.dataframe(district.drop(columns='price_total'), hide_index=True)
        st.download_button('Download filtered monthly market data', x.to_csv(index=False), file_name='filtered_market_prices.csv', mime='text/csv')
with variation:
    st.subheader('Differences across market monthly averages')
    if x.empty:
        st.info('No reports match these filters.')
    else:
        dispersion = x.groupby('month_start').agg(markets=('market_id','nunique'), mean=('avg_modal_price','mean'), std=('avg_modal_price','std'), lowest=('avg_modal_price','min'), highest=('avg_modal_price','max')).reset_index()
        dispersion['cv_pct'] = dispersion['std'] / dispersion['mean'].replace(0, float('nan')) * 100
        st.plotly_chart(px.line(dispersion, x='month_start', y='cv_pct', markers=True, labels={'month_start':'Month','cv_pct':'Across-market coefficient of variation (%)'}), width='stretch')
        st.caption('Each market monthly mean receives equal weight here. This measures differences between markets, not daily return volatility. A single-market month has no dispersion estimate.')
        st.dataframe(dispersion, hide_index=True)
with quality:
    st.subheader('Quality checks from the full warehouse export')
    dq = table('quality')
    for col, status in zip(st.columns(3), ['pass','warn','fail']):
        col.metric(status.title(), int(dq.status.eq(status).sum()))
    st.caption('These are saved results from the original pipeline, not checks rerun by this app. Price filters do not affect this section.')
    st.dataframe(dq, hide_index=True)
    st.subheader('Quarantined records')
    st.dataframe(table('quarantine'), hide_index=True)
