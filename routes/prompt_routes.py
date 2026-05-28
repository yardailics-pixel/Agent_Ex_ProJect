from flask import jsonify, request
from flask_login import login_required, current_user
from models import db, PromptTemplate, PromptVersion
from services.langchain_service import langchain_integration
from . import auth

@auth.route('/api/prompts', methods=['GET'])
@login_required
def get_prompts():
    try:
        category = request.args.get('category')
        templates = langchain_integration.template_manager.get_user_templates(
            current_user.id, 
            category
        )
        
        result = []
        for template in templates:
            result.append({
                'id': template.id,
                'name': template.name,
                'description': template.description,
                'category': template.category,
                'variables': template.variables,
                'is_public': template.is_public,
                'version_count': len(template.versions),
                'created_at': template.created_at.isoformat(),
                'updated_at': template.updated_at.isoformat()
            })
        
        return jsonify({'templates': result})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@auth.route('/api/prompts', methods=['POST'])
@login_required
def create_prompt():
    try:
        data = request.json
        
        validation = langchain_integration.template_manager.validate_template(
            data.get('template_content', '')
        )
        
        if not validation['valid']:
            return jsonify({
                'error': '模板验证失败',
                'details': validation['errors']
            }), 400
        
        template = langchain_integration.template_manager.create_template(
            user_id=current_user.id,
            name=data['name'],
            description=data.get('description', ''),
            category=data.get('category', 'default'),
            template_content=data['template_content'],
            variables=data.get('variables', []),
            is_public=data.get('is_public', False)
        )
        
        return jsonify({
            'id': template.id,
            'name': template.name,
            'message': '模板创建成功'
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@auth.route('/api/prompts/<int:template_id>', methods=['GET'])
@login_required
def get_prompt(template_id):
    try:
        template = langchain_integration.template_manager.get_template(
            template_id, 
            current_user.id
        )
        
        if not template:
            return jsonify({'error': '模板不存在'}), 404
        
        return jsonify({
            'id': template.id,
            'name': template.name,
            'description': template.description,
            'category': template.category,
            'template_content': template.template_content,
            'variables': template.variables,
            'is_public': template.is_public,
            'created_at': template.created_at.isoformat(),
            'updated_at': template.updated_at.isoformat()
        })
    except PermissionError as e:
        return jsonify({'error': str(e)}), 403
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@auth.route('/api/prompts/<int:template_id>', methods=['PUT'])
@login_required
def update_prompt(template_id):
    try:
        data = request.json
        
        if 'template_content' in data:
            validation = langchain_integration.template_manager.validate_template(
                data['template_content']
            )
            
            if not validation['valid']:
                return jsonify({
                    'error': '模板验证失败',
                    'details': validation['errors']
                }), 400
        
        template = langchain_integration.template_manager.update_template(
            template_id=template_id,
            user_id=current_user.id,
            name=data.get('name'),
            description=data.get('description'),
            category=data.get('category'),
            template_content=data.get('template_content'),
            variables=data.get('variables'),
            change_log=data.get('change_log', '更新模板')
        )
        
        return jsonify({
            'id': template.id,
            'name': template.name,
            'message': '模板更新成功'
        })
    except PermissionError as e:
        return jsonify({'error': str(e)}), 403
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@auth.route('/api/prompts/<int:template_id>', methods=['DELETE'])
@login_required
def delete_prompt(template_id):
    try:
        success = langchain_integration.template_manager.delete_template(
            template_id, 
            current_user.id
        )
        
        if success:
            return jsonify({'message': '模板删除成功'})
        else:
            return jsonify({'error': '模板不存在'}), 404
    except PermissionError as e:
        return jsonify({'error': str(e)}), 403
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@auth.route('/api/prompts/<int:template_id>/versions', methods=['GET'])
@login_required
def get_prompt_versions(template_id):
    try:
        versions = langchain_integration.template_manager.get_template_versions(
            template_id, 
            current_user.id
        )
        
        result = []
        for version in versions:
            result.append({
                'id': version.id,
                'version_number': version.version_number,
                'template_content': version.template_content,
                'variables': version.variables,
                'change_log': version.change_log,
                'created_at': version.created_at.isoformat()
            })
        
        return jsonify({'versions': result})
    except PermissionError as e:
        return jsonify({'error': str(e)}), 403
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@auth.route('/api/prompts/<int:template_id>/versions/<int:version_number>/restore', methods=['POST'])
@login_required
def restore_prompt_version(template_id, version_number):
    try:
        template = langchain_integration.template_manager.restore_version(
            template_id=template_id,
            version_number=version_number,
            user_id=current_user.id,
            change_log=f"恢复到版本 {version_number}"
        )
        
        return jsonify({
            'id': template.id,
            'name': template.name,
            'message': f'已恢复到版本 {version_number}'
        })
    except PermissionError as e:
        return jsonify({'error': str(e)}), 403
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@auth.route('/api/prompts/validate', methods=['POST'])
@login_required
def validate_prompt():
    try:
        data = request.json
        template_content = data.get('template_content', '')
        
        validation = langchain_integration.template_manager.validate_template(
            template_content
        )
        
        return jsonify(validation)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@auth.route('/api/prompts/extract-variables', methods=['POST'])
@login_required
def extract_variables():
    try:
        data = request.json
        template_content = data.get('template_content', '')
        
        variables = langchain_integration.template_manager.extract_variables(
            template_content
        )
        
        return jsonify({'variables': variables})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@auth.route('/api/prompts/<int:template_id>/format', methods=['POST'])
@login_required
def format_prompt(template_id):
    try:
        data = request.json
        variables = data.get('variables', {})
        
        formatted = langchain_integration.create_prompt_chain(
            template_id=template_id,
            user_id=current_user.id,
            variables=variables
        )
        
        return jsonify({'formatted_content': formatted})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@auth.route('/api/prompts/<int:template_id>/export', methods=['GET'])
@login_required
def export_prompt(template_id):
    try:
        export_data = langchain_integration.export_template(
            template_id, 
            current_user.id
        )
        
        return jsonify(export_data)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@auth.route('/api/prompts/import', methods=['POST'])
@login_required
def import_prompt():
    try:
        data = request.json
        
        template = langchain_integration.import_template(
            user_id=current_user.id,
            template_data=data
        )
        
        return jsonify({
            'id': template.id,
            'name': template.name,
            'message': '模板导入成功'
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@auth.route('/api/prompts/categories', methods=['GET'])
@login_required
def get_prompt_categories():
    try:
        categories = langchain_integration.template_manager.get_categories(
            current_user.id
        )
        
        return jsonify({'categories': categories})
    except Exception as e:
        return jsonify({'error': str(e)}), 500