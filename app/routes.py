# app/routes.py
import os
import uuid

from flask import Blueprint, current_app, jsonify, render_template, request, session
from werkzeug.utils import secure_filename

main_bp = Blueprint('main', __name__)

# Flask stores the session in a signed cookie (about 4 KB). Long answers would
# silently overflow it and drop the chat history, so keep a short, truncated
# history that is still enough to resolve follow-up questions.
HISTORY_TURNS = 3
HISTORY_CHARS = 600


def allowed_file(filename):
    """Check if the file has an allowed extension."""
    allowed_extensions = current_app.config['ALLOWED_EXTENSIONS']  # Use app config to get allowed extensions
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in allowed_extensions


@main_bp.route("/")
def home():
    """Renders the landing page."""
    return render_template("home.html")


@main_bp.route("/chat")
def chat():
    """Renders the main chat interface."""
    # Clear session history when starting a new chat session for a clean slate
    session.pop('chat_history', None)
    return render_template("chat.html")


@main_bp.route("/ask", methods=["POST"])
def ask():
    """Handles the user's question and returns the AI's answer."""
    data = request.get_json()
    if not data or "question" not in data:
        return jsonify({"error": "Missing 'question' in request body."}), 400
    
    question = data.get("question", "").strip()
    if not question:
        return jsonify({"error": "Question cannot be empty."}), 400

    rag_service = getattr(current_app, "rag_service", None)
    if not rag_service:
        return jsonify({"error": "The RAG service is not available. Please check server logs."}), 503

    chat_history = session.get("chat_history", [])

    try:
        # The LCEL chain expects a specific input format
        response = rag_service.ask_question(question, chat_history)
        answer = response.get("answer", "No answer found.")

        sources = []
        if 'source_documents' in response:
            # Use a set to avoid duplicate sources in the UI
            unique_sources = {(doc.metadata['source'], doc.metadata['page'])
                              for doc in response['source_documents']}
            for source, page in sorted(list(unique_sources)):
                sources.append({"source": source, "page": page})

        chat_history.append((question[:HISTORY_CHARS], answer[:HISTORY_CHARS]))
        session["chat_history"] = chat_history[-HISTORY_TURNS:]

        return jsonify({"answer": answer, "sources": sources})

    except Exception:
        # Log details server-side; never return exception text to the client.
        current_app.logger.exception("Question answering failed")
        return jsonify({"error": "An internal error occurred. Please try again."}), 500

@main_bp.route('/summarize', methods=['GET', 'POST'])
def summarize_endpoint():
    if request.method == 'POST':
        if 'file' not in request.files:
            return jsonify({"error": "No file part in the request"}), 400

        file = request.files['file']

        if file.filename == '':
            return jsonify({"error": "No file selected"}), 400

        rag_service = getattr(current_app, "rag_service", None)
        if not rag_service:
            return jsonify({"error": "The RAG service is not available. Please check server logs."}), 503

        if file and allowed_file(file.filename):
            # A unique prefix stops concurrent uploads with the same name from
            # overwriting (and then deleting) each other's files.
            filename = f"{uuid.uuid4().hex}_{secure_filename(file.filename)}"
            filepath = os.path.join(
                current_app.config['UPLOAD_FOLDER'], filename)

            try:
                file.save(filepath)
                summary = rag_service.summarize_document(filepath)
                return jsonify({"summary": summary})

            except Exception:
                current_app.logger.exception("Summarization failed")
                return jsonify({"error": "Could not summarize this document."}), 500

            finally:
                if os.path.exists(filepath):
                    os.remove(filepath)
        else:
            return jsonify({"error": "Invalid file type. Please upload a PDF."}), 400

    return render_template("summarize.html")
