from flask import Flask
from controllers.main_controller import main

app = Flask(__name__)
app.register_blueprint(main)
app.secret_key = "demo1234"

if __name__ == "__main__":
    #debug=False
    app.run(debug=True)