from flask import redirect,url_for
from flask import render_template, request, jsonify
from flask_login import login_required, current_user
from models import db, User, Chat, History
from . import auth

@auth.route('/admin')
@login_required
def admin():
    # 检查用户角色是否为 admin
    if current_user.role != 'admin':
        return redirect(url_for('auth.login'))
    
    # 获取所有用户信息
    users = User.query.all()
    return render_template('admin.html', users=users)

@auth.route('/api/users/<int:user_id>/role', methods=['PUT'])
@login_required
def update_user_role(user_id):
    try:
        # 检查当前用户是否为管理员
        if current_user.role != 'admin':
            return jsonify({'error': '权限不足'}), 403
        
        # 查找用户
        user = User.query.get(user_id)
        if not user:
            return jsonify({'error': '用户不存在'}), 404
        
        # 获取新角色
        data = request.json
        new_role = data.get('role')
        if new_role not in ['user', 'admin']:
            return jsonify({'error': '无效的角色'}), 400
        
        # 更新角色
        user.role = new_role
        db.session.commit()
        
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@auth.route('/api/users/<int:user_id>', methods=['DELETE'])
@login_required
def delete_user(user_id):
    try:
        # 检查当前用户是否为管理员
        if current_user.role != 'admin':
            return jsonify({'error': '权限不足'}), 403
        
        # 查找用户
        user = User.query.get(user_id)
        if not user:
            return jsonify({'error': '用户不存在'}), 404
        
        # 不能删除自己
        if user.id == current_user.id:
            return jsonify({'error': '不能删除自己'}), 400
        
        # 删除用户相关的对话和历史记录
        chats = Chat.query.filter_by(user_id=user_id).all()
        for chat in chats:
            History.query.filter_by(chat_id=chat.id).delete()
            db.session.delete(chat)
        
        # 删除用户
        db.session.delete(user)
        db.session.commit()
        
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# --- 在 admin_routes.py 末尾添加 ---
from ultralytics import YOLO
import cv2
import numpy as np
import base64

# 全局变量加载模型
yolo_model = None

def get_yolo_model():
    global yolo_model
    if yolo_model is None:
        # 请确保 car_best.pt 放在项目根目录（和 app.py 同级）
        yolo_model = YOLO(r'./MyModels/best3.pt')
    return yolo_model

@auth.route('/predict_page')
@login_required
def predict_page():
    # 确保 templates/predict.html 文件存在
    return render_template('predict.html')

@auth.route('/api/predict', methods=['POST'])
@login_required
def predict_api():
    try:
        if 'image' not in request.files:
            return jsonify({"success": False, "error": "没有上传图片"}), 400

        file = request.files['image'].read()
        img = cv2.imdecode(np.frombuffer(file, np.uint8), cv2.IMREAD_COLOR)

        results = get_yolo_model().predict(img)
        res_plotted = results[0].plot()

        _, buffer = cv2.imencode('.jpg', res_plotted)
        img_base64 = base64.b64encode(buffer).decode('utf-8')

        return jsonify({
            "success": True,
            "image": f"data:image/jpeg;base64,{img_base64}",
            "count": len(results[0].boxes)
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500