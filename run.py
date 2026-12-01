# run.py
import os

from app import create_app

app = create_app()

if __name__ == "__main__":
    # The Werkzeug debugger allows code execution; enable it only explicitly.
    app.run(debug=os.getenv("FLASK_DEBUG") == "1", host="127.0.0.1", port=5000)
