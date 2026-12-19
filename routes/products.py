from collections import OrderedDict
from contextlib import contextmanager
from decimal import Decimal, InvalidOperation
import re
import secrets

from flask import (
    Blueprint, abort, flash, redirect, render_template, request, session, url_for,
)
from mysql.connector import Error, IntegrityError

from db import get_mysql_connection

products_bp = Blueprint("products", __name__, url_prefix="/products")
bp = products_bp


@contextmanager
def database():
    conn = get_mysql_connection()
    try:
        cur = conn.cursor(dictionary=True)
        try:
            yield conn, cur
        finally:
            cur.close()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def csrf_token():
    if "products_csrf" not in session:
        session["products_csrf"] = secrets.token_urlsafe(32)
    return session["products_csrf"]


@products_bp.context_processor
def form_helpers():
    return {"products_csrf_token": csrf_token}


@products_bp.before_request
def verify_csrf():
    if request.method == "POST":
        if not secrets.compare_digest(
            str(session.get("products_csrf", "")).encode(), request.form.get("csrf_token", "").encode()
        ) or not session.get("products_csrf"):
            abort(400, "Invalid or expired form. Please reload the page.")


def positive_id(value):
    if not re.fullmatch(r"[0-9]{1,10}", str(value or "")):
        raise ValueError
    number = int(value)
    if not 0 < number <= 2147483647:
        raise ValueError
    return number


def money(value):
    try:
        amount = Decimal(value)
        if (
            not amount.is_finite()
            or amount < 0
            or amount > Decimal("99999999.99")
            or amount != amount.quantize(Decimal("0.01"))
        ):
            raise ValueError
        return amount
    except (InvalidOperation, ValueError, TypeError):
        raise ValueError("Enter a valid non-negative price with at most two decimal places.")


def choices(cur):
    cur.execute("SELECT brand_id, name FROM Brand ORDER BY name, brand_id")
    brands = cur.fetchall()
    cur.execute("SELECT ingredient_id, name FROM Ingredient ORDER BY name, ingredient_id")
    ingredients = cur.fetchall()
    cur.execute("SELECT DISTINCT category FROM Product WHERE category IS NOT NULL AND category <> '' ORDER BY category")
    categories = [row["category"] for row in cur.fetchall()]
    return brands, ingredients, categories


def group_products(rows):
    products = OrderedDict()
    for row in rows:
        pid = row["product_id"]
        if pid not in products:
            products[pid] = {
                key: row[key] for key in (
                    "product_id", "name", "category", "price", "size_ml",
                    "description", "brand_id", "brand_name",
                )
            }
            products[pid]["ingredients"] = []
        if row["ingredient_id"] is not None:
            products[pid]["ingredients"].append(row["ingredient_name"])
    return list(products.values())


@products_bp.get("/")
def list_products():
    filters = {
        key: request.args.get(key, "").strip()
        for key in ("q", "category", "brand_id", "min_price", "max_price", "ingredient_id")
    }
    where = []
    params = []
    try:
        if filters["q"]:
            where.append("LOCATE(%s, p.name) > 0")
            params.append(filters["q"])
        if filters["category"]:
            where.append("p.category = %s")
            params.append(filters["category"])
        if filters["brand_id"]:
            where.append("p.brand_id = %s")
            params.append(positive_id(filters["brand_id"]))
        if filters["ingredient_id"]:
            where.append(
                "EXISTS (SELECT 1 FROM ProductIngredient AS f "
                "WHERE f.product_id = p.product_id AND f.ingredient_id = %s)"
            )
            params.append(positive_id(filters["ingredient_id"]))
        minimum = money(filters["min_price"]) if filters["min_price"] else None
        maximum = money(filters["max_price"]) if filters["max_price"] else None
        if minimum is not None and maximum is not None and minimum > maximum:
            raise ValueError("Minimum price cannot exceed maximum price.")
        if minimum is not None:
            where.append("p.price >= %s")
            params.append(minimum)
        if maximum is not None:
            where.append("p.price <= %s")
            params.append(maximum)
    except ValueError as exc:
        flash(str(exc) or "Invalid filter selection.", "danger")
        return redirect(url_for("products.list_products"))

    try:
        with database() as (_, cur):
            brands, ingredients, categories = choices(cur)
            query = """
                SELECT p.product_id, p.name, p.category, p.price, p.size_ml,
                       p.description, p.brand_id, b.name AS brand_name,
                       i.ingredient_id, i.name AS ingredient_name
                FROM Product AS p
                JOIN Brand AS b ON b.brand_id = p.brand_id
                LEFT JOIN ProductIngredient AS pi ON pi.product_id = p.product_id
                LEFT JOIN Ingredient AS i ON i.ingredient_id = pi.ingredient_id
            """
            if where:
                query += " WHERE " + " AND ".join(where)
            query += " ORDER BY p.name, p.product_id, pi.position IS NULL, pi.position, i.name"
            cur.execute(query, tuple(params))
            products = group_products(cur.fetchall())
        return render_template(
            "products/list.html", products=products, filters=filters,
            brands=brands, ingredients=ingredients, categories=categories,
        )
    except Error:
        flash("Could not retrieve products. Check your MySQL connection.", "danger")
        return render_template(
            "products/list.html", products=[], filters=filters, brands=[],
            ingredients=[], categories=[], database_error=True,
        ), 503


def form_values():
    return {
        "name": request.form.get("name", "").strip(),
        "category": request.form.get("category", "").strip(),
        "price": request.form.get("price", "").strip(),
        "size_ml": request.form.get("size_ml", "").strip(),
        "description": request.form.get("description", "").strip(),
        "brand_id": request.form.get("brand_id", ""),
        "ingredient_ids": request.form.getlist("ingredient_ids"),
    }


def validate(data, brands, ingredients):
    errors = []
    if not data["name"].strip() or len(data["name"]) > 150:
        errors.append("Product name is required and must be at most 150 characters.")
    if len(data["category"]) > 50:
        errors.append("Category must be at most 50 characters.")
    if len(data["description"].encode("utf-8")) > 65535:
        errors.append("Description is too long.")
    try:
        price = money(data["price"])
    except ValueError as exc:
        errors.append(str(exc))
        price = None
    try:
        size = positive_id(data["size_ml"])
    except ValueError:
        errors.append("Size must be a positive whole number.")
        size = None
    try:
        brand_id = positive_id(data["brand_id"])
        if brand_id not in {brand["brand_id"] for brand in brands}:
            raise ValueError
    except ValueError:
        errors.append("Select an existing brand.")
        brand_id = None
    try:
        ids = list(dict.fromkeys(positive_id(value) for value in data["ingredient_ids"]))
        if not ids or not set(ids) <= {i["ingredient_id"] for i in ingredients}:
            raise ValueError
    except ValueError:
        errors.append("Select at least one existing ingredient.")
        ids = []
    return errors, price, size, brand_id, ids


def get_product(cur, product_id):
    cur.execute("SELECT * FROM Product WHERE product_id = %s", (product_id,))
    product = cur.fetchone()
    if product is None:
        abort(404)
    cur.execute(
        "SELECT ingredient_id FROM ProductIngredient WHERE product_id = %s "
        "ORDER BY position IS NULL, position, ingredient_id",
        (product_id,),
    )
    product["ingredient_ids"] = [str(row["ingredient_id"]) for row in cur.fetchall()]
    return product


def replace_ingredients(cur, product_id, ids):
    cur.execute("DELETE FROM ProductIngredient WHERE product_id = %s", (product_id,))
    cur.executemany(
        "INSERT INTO ProductIngredient (product_id, ingredient_id, position) VALUES (%s, %s, %s)",
        [(product_id, ingredient_id, position) for position, ingredient_id in enumerate(ids, 1)],
    )


def edit_or_create(product_id=None):
    is_edit = product_id is not None
    data = {"ingredient_ids": []}
    brands, ingredients, categories = [], [], []
    try:
        with database() as (conn, cur):
            brands, ingredients, categories = choices(cur)
            previous = get_product(cur, product_id) if is_edit else None
            if request.method == "GET":
                data = previous or data
            else:
                data = form_values()
                errors, price, size, brand_id, ids = validate(data, brands, ingredients)
                if errors:
                    for message in errors:
                        flash(message, "danger")
                    return render_template(
                        "products/form.html", data=data, brands=brands, ingredients=ingredients,
                        categories=categories, product_id=product_id,
                    ), 400
                values = (
                    data["name"], data["category"] or None, price, size,
                    data["description"] or None, brand_id,
                )
                if is_edit:
                    cur.execute(
                        "UPDATE Product SET name=%s, category=%s, price=%s, size_ml=%s, "
                        "description=%s, brand_id=%s WHERE product_id=%s",
                        values + (product_id,),
                    )
                    old_ids = [int(value) for value in previous["ingredient_ids"]]
                    ids = [i for i in old_ids if i in ids] + [i for i in ids if i not in old_ids]
                else:
                    cur.execute(
                        "INSERT INTO Product (name, category, price, size_ml, description, brand_id) "
                        "VALUES (%s, %s, %s, %s, %s, %s)",
                        values,
                    )
                    product_id = cur.lastrowid
                replace_ingredients(cur, product_id, ids)
                conn.commit()
                flash("Product updated." if is_edit else "Product added.", "success")
                return redirect(url_for("products.list_products"))
    except IntegrityError as exc:
        if exc.errno == 1062:
            flash("A product with this name already exists. Choose a different name.", "danger")
        elif exc.errno == 1452:
            flash("The selected brand or ingredient no longer exists. Reload and try again.", "danger")
        else:
            flash("Product could not be saved because a database constraint was violated.", "danger")
        return render_template(
            "products/form.html", data=data, brands=brands, ingredients=ingredients,
            categories=categories, product_id=product_id if is_edit else None,
        ), 409
    except Error:
        flash("Could not access MySQL. Check your connection and try again.", "danger")
        return redirect(url_for("products.list_products"))

    return render_template(
        "products/form.html", data=data, brands=brands, ingredients=ingredients,
        categories=categories, product_id=product_id,
    )


@products_bp.route("/add", methods=["GET", "POST"])
def add_product():
    return edit_or_create()


@products_bp.route("/<int:product_id>/edit", methods=["GET", "POST"])
def edit_product(product_id):
    return edit_or_create(product_id)


@products_bp.post("/<int:product_id>/delete")
def delete_product(product_id):
    try:
        with database() as (conn, cur):
            cur.execute("DELETE FROM Product WHERE product_id = %s", (product_id,))
            deleted = cur.rowcount > 0
            conn.commit()
            if deleted:
                flash("Product deleted.", "success")
            else:
                flash("Product not found.", "warning")
    except IntegrityError as exc:
        if exc.errno == 1451:
            flash("This product is used in a routine and cannot be deleted. Remove its routine steps first.", "danger")
        else:
            flash("The product could not be deleted because of a database constraint.", "danger")
    except Error:
        flash("Could not delete the product. Check the database connection.", "danger")
    return redirect(url_for("products.list_products"))
