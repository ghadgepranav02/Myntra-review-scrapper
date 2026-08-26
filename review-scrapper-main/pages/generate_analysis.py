import pandas as pd
import streamlit as st
import os
from src.cloud_io import MongoIO
from src.constants import SESSION_PRODUCT_KEY
from src.utils import fetch_product_names_from_cloud
from src.data_report.generate_data_report import DashboardGenerator

mongo_con = MongoIO()


def create_analysis_page(review_data: pd.DataFrame):
    if not isinstance(review_data, pd.DataFrame) or review_data.empty:
        st.info("No review data is available for this product.")
        return

    st.markdown("""
    <style>
    .analysis-kicker { color: #9aa4b2; font-size: .78rem; font-weight: 700; letter-spacing: .12em; text-transform: uppercase; margin-bottom: .35rem; }
    .analysis-title { color: #f4f7fb; font-size: 2.15rem; font-weight: 750; line-height: 1.1; margin: 0; }
    .analysis-subtitle { color: #9aa4b2; margin: .55rem 0 1.5rem; }
    [data-testid="stMetric"] { background: #171b23; border: 1px solid #2a303b; border-radius: 10px; padding: 1rem 1.1rem; }
    [data-testid="stMetricLabel"] { color: #9aa4b2; }
    [data-testid="stMetricValue"] { color: #f4f7fb; }
    div[data-testid="stExpander"] { border: 1px solid #2a303b; border-radius: 10px; }
    .section-label { color: #f4f7fb; font-size: 1.25rem; font-weight: 700; margin: 1.8rem 0 .8rem; }
    </style>
    <div class="analysis-kicker">Myntra review intelligence</div>
    <h1 class="analysis-title">Product analysis</h1>
    <p class="analysis-subtitle">A concise view of customer sentiment, pricing, and review patterns.</p>
    """, unsafe_allow_html=True)

    with st.expander(f"View source reviews ({len(review_data):,} rows)"):
        st.dataframe(review_data, use_container_width=True, height=280, hide_index=True)

    st.session_state["__analysis_requested__"] = True
    dashboard = DashboardGenerator(review_data)
    dashboard.display_general_info()
    dashboard.display_product_sections()


try:
    # If session has a selected product use it; otherwise allow the user
    # to pick from available product collections in the DB.
    # Sidebar: selector only. Main area: render analysis.
    with st.sidebar:
        st.markdown("""
        Select a product collection from the database to generate analysis.
        """)
        try:
            collections = mongo_con.list_collections()
            # show readable names (replace underscores)
            readable = [c.replace('_', ' ') for c in collections]
            choice = st.selectbox('Available products', ['--select--'] + readable)
            if choice and choice != '--select--':
                st.session_state[SESSION_PRODUCT_KEY] = choice.replace(' ', '_')
                st.session_state['__load_analysis__'] = True
        except Exception:
            # If DB listing failed, offer local upload or use project data.csv
            st.markdown("Could not list collections from DB — working offline.")
            use_local = st.radio('Load data from', ['data.csv in project', 'Upload CSV file'], index=0)
            local_df = None
            if use_local == 'data.csv in project':
                try:
                    import pandas as _pd
                    p = 'data.csv'
                    if os.path.exists(p):
                        local_df = _pd.read_csv(p)
                        st.markdown('Loaded `data.csv`')
                    else:
                        st.markdown('`data.csv` not found in project root.')
                except Exception:
                    st.markdown('Failed to load local data.csv')
            else:
                uploaded = st.file_uploader('Upload reviews CSV', type=['csv'])
                if uploaded is not None:
                    import pandas as _pd
                    try:
                        local_df = _pd.read_csv(uploaded)
                        st.markdown('Uploaded CSV loaded')
                    except Exception:
                        st.markdown('Failed to parse uploaded CSV')

            if local_df is not None:
                if st.button('Load local data for analysis'):
                    st.session_state['__load_analysis__'] = True
                    st.session_state[SESSION_PRODUCT_KEY] = '__local__'
                    # stash the dataframe in session so the later loader can pick it up
                    st.session_state['__local_df__'] = local_df
            # Add recommendation controls: price range and top-N
            st.markdown('---')
            st.header('Recommendation Filters')
            top_n = st.slider('Top N recommendations', min_value=1, max_value=10, value=5)
            st.session_state['analysis_top_n'] = top_n
            price_min = st.number_input('Min Price (₹)', value=0)
            price_max = st.number_input('Max Price (₹)', value=100000)
            st.session_state['analysis_price_min'] = price_min
            st.session_state['analysis_price_max'] = price_max
        except Exception as e:
            st.markdown("Could not list collections: " + str(e))

    # Cache the selected data in session state so Streamlit reruns do not lose it.
    try:
        load_requested = st.session_state.pop('__load_analysis__', False)
        if load_requested:
            prod_key = st.session_state.get(SESSION_PRODUCT_KEY)
            if prod_key == '__local__':
                data = st.session_state.get('__local_df__')
            elif prod_key:
                data = mongo_con.get_reviews(product_name=prod_key)
            else:
                data = None

            # Keep analysis usable when MongoDB DNS/network access is unavailable.
            if not isinstance(data, pd.DataFrame) or data.empty:
                local_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data.csv')
                if os.path.exists(local_path):
                    data = pd.read_csv(local_path)
                    st.warning('MongoDB data was unavailable, so the local scraped data.csv is being analyzed.')

            if isinstance(data, pd.DataFrame) and 'Price' in data.columns:
                price = pd.to_numeric(
                    data['Price'].astype(str).str.replace(r'[^0-9.]', '', regex=True),
                    errors='coerce'
                )
                pmin = st.session_state.get('analysis_price_min', 0)
                pmax = st.session_state.get('analysis_price_max', 100000)
                data = data.assign(Price=price)
                data = data[(data['Price'] >= pmin) & (data['Price'] <= pmax)]

            st.session_state['__analysis_df__'] = data

        data = st.session_state.get('__analysis_df__')
        if isinstance(data, pd.DataFrame):
            create_analysis_page(data)
    except Exception as e:
        st.error('Failed to load analysis: ' + str(e))
except AttributeError:
    product_name = None
    st.markdown(""" # No Data Available for analysis.""")

