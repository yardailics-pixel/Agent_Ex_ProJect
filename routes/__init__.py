from flask import Blueprint

# 创建蓝图
auth = Blueprint('auth', __name__)

# 导入路由
from . import auth_routes
from . import chat_routes
from . import admin_routes
from . import model_routes
from . import prompt_routes
from . import memory_routes
from . import security_routes
from . import monitoring_routes

