# BizPulse

AI-powered business intelligence for small businesses in Pakistan. An owner uploads a raw sales file (CSV or Excel), and BizPulse cleans it and turns it into dashboards, a 30-day revenue forecast, sales alerts and plain-language advice.

Final year project, BS Artificial Intelligence, The Islamia University of Bahawalpur. Supervisor: Dr. Amna Shifa.

**Live demo:** https://bizpulse-db856.containers.snapdeploy.app
The site runs on a free plan and sleeps when idle, so the first visit can take about a minute. Use "Try with sample data" to explore without registering.

## What it does

- **Cleaning and column matching:** removes bad rows and duplicates, fixes dates, matches differently named columns automatically (including Roman Urdu headings) and calculates missing revenue.
- **Dashboard:** total revenue, best product, growth, average order value, revenue trend and a weekday-by-month heatmap.
- **Forecast:** a rolling-origin backtest compares a seasonal-naive baseline with Linear Regression, Random Forest and Gradient Boosting. Features include Pakistani public holidays, Eid and Ramadan, and use only earlier days. Prediction intervals come from backtest errors. If no model beats the baseline, the baseline is used and the user is told.
- **Alerts:** unusual sales days, found by comparing each day with the same weekday over the previous eight weeks.
- **Advice:** a short insight built from the owner's own numbers using transparent rules. It does not use a language model.
- **Accounts and security:** bcrypt password hashing, signed httpOnly cookies, lockout after three wrong passwords, password reset by email with a one-hour single-use link, and an admin panel that shows counts only, never sales rows.
- **Extras:** PDF report, CSV export of the user's own data, and a browser voice assistant (Chrome or Edge).

## Results

Accuracy is 100 minus weighted MAPE (total error as a percent of total sales), measured on days hidden from the models.

| Data | Selected model | Seasonal-naive baseline |
|---|---|---|
| Retail sample data | about 82% | 76.6% |
| Goldsmith sample data (a few very large sales) | about 35% | about 14% |

The app tells the owner when a forecast is weak.

## Tech

Python, FastAPI (router, service and repository layers), PostgreSQL, SQLAlchemy, Alembic, scikit-learn, pandas, Docker. Hosted on SnapDeploy with a Neon database.

## Run it locally

You need Python 3.11 and a PostgreSQL database.

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `.env` and set `DATABASE_URL` and `SECRET_KEY`. Then:

```
alembic upgrade head
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000. Sample files are in `sample_data/`.

Run the tests with:

```
python -m pytest -q
```

## Known limits

- The advice is rule-based, not an AI chatbot.
- Moon-sighting dates for Eid and Ramadan are approximate and can move by a day.
- One account holds one dataset.
- Forecast accuracy depends on the shop's sales pattern.
- A manual column-mapping screen is not built yet.
- The voice assistant is a command feature, not a conversation, and works only in Chrome and Edge.