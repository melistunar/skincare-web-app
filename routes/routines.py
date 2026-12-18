from datetime import date
from flask import Blueprint, render_template, request, redirect, url_for, flash
import mysql.connector
from db import get_mysql_connection

routines_bp = Blueprint("routines", __name__, url_prefix="/routines")

VALID_TIMES = ("Morning", "Evening")


@routines_bp.route("/")
def list_routines():
    search = request.args.get("search", "").strip()
    time_filter = request.args.get("time_of_day", "").strip()

    conn = get_mysql_connection()
    cursor = conn.cursor(dictionary=True)

    try:
        query = """
            SELECT r.routine_id, r.name, r.creation_date, r.user_id, u.name AS user_name
            FROM Routine r
            JOIN AppUser u ON r.user_id = u.user_id
        """
        params = []
        if search:
            query += " WHERE r.name LIKE %s"
            params.append(f"%{search}%")
        query += " ORDER BY r.routine_id DESC"

        cursor.execute(query, params)
        routines = cursor.fetchall()

        for r in routines:
            step_query = """
                SELECT rs.step_id, rs.time_of_day, rs.step_order, rs.routine_id,
                       rs.product_id, p.name AS product_name, p.category
                FROM RoutineStep rs
                JOIN Product p ON rs.product_id = p.product_id
                WHERE rs.routine_id = %s
            """
            step_params = [r["routine_id"]]
            if time_filter in VALID_TIMES:
                step_query += " AND rs.time_of_day = %s"
                step_params.append(time_filter)
            step_query += " ORDER BY FIELD(rs.time_of_day, 'Morning', 'Evening'), rs.step_order ASC"

            cursor.execute(step_query, step_params)
            r["steps"] = cursor.fetchall()

        cursor.execute("SELECT user_id, name FROM AppUser ORDER BY name")
        users = cursor.fetchall()

        cursor.execute("SELECT product_id, name, category FROM Product ORDER BY name")
        products = cursor.fetchall()
    finally:
        cursor.close()
        conn.close()

    return render_template(
        "routines/list.html",
        routines=routines,
        users=users,
        products=products,
        search=search,
        time_filter=time_filter,
        today=date.today().isoformat(),
    )


@routines_bp.route("/add", methods=["POST"])
def add_routine():
    name = request.form.get("name", "").strip()
    creation_date = request.form.get("creation_date", "").strip()
    user_id = request.form.get("user_id", "").strip()

    if not name or not creation_date or not user_id:
        flash("Please fill in the routine name, date, and user.", "danger")
        return redirect(url_for("routines.list_routines"))

    conn = get_mysql_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO Routine (name, creation_date, user_id) VALUES (%s, %s, %s)",
            (name, creation_date, int(user_id)),
        )
        conn.commit()
        flash("Routine added successfully.", "success")
    except mysql.connector.Error as err:
        conn.rollback()
        flash(f"Could not add routine: {err.msg}", "danger")
    finally:
        cursor.close()
        conn.close()

    return redirect(url_for("routines.list_routines"))


@routines_bp.route("/edit/<int:routine_id>", methods=["POST"])
def edit_routine(routine_id):
    name = request.form.get("name", "").strip()
    creation_date = request.form.get("creation_date", "").strip()
    user_id = request.form.get("user_id", "").strip()

    if not name or not creation_date or not user_id:
        flash("All routine fields are required.", "danger")
        return redirect(url_for("routines.list_routines"))

    conn = get_mysql_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            """
            UPDATE Routine
            SET name = %s, creation_date = %s, user_id = %s
            WHERE routine_id = %s
            """,
            (name, creation_date, int(user_id), routine_id),
        )
        conn.commit()
        flash("Routine updated successfully.", "success")
    except mysql.connector.Error as err:
        conn.rollback()
        flash(f"Could not update routine: {err.msg}", "danger")
    finally:
        cursor.close()
        conn.close()

    return redirect(url_for("routines.list_routines"))


@routines_bp.route("/delete/<int:routine_id>", methods=["POST"])
def delete_routine(routine_id):
    conn = get_mysql_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM Routine WHERE routine_id = %s", (routine_id,))
        conn.commit()
        flash("Routine and all of its steps were deleted.", "success")
    except mysql.connector.Error as err:
        conn.rollback()
        flash(f"Could not delete routine: {err.msg}", "danger")
    finally:
        cursor.close()
        conn.close()

    return redirect(url_for("routines.list_routines"))


@routines_bp.route("/<int:routine_id>/steps/add", methods=["POST"])
def add_step(routine_id):
    time_of_day = request.form.get("time_of_day", "").strip()
    step_order_raw = request.form.get("step_order", "").strip()
    product_id = request.form.get("product_id", "").strip()

    if time_of_day not in VALID_TIMES or not product_id:
        flash("Please select a valid time of day and product.", "danger")
        return redirect(url_for("routines.list_routines"))

    try:
        step_order = int(step_order_raw)
        if step_order <= 0:
            raise ValueError
    except ValueError:
        flash("Step order must be a positive integer.", "danger")
        return redirect(url_for("routines.list_routines"))

    conn = get_mysql_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            """
            INSERT INTO RoutineStep (time_of_day, step_order, routine_id, product_id)
            VALUES (%s, %s, %s, %s)
            """,
            (time_of_day, step_order, routine_id, int(product_id)),
        )
        conn.commit()
        flash("Routine step added successfully.", "success")
    except mysql.connector.IntegrityError as err:
        conn.rollback()
        if err.errno == 1062:
            flash(
                f"Step order {step_order} already exists for {time_of_day} in this routine. Choose a different order.",
                "danger",
            )
        else:
            flash(f"Could not add step: {err.msg}", "danger")
    except mysql.connector.Error as err:
        conn.rollback()
        flash(f"Could not add step: {err.msg}", "danger")
    finally:
        cursor.close()
        conn.close()

    return redirect(url_for("routines.list_routines"))


@routines_bp.route("/steps/edit/<int:step_id>", methods=["POST"])
def edit_step(step_id):
    time_of_day = request.form.get("time_of_day", "").strip()
    step_order_raw = request.form.get("step_order", "").strip()
    product_id = request.form.get("product_id", "").strip()

    if time_of_day not in VALID_TIMES or not product_id:
        flash("Please select a valid time of day and product.", "danger")
        return redirect(url_for("routines.list_routines"))

    try:
        step_order = int(step_order_raw)
        if step_order <= 0:
            raise ValueError
    except ValueError:
        flash("Step order must be a positive integer.", "danger")
        return redirect(url_for("routines.list_routines"))

    conn = get_mysql_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            """
            UPDATE RoutineStep
            SET time_of_day = %s, step_order = %s, product_id = %s
            WHERE step_id = %s
            """,
            (time_of_day, step_order, int(product_id), step_id),
        )
        conn.commit()
        flash("Routine step updated successfully.", "success")
    except mysql.connector.IntegrityError as err:
        conn.rollback()
        if err.errno == 1062:
            flash(
                f"Step order {step_order} is already used for {time_of_day} in this routine.",
                "danger",
            )
        else:
            flash(f"Could not update step: {err.msg}", "danger")
    except mysql.connector.Error as err:
        conn.rollback()
        flash(f"Could not update step: {err.msg}", "danger")
    finally:
        cursor.close()
        conn.close()

    return redirect(url_for("routines.list_routines"))


@routines_bp.route("/steps/delete/<int:step_id>", methods=["POST"])
def delete_step(step_id):
    conn = get_mysql_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM RoutineStep WHERE step_id = %s", (step_id,))
        conn.commit()
        flash("Routine step deleted successfully.", "success")
    except mysql.connector.Error as err:
        conn.rollback()
        flash(f"Could not delete step: {err.msg}", "danger")
    finally:
        cursor.close()
        conn.close()

    return redirect(url_for("routines.list_routines"))
