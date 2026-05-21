from flask import redirect, render_template, url_for
from flask_login import current_user, login_required

from . import main_bp


@main_bp.route("/")
def index():
    if not current_user.is_authenticated:
        return redirect(url_for("auth.login"))
    return redirect(url_for("main.app_shell"))


@main_bp.route("/app")
@login_required
def app_shell():
    return render_template("main/index.html")
