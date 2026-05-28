from flask import render_template, redirect, url_for, request, flash
from flask_login import login_user, logout_user, login_required
from models import db, User
from . import auth

@auth.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        try:
            username = request.form.get('username')
            password = request.form.get('password')
            
            user = User.query.filter_by(username=username).first()
            if user and user.check_password(password):
                login_user(user)
                # 登录成功后重定向到功能选择界面
                return redirect(url_for('auth.dashboard'))
            else:
                flash('用户名或密码错误')
        except Exception as e:
            flash(f'登录失败: {str(e)}')
    
    return render_template('login.html')

@auth.route('/dashboard')
@login_required
def dashboard():
    """功能选择界面"""
    return render_template('dashboard.html')

@auth.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        try:
            username = request.form.get('username')
            password = request.form.get('password')
            
            # 检查用户名是否已存在
            existing_user = User.query.filter_by(username=username).first()
            if existing_user:
                flash('用户名已存在')
                return redirect(url_for('auth.register'))
            
            # 创建新用户
            new_user = User(username=username, role='user')
            new_user.set_password(password)
            db.session.add(new_user)
            db.session.commit()
            
            flash('注册成功，请登录')
            return redirect(url_for('auth.login'))
        except Exception as e:
            flash(f'注册失败: {str(e)}')
            return redirect(url_for('auth.register'))
    
    return render_template('register.html')

@auth.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('auth.login'))
