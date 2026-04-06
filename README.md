# 💻 Laptop Price & News Monitor

An interactive Python dashboard built with Streamlit that compares laptop prices, tracks price changes over time, and displays live news headlines.
<br>

##### Link: https://monitoring01.streamlit.app/

---

## 🚀 Overview

This project combines web scraping, price tracking, data processing, and visualization into a single dashboard.

It allows users to:
- Compare laptop prices from a live website
- Track price changes across refreshes
- Search, filter, and sort laptop listings
- Browse results with pagination
- View real-time news headlines from RSS feeds

---

## ⚙️ Features

### 💻 Laptop Price Comparison
- Scrapes laptop data from an e-commerce demo site
- Displays:
  - Name
  - Current price
  - Previous price
  - Price change
  - Status
  - Reviews
  - Rating
  - Description
- Automatically identifies:
  - Cheapest laptop
  - Most expensive laptop

---

### 📈 Price Tracking
- Stores previously scraped laptop prices in a local JSON file
- Compares the latest scraped price with the last saved price
- Labels each laptop as:
  - Baseline saved
  - Price dropped
  - Price increased
  - No change

---

### 🔍 Search & Filtering
- Search laptops by name
- Filter by rating
- Sort by:
  - Price (low → high)
  - Price (high → low)
  - Name (A → Z / Z → A)

---

### 📄 Pagination
- Control number of laptops displayed per page
- Navigate between pages for easier browsing

---

### 📰 News Monitoring
- Fetches headlines from RSS feeds
- Displays:
  - Title
  - Source
  - Publication time
- Supports keyword filtering

---

### ⏱ Time Conversion
- Converts timestamps from UTC to Cairo timezone
- Displays time in 12-hour format (AM/PM)

---

### ⚡ Performance
- Uses caching to reduce repeated requests
- Improves dashboard speed and responsiveness

---

## 🧱 Project Structure

```
streamlit_price_news_monitor/
├── app.py
├── requirements.txt
├── data/
│   ├── prices.json
│   └── headlines.csv
└── src/
    ├── config.py
    ├── scrapers.py
    └── storage.py
```

---

## 🛠 Technologies Used

- Python
- Pandas
- Requests
- BeautifulSoup
- Streamlit

---

## 📊 How It Works

1. Sends HTTP requests to the target laptop website  
2. Parses HTML to extract laptop details  
3. Cleans and converts price values into numeric format  
4. Loads the previously saved laptop prices from prices.json  
5. Compares current prices with previous prices  
6. Labels each laptop based on price movement  
7. Displays results in an interactive dashboard  
8. Fetches news from RSS feeds and displays headlines  

---

## ▶️ Run the Project

Install dependencies:

```
pip install -r requirements.txt
```

Run the app:

```
streamlit run app.py
```

---

## 🌐 Data Sources

- Laptop listings:  
  https://webscraper.io/test-sites/e-commerce/allinone/computers/laptops

- News feeds (RSS):  
  Example: BBC News

---

## 📌 Notes

- The laptop data comes from a demo site designed for scraping practice
- Prices may not reflect real market values
- Price tracking is based on locally stored snapshots
- The project is structured for easy extension

---

## 🔮 Future Improvements

- Email or Telegram alerts for price drops
- Historical price charts for each laptop
- Database integration
- Multi-website comparison
- Advanced analytics and dashboards
