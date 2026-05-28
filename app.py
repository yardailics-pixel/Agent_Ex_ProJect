from flask import Flask, redirect, url_for, jsonify, render_template
from flask_login import LoginManager, login_required
import os
from dotenv import load_dotenv

from models import History, User, db
from routes import auth
from routes.rag_routes import rag
from routes.skill_routes import skill
from config import Config
from services.model_manager import get_model_manager, model_manager

load_dotenv()

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = Config.SQLALCHEMY_DATABASE_URI
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = Config.SQLALCHEMY_TRACK_MODIFICATIONS
app.config['SECRET_KEY'] = Config.SECRET_KEY
app.config['PERMANENT_SESSION_LIFETIME'] = Config.PERMANENT_SESSION_LIFETIME
# 文件上传配置
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024  # 50MB

db.init_app(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'auth.login'

# 在应用上下文中初始化模型管理器
with app.app_context():
    db.create_all()
    # 预热模型管理器（在app context中初始化）
    mm = get_model_manager()
    mm._initialize_models()

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

app.register_blueprint(auth)
app.register_blueprint(rag)
app.register_blueprint(skill)

@app.route('/')
def hello_world():
    return redirect(url_for('auth.login'))

@app.route('/home')
@login_required
def home():
    """功能选择首页"""
    return render_template('home.html')

@app.route('/skills')
@login_required
def skills():
    """技能中心页面"""
    return render_template('skills.html')

# 全局错误处理器
@app.errorhandler(413)
def request_entity_too_large(error):
    return jsonify({'success': False, 'message': '文件大小超过限制（最大50MB）'}), 413

@app.errorhandler(500)
def internal_server_error(error):
    return jsonify({'success': False, 'message': '服务器内部错误'}), 500

@app.errorhandler(Exception)
def handle_exception(error):
    return jsonify({'success': False, 'message': str(error)}), 500

if __name__ == '__main__':
    app.run(debug=True)
