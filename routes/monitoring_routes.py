from flask import jsonify, request
from flask_login import login_required, current_user
from datetime import datetime
from services.monitoring_service import performance_monitor, error_handler, alert_manager
from models import db, ModelPerformance, AIModel
from . import auth

@auth.route('/api/monitoring/metrics', methods=['GET'])
@login_required
def get_metrics():
    try:
        metric_name = request.args.get('name')
        metrics = performance_monitor.get_metrics(metric_name)
        return jsonify(metrics)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@auth.route('/api/monitoring/errors', methods=['GET'])
@login_required
def get_errors():
    try:
        error_type = request.args.get('type')
        limit = request.args.get('limit', 100, type=int)
        errors = error_handler.get_errors(error_type, limit)
        return jsonify({'errors': errors})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@auth.route('/api/monitoring/errors/stats', methods=['GET'])
@login_required
def get_error_stats():
    try:
        stats = error_handler.get_error_stats()
        return jsonify(stats)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@auth.route('/api/monitoring/alerts', methods=['GET'])
@login_required
def get_alerts():
    try:
        alerts = alert_manager.check_alerts()
        return jsonify({'alerts': alerts})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@auth.route('/api/monitoring/model-performance', methods=['GET'])
@login_required
def get_model_performance_summary():
    try:
        models = AIModel.query.filter_by(is_active=True).all()
        summary = []
        
        for model in models:
            performances = ModelPerformance.query.filter_by(model_id=model.id).all()
            
            if performances:
                avg_response_time = sum(p.response_time for p in performances) / len(performances)
                avg_tokens = sum(p.tokens_used for p in performances) / len(performances)
                success_rate = sum(1 for p in performances if p.success) / len(performances)
                
                summary.append({
                    'model_id': model.id,
                    'model_name': model.display_name,
                    'total_calls': len(performances),
                    'avg_response_time': round(avg_response_time, 2),
                    'avg_tokens': round(avg_tokens, 2),
                    'success_rate': round(success_rate, 2),
                    'error_count': sum(1 for p in performances if not p.success)
                })
        
        return jsonify({'summary': summary})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@auth.route('/api/monitoring/health', methods=['GET'])
@login_required
def health_check():
    try:
        from config import Config
        
        health_status = {
            'status': 'healthy',
            'timestamp': datetime.utcnow().isoformat(),
            'services': {
                'database': 'healthy',
                'cache': 'enabled' if Config.CACHE_ENABLED else 'disabled',
                'memory': 'enabled' if Config.MEMORY_ENABLED else 'disabled',
                'monitoring': 'enabled' if Config.PERFORMANCE_MONITORING else 'disabled'
            },
            'alerts': alert_manager.check_alerts()
        }
        
        try:
            db.session.execute(db.text('SELECT 1'))
        except Exception as e:
            health_status['services']['database'] = f'unhealthy: {str(e)}'
            health_status['status'] = 'degraded'
        
        return jsonify(health_status)
    except Exception as e:
        return jsonify({
            'status': 'unhealthy',
            'error': str(e)
        }), 500