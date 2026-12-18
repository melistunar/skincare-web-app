from flask import Blueprint

reviews_bp = Blueprint("reviews", __name__, url_prefix="/reviews")


@reviews_bp.route("/")
def list_reviews():
    return "<h2>Reviews page coming soon.</h2>"
