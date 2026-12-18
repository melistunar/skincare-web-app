from flask import Blueprint, render_template, request, redirect, url_for, flash
import mysql.connector
from db import get_mysql_connection

ingredients_bp = Blueprint("ingredients", __name__, url_prefix="/ingredients")


def get_all_concerns(cursor):
    cursor.execute("SELECT concern_id, concern_name FROM SkinConcern ORDER BY concern_name ASC")
    return cursor.fetchall()


@ingredients_bp.route("/")
def list_ingredients():
    search = request.args.get("search", "").strip()
    concern_id = request.args.get("concern_id", "").strip()

    conn = get_mysql_connection()
    cursor = conn.cursor(dictionary=True)

    try:
        concerns = get_all_concerns(cursor)

        query = """
            SELECT DISTINCT i.ingredient_id, i.name, i.function_type, i.potency_level, i.warning_note
            FROM Ingredient i
            LEFT JOIN IngredientConcern ic ON i.ingredient_id = ic.ingredient_id
            WHERE 1=1
        """
        params = []

        if search:
            query += " AND i.name LIKE %s"
            params.append(f"%{search}%")

        if concern_id and concern_id.isdigit():
            query += " AND ic.concern_id = %s"
            params.append(int(concern_id))

        query += " ORDER BY i.name ASC"
        cursor.execute(query, tuple(params))
        ingredients = cursor.fetchall()

        cursor.execute("""
            SELECT ic.ingredient_id, sc.concern_id, sc.concern_name, ic.effectiveness_level
            FROM IngredientConcern ic
            JOIN SkinConcern sc ON ic.concern_id = sc.concern_id
            ORDER BY sc.concern_name ASC
        """)
        concern_rows = cursor.fetchall()
        concerns_map = {}
        for row in concern_rows:
            concerns_map.setdefault(row["ingredient_id"], []).append(row)

        cursor.execute("""
            SELECT c.ingredient_id_1, i1.name AS name_1,
                   c.ingredient_id_2, i2.name AS name_2,
                   c.conflict_severity, c.note
            FROM IngredientConflict c
            JOIN Ingredient i1 ON c.ingredient_id_1 = i1.ingredient_id
            JOIN Ingredient i2 ON c.ingredient_id_2 = i2.ingredient_id
            ORDER BY i1.name ASC, i2.name ASC
        """)
        conflict_rows = cursor.fetchall()
        conflicts_map = {}
        for row in conflict_rows:
            conflicts_map.setdefault(row["ingredient_id_1"], []).append({
                "other_id": row["ingredient_id_2"],
                "other_name": row["name_2"],
                "severity": row["conflict_severity"],
                "note": row["note"],
                "id_1": row["ingredient_id_1"],
                "id_2": row["ingredient_id_2"],
            })
            conflicts_map.setdefault(row["ingredient_id_2"], []).append({
                "other_id": row["ingredient_id_1"],
                "other_name": row["name_1"],
                "severity": row["conflict_severity"],
                "note": row["note"],
                "id_1": row["ingredient_id_1"],
                "id_2": row["ingredient_id_2"],
            })

        cursor.execute("SELECT ingredient_id, name FROM Ingredient ORDER BY name ASC")
        all_ingredients = cursor.fetchall()

        return render_template(
            "ingredients/list.html",
            ingredients=ingredients,
            all_ingredients=all_ingredients,
            concerns=concerns,
            concerns_map=concerns_map,
            conflicts_map=conflicts_map,
            conflict_rows=conflict_rows,
            search=search,
            selected_concern=concern_id,
        )
    finally:
        cursor.close()
        conn.close()


@ingredients_bp.route("/add", methods=["GET", "POST"])
def add_ingredient():
    conn = get_mysql_connection()
    cursor = conn.cursor(dictionary=True)

    try:
        concerns = get_all_concerns(cursor)

        if request.method == "POST":
            name = request.form.get("name", "").strip()
            function_type = request.form.get("function_type", "").strip() or None
            potency_level = request.form.get("potency_level", "").strip() or None
            warning_note = request.form.get("warning_note", "").strip() or None
            selected_concern_ids = request.form.getlist("concern_ids")

            if not name:
                flash("Ingredient name is required.", "danger")
                return render_template("ingredients/form.html", concerns=concerns, ingredient=None, selected_concerns=[])

            try:
                cursor.execute(
                    """
                    INSERT INTO Ingredient (name, function_type, potency_level, warning_note)
                    VALUES (%s, %s, %s, %s)
                    """,
                    (name, function_type, potency_level, warning_note),
                )
                new_id = cursor.lastrowid

                for cid in selected_concern_ids:
                    if cid.isdigit():
                        cursor.execute(
                            "INSERT INTO IngredientConcern (ingredient_id, concern_id) VALUES (%s, %s)",
                            (new_id, int(cid)),
                        )

                conn.commit()
                flash(f"'{name}' added successfully.", "success")
                return redirect(url_for("ingredients.list_ingredients"))

            except mysql.connector.IntegrityError:
                conn.rollback()
                flash(f"An ingredient named '{name}' already exists.", "danger")
                return render_template("ingredients/form.html", concerns=concerns, ingredient=None, selected_concerns=[])

        return render_template("ingredients/form.html", concerns=concerns, ingredient=None, selected_concerns=[])
    finally:
        cursor.close()
        conn.close()


@ingredients_bp.route("/edit/<int:ingredient_id>", methods=["GET", "POST"])
def edit_ingredient(ingredient_id):
    conn = get_mysql_connection()
    cursor = conn.cursor(dictionary=True)

    try:
        cursor.execute("SELECT * FROM Ingredient WHERE ingredient_id = %s", (ingredient_id,))
        ingredient = cursor.fetchone()
        if not ingredient:
            flash("Ingredient not found.", "danger")
            return redirect(url_for("ingredients.list_ingredients"))

        concerns = get_all_concerns(cursor)
        cursor.execute("SELECT concern_id FROM IngredientConcern WHERE ingredient_id = %s", (ingredient_id,))
        selected_concerns = [str(r["concern_id"]) for r in cursor.fetchall()]

        if request.method == "POST":
            name = request.form.get("name", "").strip()
            function_type = request.form.get("function_type", "").strip() or None
            potency_level = request.form.get("potency_level", "").strip() or None
            warning_note = request.form.get("warning_note", "").strip() or None
            selected_concern_ids = request.form.getlist("concern_ids")

            if not name:
                flash("Ingredient name is required.", "danger")
                return render_template(
                    "ingredients/form.html",
                    concerns=concerns,
                    ingredient=ingredient,
                    selected_concerns=selected_concerns,
                )

            try:
                cursor.execute(
                    """
                    UPDATE Ingredient
                    SET name = %s, function_type = %s, potency_level = %s, warning_note = %s
                    WHERE ingredient_id = %s
                    """,
                    (name, function_type, potency_level, warning_note, ingredient_id),
                )

                cursor.execute("DELETE FROM IngredientConcern WHERE ingredient_id = %s", (ingredient_id,))
                for cid in selected_concern_ids:
                    if cid.isdigit():
                        cursor.execute(
                            "INSERT INTO IngredientConcern (ingredient_id, concern_id) VALUES (%s, %s)",
                            (ingredient_id, int(cid)),
                        )

                conn.commit()
                flash(f"'{name}' updated successfully.", "success")
                return redirect(url_for("ingredients.list_ingredients"))

            except mysql.connector.IntegrityError:
                conn.rollback()
                flash(f"Another ingredient named '{name}' already exists.", "danger")
                return render_template(
                    "ingredients/form.html",
                    concerns=concerns,
                    ingredient=ingredient,
                    selected_concerns=selected_concern_ids,
                )

        return render_template(
            "ingredients/form.html",
            concerns=concerns,
            ingredient=ingredient,
            selected_concerns=selected_concerns,
        )
    finally:
        cursor.close()
        conn.close()


@ingredients_bp.route("/delete/<int:ingredient_id>", methods=["POST"])
def delete_ingredient(ingredient_id):
    conn = get_mysql_connection()
    cursor = conn.cursor(dictionary=True)

    try:
        cursor.execute("SELECT name FROM Ingredient WHERE ingredient_id = %s", (ingredient_id,))
        ingredient = cursor.fetchone()
        if not ingredient:
            flash("Ingredient not found.", "danger")
            return redirect(url_for("ingredients.list_ingredients"))

        cursor.execute(
            "SELECT COUNT(*) AS cnt FROM ProductIngredient WHERE ingredient_id = %s",
            (ingredient_id,),
        )
        usage = cursor.fetchone()
        if usage["cnt"] > 0:
            flash(
                f"Cannot delete '{ingredient['name']}' because it is used in {usage['cnt']} product(s). "
                "Remove it from those products first.",
                "danger",
            )
            return redirect(url_for("ingredients.list_ingredients"))

        cursor.execute("DELETE FROM Ingredient WHERE ingredient_id = %s", (ingredient_id,))
        conn.commit()
        flash(
            f"'{ingredient['name']}' deleted (along with its linked concern and conflict records).",
            "success",
        )
        return redirect(url_for("ingredients.list_ingredients"))

    except mysql.connector.Error as err:
        conn.rollback()
        flash(f"Error deleting ingredient: {err.msg}", "danger")
        return redirect(url_for("ingredients.list_ingredients"))
    finally:
        cursor.close()
        conn.close()


@ingredients_bp.route("/conflicts/add", methods=["POST"])
def add_conflict():
    id_1 = request.form.get("ingredient_id_1", "").strip()
    id_2 = request.form.get("ingredient_id_2", "").strip()
    severity = request.form.get("conflict_severity", "").strip() or None
    note = request.form.get("note", "").strip() or None

    if not (id_1.isdigit() and id_2.isdigit()):
        flash("Please select two valid ingredients.", "danger")
        return redirect(url_for("ingredients.list_ingredients"))

    a, b = int(id_1), int(id_2)

    if a == b:
        flash("An ingredient cannot conflict with itself. Please select two different ingredients.", "danger")
        return redirect(url_for("ingredients.list_ingredients"))

    first_id, second_id = (a, b) if a < b else (b, a)

    conn = get_mysql_connection()
    cursor = conn.cursor(dictionary=True)

    try:
        cursor.execute(
            """
            SELECT 1 FROM IngredientConflict
            WHERE (ingredient_id_1 = %s AND ingredient_id_2 = %s)
               OR (ingredient_id_1 = %s AND ingredient_id_2 = %s)
            """,
            (a, b, b, a),
        )
        if cursor.fetchone():
            flash("This conflict pair already exists (regardless of order).", "warning")
            return redirect(url_for("ingredients.list_ingredients"))

        cursor.execute(
            """
            INSERT INTO IngredientConflict (ingredient_id_1, ingredient_id_2, conflict_severity, note)
            VALUES (%s, %s, %s, %s)
            """,
            (first_id, second_id, severity, note),
        )
        conn.commit()
        flash("Ingredient conflict added successfully.", "success")
        return redirect(url_for("ingredients.list_ingredients"))

    except mysql.connector.Error as err:
        conn.rollback()
        flash(f"Error adding conflict: {err.msg}", "danger")
        return redirect(url_for("ingredients.list_ingredients"))
    finally:
        cursor.close()
        conn.close()


@ingredients_bp.route("/conflicts/delete/<int:id_1>/<int:id_2>", methods=["POST"])
def delete_conflict(id_1, id_2):
    conn = get_mysql_connection()
    cursor = conn.cursor()

    try:
        cursor.execute(
            """
            DELETE FROM IngredientConflict
            WHERE (ingredient_id_1 = %s AND ingredient_id_2 = %s)
               OR (ingredient_id_1 = %s AND ingredient_id_2 = %s)
            """,
            (id_1, id_2, id_2, id_1),
        )
        conn.commit()
        flash("Ingredient conflict removed.", "success")
        return redirect(url_for("ingredients.list_ingredients"))
    except mysql.connector.Error as err:
        conn.rollback()
        flash(f"Error deleting conflict: {err.msg}", "danger")
        return redirect(url_for("ingredients.list_ingredients"))
    finally:
        cursor.close()
        conn.close()
