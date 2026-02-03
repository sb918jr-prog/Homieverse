import os
from flask import Flask, render_template

# ----------------------------------------
# PATHS
# ----------------------------------------
ROOT = os.path.dirname(__file__)
TEMPLATES_DIR = os.path.join(ROOT, "templates")
STATIC_DIR = os.path.join(ROOT, "static")

# ----------------------------------------
# APP
# ----------------------------------------
app = Flask(
    __name__,
    template_folder=TEMPLATES_DIR,
    static_folder=STATIC_DIR
)

# ----------------------------------------
# ROUTES
# ----------------------------------------
@app.route("/")
def hud():
    # This expects: dashboard/templates/hud.html
    return render_template("hud.html")


# ----------------------------------------
# MAIN
# ----------------------------------------
if __name__ == "__main__":
    # Runs on http://localhost:5000
    app.run(host="127.0.0.1", port=5000, debug=True)
