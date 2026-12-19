from flask import Blueprint

analysis_bp = Blueprint("analysis", __name__, url_prefix="/analysis")


@analysis_bp.route("/")
def list_analyses():
    return "<h2>Skin Analysis page coming soon.</h2>"
