from flask import render_template, request, jsonify
from flask_login import login_required, current_user
from models import db, User, History, Chat, UserPreference, ConversationMemory
import requests
import os
from . import auth
from services.model_manager import model_manager
from services.memory_manager import memory_manager, context_builder
from config import Config

@auth.route('/chat')
@login_required
def chat():
    return render_template('index.html')

@auth.route('/api/chat', methods=['POST'])
@login_required
def api_chat():
    try:
        data = request.json
        user_message = data.get('message')
        chat_id = data.get('chat_id')
        model_id = data.get('model_id')
        use_memory = data.get('use_memory', True)
        use_cache = data.get('use_cache', True)

        if not user_message:
            return jsonify({'error': '缺少消息内容'}), 400

        preference = UserPreference.query.filter_by(user_id=current_user.id).first()
        if not preference:
            preference = UserPreference(user_id=current_user.id)
            db.session.add(preference)
            db.session.commit()

        if not model_id:
            model_id = preference.default_model_id

        if not model_id:
            models = model_manager.get_available_models()
            if models:
                model_id = models[0]['id']
            else:
                return jsonify({'error': '没有可用的模型'}), 500

        model = model_manager.get_model_by_id(model_id)
        if not model:
            return jsonify({'error': '指定的模型不存在'}), 404

        if not chat_id:
            new_chat = Chat(user_id=current_user.id, model_id=model_id)
            db.session.add(new_chat)
            db.session.commit()
            chat_id = new_chat.id
        else:
            chat = Chat.query.get(chat_id)
            if chat:
                chat.model_id = model_id
                db.session.commit()

        messages = []

        prompt_template = None
        try:
            from services.langchain_service import prompt_manager
            prompt_template = prompt_manager.get_default_template(current_user.id)
        except:
            pass

        if use_memory and Config.MEMORY_ENABLED:
            context = context_builder.build_context(
                user_id=current_user.id,
                chat_id=chat_id,
                current_message=user_message,
                max_context_length=2000
            )

            if prompt_template:
                template_content = prompt_template.template_content
                if context:
                    template_content = template_content.replace('{context}', context)
                    template_content = template_content.replace('{memory}', context)
                messages.append({
                    'role': 'system',
                    'content': template_content
                })
            elif context:
                messages.append({
                    'role': 'system',
                    'content': f'你是 AI 助手。以下是对话上下文信息：\n{context}\n请基于这些信息回答用户的问题。'
                })
            else:
                messages.append({
                    'role': 'system',
                    'content': 'You are a helpful assistant.'
                })
        else:
            if prompt_template:
                messages.append({
                    'role': 'system',
                    'content': prompt_template.template_content
                })
            else:
                messages.append({
                    'role': 'system',
                    'content': 'You are a helpful assistant.'
                })

        recent_histories = History.query.filter_by(
            chat_id=chat_id,
            user_id=current_user.id
        ).order_by(
            History.timestamp.desc()
        ).limit(10).all()

        recent_histories.reverse()

        for history in recent_histories:
            role = history.role
            if role == 'ai':
                role = 'assistant'
            messages.append({
                'role': role,
                'content': history.content
            })

        messages.append({
            'role': 'user',
            'content': user_message
        })

        try:
            ai_response, response_time, tokens_used = model_manager.call_model(
                model_name=model.model_name,
                messages=messages,
                user_id=current_user.id,
                temperature=model.temperature,
                max_tokens=model.max_tokens,
                use_cache=use_cache and preference.enable_cache
            )
        except Exception as e:
            return jsonify({'error': f'模型调用失败: {str(e)}'}), 500

        user_history = History(
            user_id=current_user.id,
            chat_id=chat_id,
            role='user',
            content=user_message
        )
        ai_history = History(
            user_id=current_user.id,
            chat_id=chat_id,
            role='ai',
            content=ai_response
        )

        db.session.add(user_history)
        db.session.add(ai_history)
        db.session.commit()

        if use_memory and Config.MEMORY_ENABLED and preference.auto_save_memory:
            try:
                key_info = context_builder.extract_key_information(
                    user_id=current_user.id,
                    chat_id=chat_id,
                    messages=[{'role': 'user', 'content': user_message}]
                )

                for info in key_info:
                    memory_manager.save_memory(
                        user_id=current_user.id,
                        chat_id=chat_id,
                        memory_type=info['type'],
                        content=info['content'],
                        importance_score=info['importance'],
                        metadata={'source': 'auto_extract'}
                    )
            except Exception as e:
                print(f"自动保存记忆失败: {str(e)}")

        return jsonify({
            'response': ai_response,
            'chat_id': chat_id,
            'model_id': model_id,
            'model_name': model.display_name,
            'response_time': round(response_time, 2),
            'tokens_used': tokens_used
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@auth.route('/api/history', methods=['GET'])
@login_required
def get_history():
    try:
        chat_id = request.args.get('chat_id')
        if chat_id:
            histories = History.query.filter_by(user_id=current_user.id, chat_id=chat_id).order_by(History.timestamp).all()
        else:
            histories = History.query.filter_by(user_id=current_user.id).order_by(History.timestamp).all()

        history_list = []
        for history in histories:
            history_list.append({
                'id': history.id,
                'chat_id': history.chat_id,
                'role': history.role,
                'content': history.content,
                'timestamp': history.timestamp.isoformat()
            })

        return jsonify({'history': history_list})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@auth.route('/api/chats', methods=['GET'])
@login_required
def get_chats():
    try:
        chats = Chat.query.filter_by(user_id=current_user.id).order_by(Chat.created_at.desc()).all()

        chat_list = []
        for chat in chats:
            first_message = History.query.filter_by(chat_id=chat.id, role='user').first()
            chat_list.append({
                'id': chat.id,
                'created_at': chat.created_at.isoformat(),
                'title': first_message.content[:30] + '...' if first_message else '新对话'
            })

        return jsonify({'chats': chat_list})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@auth.route('/api/chats', methods=['POST'])
@login_required
def create_chat():
    try:
        new_chat = Chat(user_id=current_user.id)
        db.session.add(new_chat)
        db.session.commit()

        histories = History.query.filter_by(user_id=current_user.id, chat_id=None).all()
        for history in histories:
            history.chat_id = new_chat.id
        db.session.commit()

        return jsonify({'chat_id': new_chat.id, 'created_at': new_chat.created_at.isoformat()})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@auth.route('/api/chats/<int:chat_id>', methods=['DELETE'])
@login_required
def delete_chat(chat_id):
    try:
        chat = Chat.query.filter_by(id=chat_id, user_id=current_user.id).first()
        if not chat:
            return jsonify({'error': '对话不存在'}), 404

        History.query.filter_by(chat_id=chat_id).delete()
        ConversationMemory.query.filter_by(chat_id=chat_id).delete()

        db.session.delete(chat)
        db.session.commit()

        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'error': str(e)}), 500
