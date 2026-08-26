# Myntra Review Scraper Project

## Project Detail/Summary

This project is a Myntra review scraper that allows users to extract and analyze customer reviews from the Myntra website. The scraper collects valuable information, such as product ratings, reviews, and user feedback, providing insights into customer sentiments and preferences.

## How to Setup Locally

To set up the project locally, follow these steps:

1. Clone the repository:
   ```bash
   git clone https://github.com/ghadgepranav02/Myntra-review-scrapper.git
   cd Myntra-review-scrapper/review-scrapper-main
   ```

2. Create a new conda environment and activate it
```bash
conda create -p ./env python=3.10 -y
#to activate the environment
conda activate ./env 
#or 
source activate ./env
```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Replace the environment variable in `.env` file
    Add the MongoDB environment variable in the `.env` file

4. Run the Streamlit application:
   ```bash
   streamlit run app.py
   ```

5. Access the application in your web browser at [http://localhost:8501](http://localhost:8501).

## Dependencies

The project relies on the following dependencies:

- Streamlit: A Python library for creating interactive web applications with ease.
- PyMongo: The official Python driver used to connect to MongoDB.
- Selenium: Used to load Myntra pages and collect dynamically loaded reviews.
- BeautifulSoup: Used to parse the loaded HTML.
- Pandas: Used to process review data and CSV files.
- Plotly: Used to render interactive charts.

## MongoDB Connection

The project utilizes MongoDB as the backend database for storing scraped data. PyMongo is used to connect directly to MongoDB, while local CSV files provide a fallback when the database or network is unavailable.

Feel free to explore the codebase and customize the scraper to suit your specific requirements. If you encounter any issues or have suggestions for improvement, please open an issue on the GitHub repository.

Happy scraping! 🕵️‍♂️🚀