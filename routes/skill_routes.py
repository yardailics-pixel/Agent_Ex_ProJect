from flask import Blueprint, request, jsonify, send_file, redirect, url_for
from flask_login import login_required, current_user
from services.skill_service import skill_service
import os
import tempfile
import json

skill = Blueprint('skill', __name__)

@skill.route('/api/skills', methods=['GET'])
@login_required
def get_skills():
    """获取所有可用技能列表"""
    skills = skill_service.get_all_skills()
    return jsonify({'success': True, 'skills': skills})

@skill.route('/api/skills/<skill_id>', methods=['GET'])
@login_required
def get_skill(skill_id):
    """获取单个技能详情"""
    skill_info = skill_service.get_skill_by_id(skill_id)
    if skill_info:
        return jsonify({'success': True, 'skill': skill_info})
    return jsonify({'success': False, 'message': '技能不存在'}), 404

@skill.route('/api/skills/execute/<skill_id>', methods=['POST'])
@login_required
def execute_skill(skill_id):
    """执行技能"""
    data = request.get_json()
    
    if skill_id == 'web_search':
        query = data.get('query', '')
        if not query:
            return jsonify({'success': False, 'message': '查询内容不能为空'}), 400
        result = skill_service.execute_web_search(query)
        return jsonify(result)
    
    elif skill_id == 'database_query':
        query = data.get('query', '')
        db_type = data.get('db_type', 'sqlite')
        db_path = data.get('db_path', None)
        
        if not query:
            return jsonify({'success': False, 'message': '查询内容不能为空'}), 400
        
        result = skill_service.execute_database_query(query, db_type, db_path)
        return jsonify(result)
    
    elif skill_id == 'file_analysis':
        return jsonify({'success': False, 'message': '文件分析需要上传文件，请使用文件上传接口'}), 400
    
    else:
        return jsonify({'success': False, 'message': '未知技能ID'}), 400

@skill.route('/api/skills/test-db-connection', methods=['POST'])
@login_required
def test_db_connection():
    """测试数据库连接"""
    data = request.get_json()
    
    db_type = data.get('db_type', 'sqlite')
    db_path = data.get('db_path', None)
    
    result = skill_service.test_database_connection(db_type, db_path)
    
    return jsonify(result)

@skill.route('/api/skills/execute/file', methods=['POST'])
@login_required
def execute_file_analysis():
    """执行文件分析（支持文件上传）"""
    if 'file' not in request.files:
        return jsonify({'success': False, 'message': '未上传文件'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'success': False, 'message': '文件名不能为空'}), 400
    
    # 验证文件类型
    allowed_extensions = {'xlsx', 'xls', 'docx', 'pdf'}
    file_ext = file.filename.split('.')[-1].lower()
    
    if file_ext not in allowed_extensions:
        return jsonify({'success': False, 'message': '不支持的文件格式，仅支持Excel、Word、PDF'}), 400
    
    # 保存临时文件
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=f'.{file_ext}') as temp_file:
            file.save(temp_file.name)
            temp_path = temp_file.name
        
        # 执行分析
        result = skill_service.execute_file_analysis(temp_path)
        
        # 清理临时文件
        os.unlink(temp_path)
        
        return jsonify(result)
    
    except Exception as e:
        return jsonify({'success': False, 'message': f'文件处理失败: {str(e)}'}), 500

@skill.route('/api/skills/generate-report', methods=['POST'])
@login_required
def generate_report():
    """生成PDF分析报告"""
    data = request.get_json()
    
    if not data or 'analysis_data' not in data:
        return jsonify({'success': False, 'message': '缺少分析数据'}), 400
    
    # 创建临时PDF文件
    with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as temp_file:
        temp_path = temp_file.name
    
    try:
        success = skill_service.generate_pdf_report(data['analysis_data'], temp_path)
        
        if success:
            # 返回文件下载
            return send_file(
                temp_path,
                mimetype='application/pdf',
                as_attachment=True,
                download_name='analysis_report.pdf'
            )
        else:
            os.unlink(temp_path)
            return jsonify({'success': False, 'message': 'PDF生成失败'}), 500
    
    except Exception as e:
        if os.path.exists(temp_path):
            os.unlink(temp_path)
        return jsonify({'success': False, 'message': f'报告生成失败: {str(e)}'}), 500

# 技能中心页面路由已在 app.py 中定义，此处不再重复