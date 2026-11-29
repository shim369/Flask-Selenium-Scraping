import os
import secrets

from flask import Flask
from controller.controllers import main

app = Flask(__name__)
app.register_blueprint(main)
app.secret_key = os.environ.get("FLASK_SECRET_KEY") or secrets.token_hex(16)

if __name__ == "__main__":
    #debug=False
    app.run(debug=True)
