import re
from datetime import datetime

from bson import ObjectId
from bson.errors import InvalidId
from flask import Blueprint, render_template, request, redirect, url_for, flash
import mysql.connector
from pymongo.errors import PyMongoError

from db import get_mysql_connection, get_mongo_db

analysis_bp = Blueprint("analysis", __name__, url_prefix="/analysis")

COLLECTION = "skin_analyses"
MAX_RECOMMENDATIONS = 5


def get_collection():
    return get_mongo_db()[COLLECTION]


def to_object_id(analysis_id):
    try:
        return ObjectId(analysis_id)
    except (InvalidId, TypeError):
        return None


def get_form_options(cursor):
    cursor.execute("SELECT skin_type_id, type_name FROM SkinType ORDER BY type_name")
    skin_types = cursor.fetchall()
    cursor.execute("SELECT concern_id, concern_name FROM SkinConcern ORDER BY concern_name")
    concerns = cursor.fetchall()
    return skin_types, concerns


def get_recommendations(cursor, concern_ids, budget, sensitive=False):
    placeholders = ", ".join(["%s"] * len(concern_ids))
    sensitive_filter = ""
    if sensitive:
        sensitive_filter = """
          AND p.product_id NOT IN (
              SELECT pi2.product_id
              FROM ProductIngredient pi2
              JOIN Ingredient i2 ON pi2.ingredient_id = i2.ingredient_id
              WHERE i2.potency_level = 'High'
          )"""
    query = f"""
        SELECT p.product_id, p.name, p.price, b.name AS brand_name, COUNT(*) AS score
        FROM Product p
        JOIN Brand b ON p.brand_id = b.brand_id
        JOIN ProductIngredient pi ON p.product_id = pi.product_id
        JOIN IngredientConcern ic ON pi.ingredient_id = ic.ingredient_id
        WHERE ic.concern_id IN ({placeholders})
          AND p.price <= %s{sensitive_filter}
        GROUP BY p.product_id, p.name, p.price, b.name
        ORDER BY score DESC, p.price ASC
        LIMIT {MAX_RECOMMENDATIONS}
    """
    cursor.execute(query, (*concern_ids, budget))
    rows = cursor.fetchall()
    return [
        {
            "product_id": row["product_id"],
            "name": row["name"],
            "brand": row["brand_name"],
            "price": float(row["price"]) if row["price"] is not None else None,
            "score": int(row["score"]),
        }
        for row in rows
    ]


def get_conflict_warnings(cursor, product_ids):
    if len(product_ids) == 0:
        return []

    placeholders = ", ".join(["%s"] * len(product_ids))
    query = f"""
        SELECT DISTINCT i1.name AS ingredient_1, p1.name AS product_1,
                        i2.name AS ingredient_2, p2.name AS product_2,
                        c.conflict_severity
        FROM IngredientConflict c
        JOIN ProductIngredient pi1 ON pi1.ingredient_id = c.ingredient_id_1
        JOIN ProductIngredient pi2 ON pi2.ingredient_id = c.ingredient_id_2
        JOIN Product p1 ON p1.product_id = pi1.product_id
        JOIN Product p2 ON p2.product_id = pi2.product_id
        JOIN Ingredient i1 ON i1.ingredient_id = c.ingredient_id_1
        JOIN Ingredient i2 ON i2.ingredient_id = c.ingredient_id_2
        WHERE pi1.product_id IN ({placeholders})
          AND pi2.product_id IN ({placeholders})
    """
    cursor.execute(query, (*product_ids, *product_ids))

    warnings = []
    for row in cursor.fetchall():
        text = f"{row['ingredient_1']} ({row['product_1']}) + {row['ingredient_2']} ({row['product_2']})"
        if row["conflict_severity"]:
            text += f" - {row['conflict_severity']} risk"
        warnings.append(text)
    return warnings


def read_form(form, skin_types, concerns):
    errors = []

    user_name = form.get("user_name", "").strip()
    if not user_name:
        errors.append("Name is required.")
    elif len(user_name) > 50:
        errors.append("Name must be at most 50 characters.")

    skin_type_names = {str(s["skin_type_id"]): s["type_name"] for s in skin_types}
    skin_type_id = form.get("skin_type_id", "").strip()
    if skin_type_id not in skin_type_names:
        errors.append("Please select a valid skin type.")

    concern_names = {str(c["concern_id"]): c["concern_name"] for c in concerns}
    selected_concerns = form.getlist("concern_ids")
    if len(selected_concerns) == 0:
        errors.append("Please select at least one skin concern.")
    elif any(cid not in concern_names for cid in selected_concerns):
        errors.append("One of the selected skin concerns is not valid.")

    budget = None
    budget_raw = form.get("budget", "").strip()
    try:
        budget = float(budget_raw)
        if budget <= 0:
            errors.append("Budget must be a positive number.")
    except ValueError:
        errors.append("Budget must be a number.")

    note = form.get("note", "").strip()
    if len(note) > 300:
        errors.append("Note must be at most 300 characters.")

    data = {
        "user_name": user_name,
        "skin_type_id": skin_type_id,
        "concern_ids": selected_concerns,
        "sensitive": form.get("sensitive") == "on",
        "budget": budget_raw,
        "note": note,
    }

    if errors:
        return data, errors

    data["skin_type"] = {"id": int(skin_type_id), "name": skin_type_names[skin_type_id]}
    data["concerns"] = [{"id": int(cid), "name": concern_names[cid]} for cid in selected_concerns]
    data["budget"] = budget
    return data, errors


def build_document(cursor, data):
    concern_ids = [c["id"] for c in data["concerns"]]
    recommendations = get_recommendations(cursor, concern_ids, data["budget"], data["sensitive"])
    product_ids = [r["product_id"] for r in recommendations]
    warnings = get_conflict_warnings(cursor, product_ids)

    return {
        "user_name": data["user_name"],
        "skin_type": data["skin_type"],
        "concerns": data["concerns"],
        "sensitive": data["sensitive"],
        "budget": data["budget"],
        "note": data["note"],
        "recommendations": recommendations,
        "conflict_warnings": warnings,
    }


def doc_to_form_data(doc):
    return {
        "user_name": doc.get("user_name", ""),
        "skin_type_id": str(doc.get("skin_type", {}).get("id", "")),
        "concern_ids": [str(c["id"]) for c in doc.get("concerns", [])],
        "sensitive": doc.get("sensitive", False),
        "budget": doc.get("budget", ""),
        "note": doc.get("note", ""),
    }


def flash_result(doc, action):
    flash(f"Analysis for '{doc['user_name']}' {action} successfully.", "success")
    if len(doc["recommendations"]) == 0:
        flash("No products matched these concerns within the budget.", "warning")


@analysis_bp.route("/")
def list_analyses():
    search = request.args.get("search", "").strip()
    skin_type = request.args.get("skin_type", "").strip()
    concern = request.args.get("concern", "").strip()

    skin_types, concerns = [], []
    conn = None
    try:
        conn = get_mysql_connection()
        cursor = conn.cursor(dictionary=True)
        skin_types, concerns = get_form_options(cursor)
        cursor.close()
    except mysql.connector.Error as err:
        flash(f"Could not load filter options from MySQL: {err.msg}", "danger")
    finally:
        if conn:
            conn.close()

    query = {}
    if search:
        query["user_name"] = {"$regex": re.escape(search), "$options": "i"}
    if skin_type:
        query["skin_type.name"] = skin_type
    if concern:
        query["concerns.name"] = concern

    analyses = []
    try:
        analyses = list(get_collection().find(query).sort("created_at", -1))
    except PyMongoError:
        flash("Could not connect to MongoDB. Is the MongoDB service running?", "danger")

    return render_template(
        "analysis/list.html",
        analyses=analyses,
        skin_types=skin_types,
        concerns=concerns,
        search=search,
        selected_skin_type=skin_type,
        selected_concern=concern,
    )


@analysis_bp.route("/add", methods=["GET", "POST"])
def add_analysis():
    conn = get_mysql_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        skin_types, concerns = get_form_options(cursor)

        if request.method == "POST":
            data, errors = read_form(request.form, skin_types, concerns)
            if errors:
                for error in errors:
                    flash(error, "danger")
                return render_template("analysis/form.html", skin_types=skin_types, concerns=concerns,
                                       form_data=data, analysis_id=None)

            doc = build_document(cursor, data)
            doc["created_at"] = datetime.now()
            get_collection().insert_one(doc)
            flash_result(doc, "created")
            return redirect(url_for("analysis.list_analyses"))

        return render_template("analysis/form.html", skin_types=skin_types, concerns=concerns,
                               form_data=None, analysis_id=None)
    except PyMongoError:
        flash("Could not save to MongoDB. Is the MongoDB service running?", "danger")
        return redirect(url_for("analysis.list_analyses"))
    finally:
        cursor.close()
        conn.close()


@analysis_bp.route("/edit/<analysis_id>", methods=["GET", "POST"])
def edit_analysis(analysis_id):
    oid = to_object_id(analysis_id)
    if oid is None:
        flash("Invalid analysis id.", "danger")
        return redirect(url_for("analysis.list_analyses"))

    existing = get_collection().find_one({"_id": oid})
    if existing is None:
        flash("Analysis not found.", "danger")
        return redirect(url_for("analysis.list_analyses"))

    conn = get_mysql_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        skin_types, concerns = get_form_options(cursor)

        if request.method == "POST":
            data, errors = read_form(request.form, skin_types, concerns)
            if errors:
                for error in errors:
                    flash(error, "danger")
                return render_template("analysis/form.html", skin_types=skin_types, concerns=concerns,
                                       form_data=data, analysis_id=analysis_id)

            doc = build_document(cursor, data)
            doc["updated_at"] = datetime.now()
            get_collection().update_one({"_id": oid}, {"$set": doc})
            flash_result(doc, "updated")
            return redirect(url_for("analysis.list_analyses"))

        return render_template("analysis/form.html", skin_types=skin_types, concerns=concerns,
                               form_data=doc_to_form_data(existing), analysis_id=analysis_id)
    except PyMongoError:
        flash("Could not update the analysis in MongoDB.", "danger")
        return redirect(url_for("analysis.list_analyses"))
    finally:
        cursor.close()
        conn.close()


@analysis_bp.route("/delete/<analysis_id>", methods=["POST"])
def delete_analysis(analysis_id):
    oid = to_object_id(analysis_id)
    if oid is None:
        flash("Invalid analysis id.", "danger")
        return redirect(url_for("analysis.list_analyses"))

    try:
        result = get_collection().delete_one({"_id": oid})
        if result.deleted_count == 1:
            flash("Analysis deleted.", "success")
        else:
            flash("Analysis not found.", "warning")
    except PyMongoError:
        flash("Could not delete the analysis from MongoDB.", "danger")

    return redirect(url_for("analysis.list_analyses"))
