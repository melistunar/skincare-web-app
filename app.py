import os
from flask import Flask, redirect, url_for
from dotenv import load_dotenv

from routes.products import products_bp
from routes.routines import routines_bp
from routes.analysis import analysis_bp
from routes.ingredients import ingredients_bp

load_dotenv()


def create_app():
    app = Flask(__name__)
    app.secret_key = os.getenv("FLASK_SECRET_KEY", "dev-secret-key")

    app.register_blueprint(products_bp)
    app.register_blueprint(routines_bp)
    app.register_blueprint(analysis_bp)
    app.register_blueprint(ingredients_bp)

    @app.route("/")
    def index():
        return redirect(url_for("routines.list_routines"))

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True, port=5000)
