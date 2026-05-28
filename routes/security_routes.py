from flask import jsonify, request, send_file
from flask_login import login_required, current_user
from services.security_service import security_manager
from . import auth
import json
from io import StringIO

@auth.route('/api/security/export', methods=['GET'])
@login_required
def export_user_data():
    try:
        export_data = security_manager.export_user_data(current_user.id)
        
        json_str = json.dumps(export_data, ensure_ascii=False, indent=2)
        
        return jsonify(export_data)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@auth.route('/api/security/delete', methods=['POST'])
@login_required
def delete_user_data():
    try:
        data = request.json
        delete_account = data.get('delete_account', False)
        
        if delete_account:
            if not data.get('confirm'):
                return jsonify({'error': '请确认删除账户'}), 400
        
        deleted_counts = security_manager.delete_user_data(
            current_user.id,
            delete_account=delete_account
        )
        
        if delete_account:
            return jsonify({
                'message': '账户和数据已删除',
                'deleted_counts': deleted_counts
            })
        else:
            return jsonify({
                'message': '数据删除成功',
                'deleted_counts': deleted_counts
            })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@auth.route('/api/security/cleanup', methods=['POST'])
@login_required
def cleanup_expired_data():
    try:
        cleanup_counts = security_manager.cleanup_expired_data(current_user.id)
        
        return jsonify({
            'message': '数据清理完成',
            'cleanup_counts': cleanup_counts
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@auth.route('/api/security/retention', methods=['GET'])
@login_required
def get_data_retention_info():
    try:
        retention_info = security_manager.get_data_retention_info(current_user.id)
        return jsonify(retention_info)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@auth.route('/api/security/sanitize', methods=['POST'])
@login_required
def sanitize_content():
    try:
        data = request.json
        content = data.get('content', '')
        
        sanitized = security_manager.sanitize_prompt_content(content)
        
        return jsonify({
            'original': content,
            'sanitized': sanitized,
            'changes_made': content != sanitized
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500