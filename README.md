# Skincare Routine Management System

CS306 Project Part 1, Group 62

Members: Dença Anna Kuyumcu (32016), Melis Tunar (33987), Buse Köksal (34281)

This is a web app for our skincare database. Users can manage ingredients, products and routines, and
they can create a skin analysis that recommends products based on their skin concerns and budget.
The main data is stored in MySQL (our Phase 2 schema) and the skin analyses are stored in MongoDB.

## Database Design

### MySQL

The tables from Phase 2 are created by `schema.sql`. Sample data is in `seed_mysql.sql`.

### MongoDB (NoSQL component)

We use one collection called `skin_analyses` in the `skincare_nosql` database. Each document is one
skin analysis:

```json
{
  "user_name": "Ayse",
  "skin_type": { "id": 1, "name": "Oily" },
  "concerns": [ { "id": 1, "name": "Acne" }, { "id": 4, "name": "Pores" } ],
  "sensitive": false,
  "budget": 500,
  "note": "My skin gets oilier in summer.",
  "recommendations": [
    { "product_id": 3, "name": "Clear Serum", "brand": "CeraVe", "price": 350, "score": 3 }
  ],
  "conflict_warnings": ["Retinol (Night Cream) + AHA (Clear Serum)"],
  "created_at": "2026-12-19T14:00:00"
}
```

We chose MongoDB for this part because an analysis has lists inside it (concerns, recommended products,
warnings) and their size changes for every user. In MySQL this would need extra tables and joins.
In MongoDB the whole result is kept in one document. The recommendations are saved as they were at
that moment, so if a product price changes later the old analysis does not change.

Recommendations are calculated with a SQL query on MySQL: products that contain ingredients helping
with the selected concerns and that fit the budget get a score (number of matches), and the top 5 are
shown. The app also checks `IngredientConflict` and shows a warning if two recommended products
should not be used together.

## Implementation

- Backend: Python and Flask, each page is a separate blueprint in the `routes` folder
- Frontend: Jinja2 templates with Bootstrap 5
- MySQL connection: `mysql-connector-python`
- MongoDB connection: `pymongo`
- Connection settings (passwords etc.) are read from a `.env` file with `python-dotenv`

Both connections are in `db.py`. The MySQL pages (Ingredients, Products, Routines) only use MySQL.
The Skin Analysis page reads skin types, concerns and products from MySQL and saves the results to
MongoDB.

| Page | Database |
|---|---|
| Ingredients & Compatibility | MySQL |
| Products | MySQL |
| Routines | MySQL |
| Skin Analysis | MongoDB (and reads from MySQL) |

Every page has add, list with search/filter, edit and delete, with input validation, success/error
messages and a confirmation before deleting.

## Setup Instructions

You need Python 3, MySQL 8 and MongoDB running on your computer.

1. Install the packages:

   ```bash
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   ```

   (On macOS/Linux use `source venv/bin/activate`.)

2. Copy `.env.example` to `.env` and write your own MySQL password in it.

3. Create the MySQL database by running `schema.sql` and then `seed_mysql.sql`
   (in DBeaver / MySQL Workbench, or from the command line):

   ```bash
   mysql -u root -p < schema.sql
   mysql -u root -p SkincareDB < seed_mysql.sql
   ```

4. Add the MongoDB sample data (MySQL data must be loaded first):

   ```bash
   python seed_mongo.py
   ```

5. Start the app and open http://localhost:5000

   ```bash
   python app.py
   ```

## Individual Contributions

- **Melis Tunar:** project setup (Flask structure, `db.py`, base template, GitHub repo), Routines page,
  Ingredients & Compatibility page
- **Dença Anna Kuyumcu:** MySQL sample data (`seed_mysql.sql`), Products page
- **Buse Köksal:** MongoDB design and `seed_mongo.py`, Skin Analysis page (recommendations and conflict
  warnings), `schema.sql`, README

## Testing and Verification

We tested the CRUD operations, search and filtering, input validation
and database connections through the web application.

Test screenshots and explanations are available below:

- [Ingredients & Compatibility](docs/testing/ingredients.pdf)
- [Products](docs/testing/products.pdf)
- [Routines](docs/testing/routines.pdf)
- [Skin Analysis and MongoDB](docs/testing/skin_analysis.pdf)

Dença also tested the Routines page and fixed issues with the routine
step dialogs and morning/evening labels.

