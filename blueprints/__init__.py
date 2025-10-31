from flask import Blueprint

# 创建蓝图
admin_bp = Blueprint('admin', __name__, url_prefix='/admin')
user_bp = Blueprint('user', __name__, url_prefix='/user')

# 导入路由
from .admin.routes import *
from .user.routes import * 