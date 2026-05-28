import time
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Callable
from functools import wraps
from flask import request, g
from models import db, ModelPerformance, AIModel
from config import Config

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class PerformanceMonitor:
    def __init__(self):
        self.enabled = Config.PERFORMANCE_MONITORING
        self.slow_query_threshold = Config.SLOW_QUERY_THRESHOLD
        self.metrics = {}
    
    def record_metric(self, name: str, value: float, tags: Dict = None):
        if not self.enabled:
            return
        
        if name not in self.metrics:
            self.metrics[name] = []
        
        self.metrics[name].append({
            'value': value,
            'timestamp': datetime.utcnow().isoformat(),
            'tags': tags or {}
        })
        
        if len(self.metrics[name]) > 1000:
            self.metrics[name] = self.metrics[name][-1000:]
    
    def get_metrics(self, name: str = None) -> Dict:
        if name:
            if name in self.metrics:
                values = [m['value'] for m in self.metrics[name]]
                return {
                    'name': name,
                    'count': len(values),
                    'min': min(values) if values else 0,
                    'max': max(values) if values else 0,
                    'avg': sum(values) / len(values) if values else 0,
                    'latest': self.metrics[name][-1] if self.metrics[name] else None
                }
            return {}
        else:
            result = {}
            for metric_name in self.metrics:
                result[metric_name] = self.get_metrics(metric_name)
            return result
    
    def clear_metrics(self, name: str = None):
        if name:
            if name in self.metrics:
                del self.metrics[name]
        else:
            self.metrics = {}

class ErrorHandler:
    def __init__(self):
        self.errors = []
        self.max_errors = 1000
    
    def log_error(self, error: Exception, context: Dict = None):
        error_info = {
            'type': type(error).__name__,
            'message': str(error),
            'timestamp': datetime.utcnow().isoformat(),
            'context': context or {}
        }
        
        self.errors.append(error_info)
        
        if len(self.errors) > self.max_errors:
            self.errors = self.errors[-self.max_errors:]
        
        logger.error(f"{error_info['type']}: {error_info['message']}", extra={'context': context})
    
    def get_errors(self, error_type: str = None, limit: int = 100) -> List[Dict]:
        filtered_errors = self.errors
        
        if error_type:
            filtered_errors = [e for e in self.errors if e['type'] == error_type]
        
        return filtered_errors[-limit:]
    
    def get_error_stats(self) -> Dict:
        if not self.errors:
            return {
                'total_errors': 0,
                'by_type': {},
                'recent_24h': 0
            }
        
        by_type = {}
        recent_24h = 0
        cutoff_time = datetime.utcnow() - timedelta(hours=24)
        
        for error in self.errors:
            error_type = error['type']
            by_type[error_type] = by_type.get(error_type, 0) + 1
            
            error_time = datetime.fromisoformat(error['timestamp'])
            if error_time > cutoff_time:
                recent_24h += 1
        
        return {
            'total_errors': len(self.errors),
            'by_type': by_type,
            'recent_24h': recent_24h
        }
    
    def clear_errors(self):
        self.errors = []

def monitor_performance(metric_name: str = None):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            if not performance_monitor.enabled:
                return func(*args, **kwargs)
            
            start_time = time.time()
            try:
                result = func(*args, **kwargs)
                execution_time = time.time() - start_time
                
                name = metric_name or func.__name__
                performance_monitor.record_metric(
                    name=name,
                    value=execution_time,
                    tags={'status': 'success'}
                )
                
                if execution_time > performance_monitor.slow_query_threshold:
                    logger.warning(
                        f"Slow execution detected: {name} took {execution_time:.2f}s"
                    )
                
                return result
            except Exception as e:
                execution_time = time.time() - start_time
                
                name = metric_name or func.__name__
                performance_monitor.record_metric(
                    name=name,
                    value=execution_time,
                    tags={'status': 'error'}
                )
                
                error_handler.log_error(
                    e,
                    context={
                        'function': name,
                        'execution_time': execution_time,
                        'args': str(args),
                        'kwargs': str(kwargs)
                    }
                )
                
                raise
        return wrapper
    return decorator

def track_model_call(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        if not performance_monitor.enabled:
            return func(*args, **kwargs)
        
        model_id = kwargs.get('model_id') or (args[0] if args else None)
        user_id = kwargs.get('user_id') or (args[1] if len(args) > 1 else None)
        
        start_time = time.time()
        success = False
        error_message = None
        tokens_used = 0
        
        try:
            result = func(*args, **kwargs)
            success = True
            
            if isinstance(result, tuple) and len(result) >= 3:
                response, response_time, tokens_used = result
            else:
                response_time = time.time() - start_time
            
            return result
        except Exception as e:
            error_message = str(e)
            response_time = time.time() - start_time
            raise
        finally:
            if model_id and user_id:
                try:
                    performance = ModelPerformance(
                        model_id=model_id,
                        user_id=user_id,
                        response_time=response_time,
                        tokens_used=tokens_used,
                        success=success,
                        error_message=error_message
                    )
                    db.session.add(performance)
                    db.session.commit()
                except Exception as db_error:
                    logger.error(f"Failed to record model performance: {str(db_error)}")
    
    return wrapper

class AlertManager:
    def __init__(self):
        self.alerts = []
        self.alert_rules = {
            'high_error_rate': {
                'threshold': 0.1,
                'window_minutes': 5,
                'enabled': True
            },
            'slow_response_time': {
                'threshold': 10.0,
                'enabled': True
            },
            'low_success_rate': {
                'threshold': 0.8,
                'window_minutes': 10,
                'enabled': True
            }
        }
    
    def check_alerts(self) -> List[Dict]:
        alerts = []
        
        if self.alert_rules['high_error_rate']['enabled']:
            error_rate_alert = self._check_error_rate()
            if error_rate_alert:
                alerts.append(error_rate_alert)
        
        if self.alert_rules['slow_response_time']['enabled']:
            slow_response_alert = self._check_slow_response()
            if slow_response_alert:
                alerts.append(slow_response_alert)
        
        if self.alert_rules['low_success_rate']['enabled']:
            low_success_alert = self._check_low_success_rate()
            if low_success_alert:
                alerts.append(low_success_alert)
        
        return alerts
    
    def _check_error_rate(self) -> Optional[Dict]:
        threshold = self.alert_rules['high_error_rate']['threshold']
        window_minutes = self.alert_rules['high_error_rate']['window_minutes']
        
        cutoff_time = datetime.utcnow() - timedelta(minutes=window_minutes)
        recent_errors = [
            e for e in error_handler.errors
            if datetime.fromisoformat(e['timestamp']) > cutoff_time
        ]
        
        if len(recent_errors) > 0:
            error_rate = len(recent_errors) / window_minutes
            if error_rate > threshold:
                return {
                    'type': 'high_error_rate',
                    'severity': 'warning',
                    'message': f'错误率过高: {error_rate:.2f} errors/min (阈值: {threshold})',
                    'value': error_rate,
                    'threshold': threshold,
                    'timestamp': datetime.utcnow().isoformat()
                }
        
        return None
    
    def _check_slow_response(self) -> Optional[Dict]:
        threshold = self.alert_rules['slow_response_time']['threshold']
        
        for metric_name, metric_data in performance_monitor.metrics.items():
            recent_metrics = [
                m for m in metric_data
                if datetime.fromisoformat(m['timestamp']) > datetime.utcnow() - timedelta(minutes=5)
            ]
            
            if recent_metrics:
                avg_response = sum(m['value'] for m in recent_metrics) / len(recent_metrics)
                if avg_response > threshold:
                    return {
                        'type': 'slow_response_time',
                        'severity': 'warning',
                        'message': f'响应时间过慢: {avg_response:.2f}s (阈值: {threshold}s)',
                        'metric': metric_name,
                        'value': avg_response,
                        'threshold': threshold,
                        'timestamp': datetime.utcnow().isoformat()
                    }
        
        return None
    
    def _check_low_success_rate(self) -> Optional[Dict]:
        threshold = self.alert_rules['low_success_rate']['threshold']
        window_minutes = self.alert_rules['low_success_rate']['window_minutes']
        
        cutoff_time = datetime.utcnow() - timedelta(minutes=window_minutes)
        
        recent_performances = ModelPerformance.query.filter(
            ModelPerformance.timestamp > cutoff_time
        ).all()
        
        if recent_performances:
            success_count = sum(1 for p in recent_performances if p.success)
            success_rate = success_count / len(recent_performances)
            
            if success_rate < threshold:
                return {
                    'type': 'low_success_rate',
                    'severity': 'warning',
                    'message': f'成功率过低: {success_rate:.2%} (阈值: {threshold:.2%})',
                    'value': success_rate,
                    'threshold': threshold,
                    'timestamp': datetime.utcnow().isoformat()
                }
        
        return None

performance_monitor = PerformanceMonitor()
error_handler = ErrorHandler()
alert_manager = AlertManager()