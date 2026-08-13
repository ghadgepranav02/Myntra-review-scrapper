import pandas as pd
import streamlit as st
import os
from src.cloud_io import MongoIO
from src.constants import SESSION_PRODUCT_KEY
from src.utils import fetch_product_names_from_cloud
from src.data_report.generate_data_report import DashboardGenerator

mongo_con = MongoIO()


def create_analysis_page(review_data: pd.DataFrame):
    if review_data is not None:

        st.dataframe(review_data)
        if st.button("Generate Analysis"):
            dashboard = DashboardGenerator(review_data)

            # Display general information
            dashboard.display_general_info()

            # Display product-specific sections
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
                    if st.button('Load Analysis'):
                        # set session and signal load
                        st.session_state[SESSION_PRODUCT_KEY] = choice
                        st.session_state['__load_analysis__'] = True
            except Exception as e:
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
                    except Exception as _:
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

    # After sidebar actions, if there is a product selected or load requested, render main analysis
    try:
        if ('__load_analysis__' in st.session_state and st.session_state.pop('__load_analysis__')) or ('data' in st.session_state and st.session_state.data):
            prod_key = st.session_state.get(SESSION_PRODUCT_KEY)
            data = None
            if prod_key == '__local__' and '__local_df__' in st.session_state:
                data = st.session_state.get('__local_df__')
            elif prod_key:
                data = mongo_con.get_reviews(product_name=prod_key)
                # apply price filter if numeric
                try:
                    pmin = st.session_state.get('analysis_price_min', 0)
                    pmax = st.session_state.get('analysis_price_max', 100000)
                    # convert Price column to numeric if present
                    if isinstance(data, pd.DataFrame) and 'Price' in data.columns:
                        data['Price'] = pd.to_numeric(data['Price'].astype(str).str.replace('₹','').str.replace(',',''), errors='coerce')
                        data = data[(data['Price'] >= pmin) & (data['Price'] <= pmax)]
                except Exception:
                    pass
                create_analysis_page(data)
    except Exception as e:
        st.error('Failed to load analysis: ' + str(e))
except AttributeError:
    product_name = None
    st.markdown(""" # No Data Available for analysis.""")

