from flask import Blueprint

admin_bp = Blueprint('admin', __name__)
staff_bp = Blueprint('staff', __name__)

from . import routes
from . import staff_routes
