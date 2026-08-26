import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

import os, sys
from src.exception import CustomException


class DashboardGenerator:
    def __init__(self, data):
        self.data = data.copy()
        required_columns = {
            'Product Name': 'Unknown product',
            'Over_All_Rating': 0,
            'Price': 0,
            'Rating': 0,
            'Comment': '',
            'Date': '',
        }
        for column, default in required_columns.items():
            if column not in self.data.columns:
                self.data[column] = default

    def compute_sentiment(self, text: str) -> float:
        # Simple lexicon-based sentiment scoring (lightweight)
        if not isinstance(text, str) or not text.strip():
            return 0.0
        text_l = text.lower()
        positive = ['good', 'great', 'excellent', 'best', 'love', 'comfortable', 'nice', 'original', 'amazing', 'perfect']
        negative = ['bad', 'worst', 'awful', 'disappointed', 'disappointing', 'cheap', 'fake', 'poor', 'terrible']
        p = sum(1 for w in positive if w in text_l)
        n = sum(1 for w in negative if w in text_l)
        # normalized score between -1 and 1
        if p + n == 0:
            return 0.0
        return (p - n) / (p + n)

    def display_general_info(self):
        # Convert 'Over_All_Rating' and 'Price' columns to numeric
        self.data['Over_All_Rating'] = pd.to_numeric(self.data['Over_All_Rating'], errors='coerce')
        self.data['Price'] = pd.to_numeric(
            self.data['Price'].astype(str).str.replace(r'[^0-9.]', '', regex=True),
            errors='coerce')

        self.data["Rating"] = pd.to_numeric(self.data['Rating'], errors='coerce')

        if self.data.empty:
            st.warning('There are no review rows available for analysis.')
            return

        product_count = self.data['Product Name'].nunique()
        average_rating = self.data['Rating'].mean()
        positive_share = (self.data['Rating'] >= 4).mean() * 100
        st.markdown('<div class="section-label">At a glance</div>', unsafe_allow_html=True)
        metric_columns = st.columns(4)
        metric_columns[0].metric('Products tracked', f'{product_count:,}')
        metric_columns[1].metric('Reviews analyzed', f'{len(self.data):,}')
        metric_columns[2].metric('Average rating', f'{average_rating:.1f} / 5' if pd.notna(average_rating) else 'N/A')
        metric_columns[3].metric('Positive reviews', f'{positive_share:.0f}%')

        product_ratings = self.data.groupby('Product Name', as_index=False)['Over_All_Rating'].mean().dropna()
        avg_prices = self.data.groupby('Product Name', as_index=False)['Price'].mean().dropna()
        chart_columns = st.columns(2)

        with chart_columns[0]:
            st.markdown('**Average rating by product**')
            if product_ratings.empty:
                st.info('Rating data is unavailable.')
            else:
                fig_rating = px.bar(product_ratings.sort_values('Over_All_Rating'), x='Over_All_Rating', y='Product Name',
                                    orientation='h', text='Over_All_Rating', color_discrete_sequence=['#78b7eb'])
                fig_rating.update_traces(texttemplate='%{text:.1f}', textposition='outside', cliponaxis=False)
                fig_rating.update_xaxes(range=[0, 5], title=None, gridcolor='#2a303b')
                fig_rating.update_yaxes(title=None, gridcolor='#2a303b')
                fig_rating.update_layout(height=max(300, 100 + len(product_ratings) * 58), margin=dict(l=0, r=35, t=15, b=10),
                                         paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)', font_color='#d7dde7')
                st.plotly_chart(fig_rating, use_container_width=True, config={'displayModeBar': False})

        with chart_columns[1]:
            st.markdown('**Average price by product**')
            if avg_prices.empty:
                st.info('Price data is unavailable.')
            else:
                fig_price = px.bar(avg_prices.sort_values('Price'), x='Price', y='Product Name', orientation='h',
                                   text='Price', color_discrete_sequence=['#e9a66f'])
                fig_price.update_traces(texttemplate='₹%{text:,.0f}', textposition='outside', cliponaxis=False)
                fig_price.update_xaxes(title=None, tickprefix='₹', gridcolor='#2a303b')
                fig_price.update_yaxes(title=None, gridcolor='#2a303b')
                fig_price.update_layout(height=max(300, 100 + len(avg_prices) * 58), margin=dict(l=0, r=55, t=15, b=10),
                                        paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)', font_color='#d7dde7')
                st.plotly_chart(fig_price, use_container_width=True, config={'displayModeBar': False})

        # Show the three highest-scoring distinct products.
        st.markdown('<div class="section-label">Recommended products</div>', unsafe_allow_html=True)
        self.display_recommendations(top_n=3)

    def display_product_sections(self):
        st.markdown('<div class="section-label">Review detail</div>', unsafe_allow_html=True)

        product_names = self.data['Product Name'].dropna().unique()
        tabs = st.tabs([str(name)[:32] for name in product_names])

        for i, product_name in enumerate(product_names):
            product_data = self.data[self.data['Product Name'] == product_name]

            with tabs[i]:
                st.caption(f'{len(product_data):,} reviews collected')

                # Display price in text or markdown with emojis
                avg_price = product_data['Price'].mean()
                avg_rating = product_data['Over_All_Rating'].mean()
                detail_columns = st.columns(2)
                detail_columns[0].metric('Average price', f'₹{avg_price:,.0f}' if pd.notna(avg_price) else 'N/A')
                detail_columns[1].metric('Average rating', f'{avg_rating:.1f} / 5' if pd.notna(avg_rating) else 'N/A')

                product_image = None
                if 'Product Image' in product_data.columns:
                    image_values = product_data['Product Image'].dropna().astype(str)
                    product_image = next((value for value in image_values if value.startswith('http')), None)
                if product_image:
                    st.image(product_image, width=260)
                else:
                    st.caption('Product image is unavailable for this collection.')

                # Provide buy link (first available product link)
                product_link = None
                if 'Product Link' in product_data.columns:
                    try:
                        product_link = product_data['Product Link'].dropna().iloc[0]
                    except Exception:
                        product_link = None

                if product_link:
                    if isinstance(product_link, str) and product_link.startswith('/'):
                        product_link = 'https://www.myntra.com' + product_link
                    st.link_button('View product on Myntra', product_link)

                # Display top positive comments with great ratings
                positive_reviews = product_data[product_data['Rating'] >= 4.5].nlargest(5, 'Rating')
                negative_reviews = product_data[product_data['Rating'] <= 2].nsmallest(5, 'Rating')
                review_columns = st.columns(2)
                with review_columns[0]:
                    st.markdown('**What customers liked**')
                    if positive_reviews.empty:
                        st.caption('No highly rated comments available.')
                    for _, row in positive_reviews.iterrows():
                        st.info(f"**{row['Rating']:.1f} / 5**  {row['Comment']}")
                with review_columns[1]:
                    st.markdown('**What customers disliked**')
                    if negative_reviews.empty:
                        st.caption('No low-rated comments available.')
                    for _, row in negative_reviews.iterrows():
                        st.warning(f"**{row['Rating']:.1f} / 5**  {row['Comment']}")

                # Display rating counts in different categories
                st.markdown('**Rating distribution**')
                rating_counts = product_data['Rating'].value_counts().sort_index(ascending=False)
                st.dataframe(rating_counts.rename('Reviews').rename_axis('Rating'), use_container_width=True)

    def display_recommendations(self, top_n:int=5):
        # Prefer grouping by Product Link if available to ensure unique products
        df = self.data.copy()
        if 'Product Image' not in df.columns:
            df['Product Image'] = None
        # Normalize product link values
        if 'Product Link' in df.columns:
            df['Product Link'] = df['Product Link'].fillna('').astype(str).apply(
                lambda x: x if x.startswith('http') else (
                    ('https://www.myntra.com' + x) if x.startswith('/') else x
                )
            )
            group_key = 'Product Link'
        else:
            # fallback: normalize product name
            df['Product Name'] = df['Product Name'].astype(str).apply(lambda x: x.strip())
            group_key = 'Product Name'

        # compute sentiment and recency on the fly
        try:
            from dateutil import parser as dateparser
        except Exception:
            dateparser = None

        def compute_extra(r):
            # sentiment
            s = 0.0
            try:
                s = self.compute_sentiment(r.get('Comment', ''))
            except Exception:
                s = 0.0
            # recency weight
            w = 1.0
            if dateparser is not None:
                try:
                    date_value = r.get('Date')
                    d = dateparser.parse(str(date_value))
                    import datetime
                    if d.tzinfo is not None:
                        d = d.replace(tzinfo=None)
                    days = max(0, (datetime.datetime.now() - d).days)
                    w = 1.0 / (1.0 + days / 365.0)
                except Exception:
                    w = 1.0
            return pd.Series({'sentiment': s, 'recency_w': w})

        extras = df.apply(lambda row: compute_extra(row), axis=1)
        df = pd.concat([df.reset_index(drop=True), extras.reset_index(drop=True)], axis=1)

        agg = df.groupby(group_key, dropna=False).agg(
            product_name=('Product Name', 'first'),
            avg_rating=('Over_All_Rating', 'mean'),
            avg_price=('Price', 'mean'),
            count_reviews=('Rating', 'count'),
            avg_sentiment=('sentiment', 'mean'),
            avg_recency=('recency_w', 'mean'),
            product_image=('Product Image', lambda x: next((v for v in x if v and isinstance(v, str)), None))
        ).reset_index()

        import numpy as np
        # incorporate sentiment and recency: score = avg_rating * log(1+count) * (1 + avg_sentiment) * avg_recency
        agg['avg_sentiment'] = agg['avg_sentiment'].fillna(0)
        agg['avg_recency'] = agg['avg_recency'].fillna(1)
        agg['score'] = agg['avg_rating'] * np.log1p(agg['count_reviews']) * (1 + agg['avg_sentiment']) * agg['avg_recency']

        agg = agg.sort_values('score', ascending=False).head(top_n)

        if agg.empty:
            st.info('No products were available for recommendations.')
            return

        cols = st.columns(min(len(agg), 3)) if len(agg) > 0 else []
        for idx, row in agg.reset_index(drop=True).iterrows():
            if idx >= len(cols):
                break
            col = cols[idx]
            product_name = row['product_name']
            link = row[group_key] if group_key == 'Product Link' else None
            img = row['product_image']

            # normalize link
            if link and isinstance(link, str) and not link.startswith('http'):
                link = 'https://www.myntra.com/' + link.lstrip('/')

            with col:
                st.markdown(f'**{product_name}**')
                if img:
                    try:
                        st.image(img, use_container_width=True)
                    except Exception:
                        pass
                st.caption(f"{row['avg_rating']:.1f} / 5  |  {int(row['count_reviews']):,} reviews")
                if not np.isnan(row['avg_price']):
                    st.markdown(f"**₹{row['avg_price']:,.0f}** average price")
                if link:
                    st.link_button('View on Myntra', link)
