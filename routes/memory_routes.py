from flask import jsonify, request, send_file
from flask_login import login_required, current_user
from models import db, ConversationMemory
from services.memory_manager import memory_manager, context_builder
from . import auth
import json
from io import StringIO
from datetime import datetime

@auth.route('/api/memories', methods=['GET'])
@login_required
def get_memories():
    try:
        chat_id = request.args.get('chat_id', type=int)
        memory_type = request.args.get('memory_type')
        limit = request.args.get('limit', type=int)
        
        if chat_id:
            memories = memory_manager.get_chat_memories(
                chat_id=chat_id,
                user_id=current_user.id,
                memory_type=memory_type
            )
        else:
            memories = memory_manager.get_user_memories(
                user_id=current_user.id,
                memory_type=memory_type,
                limit=limit
            )
        
        result = []
        for memory in memories:
            result.append({
                'id': memory.id,
                'chat_id': memory.chat_id,
                'memory_type': memory.memory_type,
                'content': memory.content,
                'metadata': memory.memory_metadata,
                'importance_score': memory.importance_score,
                'access_count': memory.access_count,
                'last_accessed_at': memory.last_accessed_at.isoformat() if memory.last_accessed_at else None,
                'created_at': memory.created_at.isoformat(),
                'expires_at': memory.expires_at.isoformat()
            })
        
        return jsonify({'memories': result})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@auth.route('/api/memories/<int:memory_id>', methods=['GET'])
@login_required
def get_memory(memory_id):
    try:
        memory = memory_manager.get_memory(memory_id, current_user.id)
        
        if not memory:
            return jsonify({'error': '记忆不存在'}), 404
        
        return jsonify({
            'id': memory.id,
            'chat_id': memory.chat_id,
            'memory_type': memory.memory_type,
            'content': memory.content,
            'metadata': memory.memory_metadata,
            'importance_score': memory.importance_score,
            'access_count': memory.access_count,
            'last_accessed_at': memory.last_accessed_at.isoformat() if memory.last_accessed_at else None,
            'created_at': memory.created_at.isoformat(),
            'expires_at': memory.expires_at.isoformat()
        })
    except PermissionError as e:
        return jsonify({'error': str(e)}), 403
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@auth.route('/api/memories', methods=['POST'])
@login_required
def create_memory():
    try:
        data = request.json
        
        memory = memory_manager.save_memory(
            user_id=current_user.id,
            chat_id=data['chat_id'],
            memory_type=data['memory_type'],
            content=data['content'],
            metadata=data.get('metadata', {}),
            importance_score=data.get('importance_score', 0.5)
        )
        
        return jsonify({
            'id': memory.id,
            'message': '记忆保存成功'
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@auth.route('/api/memories/<int:memory_id>', methods=['PUT'])
@login_required
def update_memory(memory_id):
    try:
        data = request.json
        
        memory = memory_manager.update_memory(
            memory_id=memory_id,
            user_id=current_user.id,
            content=data.get('content'),
            metadata=data.get('metadata'),
            importance_score=data.get('importance_score')
        )
        
        return jsonify({
            'id': memory.id,
            'message': '记忆更新成功'
        })
    except PermissionError as e:
        return jsonify({'error': str(e)}), 403
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@auth.route('/api/memories/<int:memory_id>', methods=['DELETE'])
@login_required
def delete_memory(memory_id):
    try:
        success = memory_manager.delete_memory(memory_id, current_user.id)
        
        if success:
            return jsonify({'message': '记忆删除成功'})
        else:
            return jsonify({'error': '记忆不存在'}), 404
    except PermissionError as e:
        return jsonify({'error': str(e)}), 403
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@auth.route('/api/memories/search', methods=['GET'])
@login_required
def search_memories():
    try:
        query = request.args.get('q', '')
        memory_type = request.args.get('memory_type')
        limit = request.args.get('limit', 10, type=int)
        
        if not query:
            return jsonify({'error': '搜索查询不能为空'}), 400
        
        memories = memory_manager.search_memories(
            user_id=current_user.id,
            query=query,
            memory_type=memory_type,
            limit=limit
        )
        
        result = []
        for memory in memories:
            result.append({
                'id': memory.id,
                'chat_id': memory.chat_id,
                'memory_type': memory.memory_type,
                'content': memory.content,
                'metadata': memory.memory_metadata,
                'importance_score': memory.importance_score,
                'created_at': memory.created_at.isoformat()
            })
        
        return jsonify({'memories': result, 'total': len(result)})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@auth.route('/api/memories/stats', methods=['GET'])
@login_required
def get_memory_stats():
    try:
        stats = memory_manager.get_memory_stats(current_user.id)
        return jsonify(stats)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@auth.route('/api/memories/export', methods=['GET'])
@login_required
def export_memories():
    try:
        chat_id = request.args.get('chat_id', type=int)
        
        export_data = memory_manager.export_memories(
            user_id=current_user.id,
            chat_id=chat_id
        )
        
        json_str = json.dumps(export_data, ensure_ascii=False, indent=2)
        
        return jsonify(export_data)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@auth.route('/api/memories/import', methods=['POST'])
@login_required
def import_memories():
    try:
        data = request.json
        
        chat_id = data.get('chat_id')
        if not chat_id:
            return jsonify({'error': '缺少 chat_id'}), 400
        
        imported_count = memory_manager.import_memories(
            user_id=current_user.id,
            chat_id=chat_id,
            memories_data=data.get('memories', [])
        )
        
        return jsonify({
            'message': f'成功导入 {imported_count} 条记忆',
            'imported_count': imported_count
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@auth.route('/api/memories/cleanup', methods=['POST'])
@login_required
def cleanup_memories():
    try:
        memory_manager._cleanup_old_memories(current_user.id)
        
        return jsonify({'message': '记忆清理完成'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@auth.route('/api/context/build', methods=['POST'])
@login_required
def build_context():
    try:
        data = request.json
        
        context = context_builder.build_context(
            user_id=current_user.id,
            chat_id=data['chat_id'],
            current_message=data['current_message'],
            max_context_length=data.get('max_context_length', 2000)
        )
        
        return jsonify({'context': context})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@auth.route('/api/context/extract-info', methods=['POST'])
@login_required
def extract_key_info():
    try:
        data = request.json
        
        key_info = context_builder.extract_key_information(
            user_id=current_user.id,
            chat_id=data['chat_id'],
            messages=data['messages']
        )
        
        return jsonify({'key_info': key_info})
    except Exception as e:
        return jsonify({'error': str(e)}), 500