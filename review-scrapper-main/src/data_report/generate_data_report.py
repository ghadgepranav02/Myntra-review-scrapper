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
        st.header('General Information')

        # Convert 'Over_All_Rating' and 'Price' columns to numeric
        self.data['Over_All_Rating'] = pd.to_numeric(self.data['Over_All_Rating'], errors='coerce')
        self.data['Price'] = pd.to_numeric(
            self.data['Price'].astype(str).str.replace(r'[^0-9.]', '', regex=True),
            errors='coerce')

        self.data["Rating"] = pd.to_numeric(self.data['Rating'], errors='coerce')

        if self.data.empty:
            st.warning('There are no review rows available for analysis.')
            return

        # Summary pie chart of average ratings by product
        product_ratings = self.data.groupby('Product Name', as_index=False)['Over_All_Rating'].mean().dropna()

        fig_pie = px.pie(product_ratings, values='Over_All_Rating', names='Product Name',
                         title='Average Ratings by Product')
        st.plotly_chart(fig_pie)

        # Bar chart comparing average prices of different products with different colors
        avg_prices = self.data.groupby('Product Name', as_index=False)['Price'].mean().dropna()
        fig_bar = px.bar(avg_prices, x='Product Name', y='Price', color='Product Name',
                         title='Average Price Comparison Between Products',
                         color_discrete_sequence=px.colors.qualitative.Bold)
        fig_bar.update_xaxes(title='Product Name')
        fig_bar.update_yaxes(title='Average Price')
        st.plotly_chart(fig_bar)

        # Show the three highest-scoring distinct products.
        self.display_recommendations(top_n=3)

    def display_product_sections(self):
        st.header('Product Sections')

        product_names = self.data['Product Name'].unique()
        columns = st.columns(len(product_names))

        for i, product_name in enumerate(product_names):
            product_data = self.data[self.data['Product Name'] == product_name]

            with columns[i]:
                st.subheader(f'{product_name}')

                # Display price in text or markdown with emojis
                avg_price = product_data['Price'].mean()
                st.markdown(f"💰 Average Price: ₹{avg_price:.2f}")

                # Display average rating
                avg_rating = product_data['Over_All_Rating'].mean()
                st.markdown(f"⭐ Average Rating: {avg_rating:.2f}")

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
                    st.markdown(f"[Buy on Myntra]({product_link})")

                # Display top positive comments with great ratings
                positive_reviews = product_data[product_data['Rating'] >= 4.5].nlargest(5, 'Rating')
                st.subheader('Positive Reviews')
                for index, row in positive_reviews.iterrows():
                    st.markdown(f"✨ Rating: {row['Rating']} - {row['Comment']}")

                # Display top negative comments with worst ratings
                negative_reviews = product_data[product_data['Rating'] <= 2].nsmallest(5, 'Rating')
                st.subheader('Negative Reviews')
                for index, row in negative_reviews.iterrows():
                    st.markdown(f"💢 Rating: {row['Rating']} - {row['Comment']}")

                # Display rating counts in different categories
                st.subheader('Rating Counts')
                rating_counts = product_data['Rating'].value_counts().sort_index(ascending=False)
                for rating, count in rating_counts.items():
                    st.write(f"🔹 Rating {rating} count: {count}")

    def display_recommendations(self, top_n:int=5):
        st.header('Recommended Products')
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

        cols = st.columns(len(agg)) if len(agg) > 0 else []
        for idx, row in agg.reset_index(drop=True).iterrows():
            if idx >= len(cols):
                break
            col = cols[idx]
            product_name = row['product_name']
            link = row[group_key] if group_key == 'Product Link' else None
            img = row['product_image']

            # normalize link
            if link and isinstance(link, str) and link.startswith('/'):
                link = 'https://www.myntra.com' + link

            with col:
                st.subheader(product_name)
                if img:
                    try:
                        st.image(img, width=200)
                    except Exception:
                        pass
                st.markdown(f"⭐ {row['avg_rating']:.2f} — {int(row['count_reviews'])} reviews")
                if not np.isnan(row['avg_price']):
                    st.markdown(f"💰 ₹{row['avg_price']:.2f}")
                if link:
                    st.markdown(f"[Buy on Myntra]({link})")
