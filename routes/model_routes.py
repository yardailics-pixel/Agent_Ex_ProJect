from flask import jsonify, request
from flask_login import login_required, current_user
from models import db, AIModel, UserPreference
from services.model_manager import model_manager
from . import auth

@auth.route('/api/models', methods=['GET'])
@login_required
def get_models():
    try:
        models = model_manager.get_available_models()
        return jsonify({'models': models})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@auth.route('/api/models/<int:model_id>', methods=['GET'])
@login_required
def get_model(model_id):
    try:
        model = model_manager.get_model_by_id(model_id)
        if not model:
            return jsonify({'error': '模型不存在'}), 404
        
        return jsonify({
            'id': model.id,
            'name': model.model_name,
            'display_name': model.display_name,
            'provider': model.provider,
            'description': model.description,
            'capabilities': model.capabilities,
            'max_tokens': model.max_tokens,
            'temperature': model.temperature,
            'cost_per_1k_tokens': model.cost_per_1k_tokens
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@auth.route('/api/models/<int:model_id>/performance', methods=['GET'])
@login_required
def get_model_performance(model_id):
    try:
        from models import ModelPerformance
        
        performances = ModelPerformance.query.filter_by(
            model_id=model_id,
            user_id=current_user.id
        ).order_by(
            ModelPerformance.timestamp.desc()
        ).limit(100).all()
        
        performance_data = []
        for perf in performances:
            performance_data.append({
                'response_time': perf.response_time,
                'tokens_used': perf.tokens_used,
                'success': perf.success,
                'error_message': perf.error_message,
                'timestamp': perf.timestamp.isoformat()
            })
        
        avg_response_time = sum(p['response_time'] for p in performance_data) / len(performance_data) if performance_data else 0
        success_rate = sum(1 for p in performance_data if p['success']) / len(performance_data) * 100 if performance_data else 100
        
        return jsonify({
            'performances': performance_data,
            'stats': {
                'avg_response_time': round(avg_response_time, 2),
                'success_rate': round(success_rate, 2),
                'total_calls': len(performance_data)
            }
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@auth.route('/api/cache/stats', methods=['GET'])
@login_required
def get_cache_stats():
    try:
        stats = model_manager.get_cache_stats()
        return jsonify(stats)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@auth.route('/api/cache/clear', methods=['POST'])
@login_required
def clear_cache():
    try:
        model_id = request.json.get('model_id') if request.json else None
        model_manager.clear_cache(model_id)
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@auth.route('/api/preferences', methods=['GET'])
@login_required
def get_preferences():
    try:
        preference = UserPreference.query.filter_by(user_id=current_user.id).first()
        if not preference:
            preference = UserPreference(user_id=current_user.id)
            db.session.add(preference)
            db.session.commit()
        
        return jsonify({
            'default_model_id': preference.default_model_id,
            'theme': preference.theme,
            'language': preference.language,
            'auto_save_memory': preference.auto_save_memory,
            'memory_retention_days': preference.memory_retention_days,
            'max_memory_items': preference.max_memory_items,
            'enable_cache': preference.enable_cache,
            'cache_ttl': preference.cache_ttl
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@auth.route('/api/preferences', methods=['PUT'])
@login_required
def update_preferences():
    try:
        data = request.json
        
        preference = UserPreference.query.filter_by(user_id=current_user.id).first()
        if not preference:
            preference = UserPreference(user_id=current_user.id)
            db.session.add(preference)
        
        if 'default_model_id' in data:
            preference.default_model_id = data['default_model_id']
        if 'theme' in data:
            preference.theme = data['theme']
        if 'language' in data:
            preference.language = data['language']
        if 'auto_save_memory' in data:
            preference.auto_save_memory = data['auto_save_memory']
        if 'memory_retention_days' in data:
            preference.memory_retention_days = data['memory_retention_days']
        if 'max_memory_items' in data:
            preference.max_memory_items = data['max_memory_items']
        if 'enable_cache' in data:
            preference.enable_cache = data['enable_cache']
        if 'cache_ttl' in data:
            preference.cache_ttl = data['cache_ttl']
        
        db.session.commit()
        
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'error': str(e)}), 500