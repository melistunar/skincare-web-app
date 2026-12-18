# Skincare Web App

A web application for tracking skincare routines, products, and reviews, built with Flask and MySQL.

## Features

- **Routine Management:** View and manage skincare routines
- **Products:** List and track skincare products
- **Reviews:** Manage product reviews and feedback
- **Database Integration:** Persistent data storage with MySQL
- **Secure Configuration:** Environment variable management via `.env`

## Tech Stack

- **Backend:** Python, Flask
- **Database:** MySQL
- **Frontend:** HTML, CSS (Jinja2 templates)
- **Environment:** `venv`, `python-dotenv`

## Project Structure

```text
skincare-web-app/
├── app.py                  # Flask application entry point
├── db.py                   # MySQL database connection setup
├── requirements.txt        # Python dependencies
├── .env.example            # Sample environment variables template
├── .gitignore
├── routes/
│   ├── __init__.py
│   ├── products.py         # Product routes
│   ├── reviews.py          # Review routes
│   └── routines.py         # Routine routes
├── static/
│   └── css/
│       └── style.css       # Stylesheet
└── templates/
    ├── base.html           # Base HTML template
    └── routines/
        └── list.html       # Routines list page
