from flask import Blueprint

folders_bp = Blueprint("folders", __name__)

from . import routes  # noqa: E402,F401
