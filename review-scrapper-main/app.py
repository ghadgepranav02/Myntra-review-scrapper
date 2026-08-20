import pandas as pd
import streamlit as st
from src.cloud_io import MongoIO
from src.constants import SESSION_PRODUCT_KEY
from src.scrapper.scrape import ScrapeReviews

st.set_page_config(
    "myntra-review-scrapper"

)

st.title("Myntra Review Scrapper")
if "data" not in st.session_state:
    st.session_state["data"] = False


def form_input():
    product = st.text_input("Search Products")
    st.session_state[SESSION_PRODUCT_KEY] = product
    no_of_products = st.number_input("No of products to search",
                                     step=1,
                                     min_value=1)

    if st.button("Scrape Reviews"):
        scrapper = ScrapeReviews(
            product_name=product,
            no_of_products=int(no_of_products)
        )

        scrapped_data = scrapper.get_review_data()
        if scrapped_data is not None:
            st.session_state["data"] = True
            mongoio = MongoIO()
            try:
                mongoio.store_reviews(product_name=product,
                                      reviews=scrapped_data)
                stored_msg = "Stored data into MongoDB."
            except Exception as e:
                # If DB write fails, the store_reviews may have saved a fallback CSV.
                stored_msg = f"Could not store to MongoDB: {e}. Saved locally for now."

            # signal the analysis page to load this product
            st.session_state[SESSION_PRODUCT_KEY] = product
            st.session_state['__analysis_df__'] = scrapped_data
            st.session_state['__load_analysis__'] = True
            st.success(stored_msg + " Go to Generate Analysis to view recommendations.")
            st.markdown("[Open Generate Analysis](/generate_analysis)")

        st.dataframe(scrapped_data)


if __name__ == "__main__":
    data = form_input()
