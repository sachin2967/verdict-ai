# app/__init__.py
import logging
import os
import secrets

from dotenv import load_dotenv
from flask import Flask

# Import your new RAG service
from .services import RAGService


def create_app():
    """Create and configure an instance of the Flask application."""
    load_dotenv()

    app = Flask(__name__)
    logging.basicConfig(level=logging.INFO)

    # A fixed fallback key would let anyone forge session cookies. Without a
    # configured key, use a random one: fine for a single local process, but
    # sessions reset on restart and are not shared across Gunicorn workers.
    secret_key = os.getenv("FLASK_SECRET_KEY")
    if not secret_key:
        secret_key = secrets.token_hex(32)
        app.logger.warning(
            "FLASK_SECRET_KEY is not set; using a random per-process key. "
            "Set it in .env for Docker or multi-worker runs."
        )
    app.config['SECRET_KEY'] = secret_key

    # Configuration
    app.config['UPLOAD_FOLDER'] = 'temp_uploads'
    # Only PDF parsing is implemented in RAGService.summarize_document.
    app.config['ALLOWED_EXTENSIONS'] = {'pdf'}
    app.config['MAX_CONTENT_LENGTH'] = 20 * 1024 * 1024  # reject uploads over 20 MB

    # Ensure the upload folder exists
    if not os.path.exists(app.config['UPLOAD_FOLDER']):
        os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

    # Initialize and attach the RAG service to the app instance
    # This is better than a global variable. The service and its chain
    # are loaded once when the app starts.
    try:
        app.rag_service = RAGService()
        app.logger.info("RAG service initialized.")
    except Exception:
        app.logger.exception("Failed to initialize RAG service; /ask will return 503.")
        # Depending on the desired behavior, you might want to exit or handle this.
        # For now, we'll let it run but it will fail on /ask requests.
        app.rag_service = None

    # Register the blueprint
    from . import routes
    app.register_blueprint(routes.main_bp)

    return app
