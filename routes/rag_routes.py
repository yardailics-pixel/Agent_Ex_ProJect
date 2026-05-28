"""RAG知识库路由"""
import os
import json
from flask import Blueprint, render_template, request, jsonify, redirect, url_for, current_app
from flask_login import login_required, current_user

from services.rag_service import rag_service
from models import db
from rag_models import Document, DocumentChunk

rag = Blueprint('rag', __name__)

# 允许的文件类型
ALLOWED_EXTENSIONS = {'txt', 'docx', 'pdf'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@rag.route('/knowledge')
@login_required
def knowledge():
    """知识库主界面"""
    documents = rag_service.get_document_list(current_user.id)
    return render_template('knowledge.html', documents=documents)

@rag.route('/api/documents', methods=['GET'])
@login_required
def get_documents():
    """获取文档列表"""
    documents = rag_service.get_document_list(current_user.id)
    return jsonify({'success': True, 'documents': documents})

@rag.route('/api/documents', methods=['POST'])
@login_required
def upload_document():
    """上传文档"""
    if 'file' not in request.files:
        return jsonify({'success': False, 'message': '未选择文件'}), 400
    
    file = request.files['file']
    
    if file.filename == '':
        return jsonify({'success': False, 'message': '未选择文件'}), 400
    
    if file and allowed_file(file.filename):
        try:
            # 直接处理文件对象，避免 Windows 文件锁定问题
            file_type = file.filename.split('.')[-1].lower()
            text = ''
            
            if file_type == 'txt':
                text = file.read().decode('utf-8')
            elif file_type == 'docx':
                from docx import Document as DocxDocument
                from io import BytesIO
                import traceback
                try:
                    file_data = file.read()
                    print(f"docx文件大小: {len(file_data)} bytes")
                    if len(file_data) == 0:
                        raise Exception("文件为空")
                    doc = DocxDocument(BytesIO(file_data))
                    text = '\n'.join([para.text for para in doc.paragraphs])
                    print(f"成功提取docx文本，长度: {len(text)}")
                except Exception as e:
                    print(f"docx解析错误: {str(e)}")
                    traceback.print_exc()
                    raise
            elif file_type == 'pdf':
                from io import BytesIO
                try:
                    from PyPDF2 import PdfReader
                    reader = PdfReader(BytesIO(file.read()))
                    for page in reader.pages:
                        page_text = page.extract_text()
                        if page_text:
                            text += page_text + '\n'
                except ImportError:
                    try:
                        import pdfplumber
                        with pdfplumber.open(BytesIO(file.read())) as pdf:
                            for page in pdf.pages:
                                page_text = page.extract_text()
                                if page_text:
                                    text += page_text + '\n'
                    except ImportError:
                        raise Exception("未安装 PDF 处理库")
            
            # 创建文档记录
            document = Document(
                user_id=current_user.id,
                title=file.filename,
                filename=file.filename,
                file_type=file_type,
                file_path='',
                content=text,
                status='uploaded',
                word_count=len(text)
            )
            db.session.add(document)
            db.session.commit()
            
            # 切分文本并向量化
            chunks = rag_service.split_text_into_chunks(text)
            for i, chunk_content in enumerate(chunks):
                chunk = DocumentChunk(
                    document_id=document.id,
                    chunk_index=i,
                    content=chunk_content,
                    token_count=len(chunk_content)
                )
                embedding = rag_service.generate_embedding(chunk_content)
                rag_service.store_embedding(chunk, embedding)
                db.session.add(chunk)
            
            document.chunk_count = len(chunks)
            document.status = 'indexed'
            db.session.commit()
            
            return jsonify({'success': True, 'document': document.to_dict()})
        except Exception as e:
            return jsonify({'success': False, 'message': str(e)}), 500
    
    return jsonify({'success': False, 'message': '不支持的文件类型'}), 400

@rag.route('/api/documents/<int:document_id>', methods=['GET'])
@login_required
def get_document(document_id):
    """获取单个文档详情"""
    document = rag_service.get_document_by_id(current_user.id, document_id)
    if not document:
        return jsonify({'success': False, 'message': '文档不存在'}), 404
    
    return jsonify({'success': True, 'document': document.to_dict()})

@rag.route('/api/documents/<int:document_id>', methods=['PUT'])
@login_required
def update_document(document_id):
    """更新文档信息"""
    data = request.get_json()
    title = data.get('title')
    
    if not title:
        return jsonify({'success': False, 'message': '标题不能为空'}), 400
    
    document = rag_service.update_document(current_user.id, document_id, title)
    if not document:
        return jsonify({'success': False, 'message': '文档不存在'}), 404
    
    return jsonify({'success': True, 'document': document.to_dict()})

@rag.route('/api/documents/<int:document_id>', methods=['DELETE'])
@login_required
def delete_document(document_id):
    """删除文档"""
    success = rag_service.delete_document(current_user.id, document_id)
    if not success:
        return jsonify({'success': False, 'message': '文档不存在'}), 404
    
    return jsonify({'success': True, 'message': '删除成功'})

@rag.route('/api/documents/batch', methods=['DELETE'])
@login_required
def batch_delete_documents():
    """批量删除文档"""
    data = request.get_json()
    document_ids = data.get('document_ids', [])
    
    if not document_ids:
        return jsonify({'success': False, 'message': '未选择文档'}), 400
    
    deleted_count = 0
    for doc_id in document_ids:
        if rag_service.delete_document(current_user.id, doc_id):
            deleted_count += 1
    
    return jsonify({
        'success': True, 
        'message': f'成功删除 {deleted_count} 个文档',
        'deleted_count': deleted_count
    })

@rag.route('/api/search', methods=['POST'])
@login_required
def search():
    """检索文档"""
    data = request.get_json()
    query = data.get('query', '')
    top_k = data.get('top_k', 5)
    
    if not query.strip():
        return jsonify({'success': False, 'message': '查询内容不能为空'}), 400
    
    results = rag_service.search_documents(current_user.id, query, top_k)
    return jsonify({'success': True, 'results': results})

@rag.route('/api/qa', methods=['POST'])
@login_required
def qa():
    """RAG问答接口 - 支持检索失败时的备用回答机制"""
    data = request.get_json()
    query = data.get('query', '')
    model_id = data.get('model_id')
    
    # 相似度阈值配置
    SIMILARITY_THRESHOLD = 0.3  # 相似度低于此阈值视为检索失败
    
    if not query.strip():
        return jsonify({'success': False, 'message': '查询内容不能为空'}), 400
    
    from services.model_manager import get_model_manager
    mm = get_model_manager()
    
    # 获取指定模型或默认模型
    model = None
    if model_id:
        model = mm.get_model_by_id(model_id)
    
    if not model:
        user_prefs = current_user.preferences
        if user_prefs and user_prefs.get('default_model_id'):
            model = mm.get_model_by_id(user_prefs['default_model_id'])
    
    if not model:
        models = mm.get_all_models()
        if models:
            model = models[0]
    
    if not model:
        return jsonify({'success': False, 'message': '未找到可用模型'}), 500
    
    # 1. 检索相关文档
    search_results = rag_service.search_documents(current_user.id, query, top_k=5)
    
    # 2. 判断检索结果
    use_rag = True
    rag_fallback_reason = None
    
    if not search_results:
        use_rag = False
        rag_fallback_reason = '检索结果为空'
        print(f"[RAG DEBUG] 查询: '{query}' - 检索结果为空，将使用基础模型回答")
    else:
        # 检查相似度评分
        avg_similarity = sum(result.get('similarity', 0) for result in search_results) / len(search_results)
        print(f"[RAG DEBUG] 查询: '{query}' - 平均相似度: {avg_similarity:.4f}")
        
        if avg_similarity < SIMILARITY_THRESHOLD:
            use_rag = False
            rag_fallback_reason = f'相似度低于阈值 ({avg_similarity:.4f} < {SIMILARITY_THRESHOLD})'
            print(f"[RAG DEBUG] 查询: '{query}' - 相似度 {avg_similarity:.4f} 低于阈值 {SIMILARITY_THRESHOLD}，将使用基础模型回答")
    
    try:
        if use_rag:
            # 使用RAG增强模式
            context = rag_service.build_context(search_results)
            prompt = f"""
基于以下参考文档内容回答用户问题。

参考文档：
{context}

用户问题：
{query}

要求：
1. 仅使用参考文档中的信息进行回答
2. 如果参考文档中没有相关信息，请说明"知识库中未找到相关信息"
3. 回答要简洁明了，直接针对问题
4. 引用文档中的具体内容
"""
            messages = [{'role': 'user', 'content': prompt}]
            response, _, _ = mm.call_model(model.model_name, messages, current_user.id)
            
            return jsonify({
                'success': True,
                'answer': response,
                'sources': search_results,
                'context': context,
                'rag_mode': True,
                'similarity': search_results[0].get('similarity') if search_results else None
            })
        else:
            # 使用基础模型模式
            prompt = f"""
请回答以下问题。如果无法回答或不确定，请明确说明。

问题：
{query}

要求：
1. 回答要准确、简洁
2. 如果不知道答案，请说"我无法回答这个问题"
3. 不要编造信息
"""
            messages = [{'role': 'user', 'content': prompt}]
            response, _, _ = mm.call_model(model.model_name, messages, current_user.id)
            
            # 在回答前添加标识
            enhanced_response = f"根据我的知识库理解：{response}"
            
            return jsonify({
                'success': True,
                'answer': enhanced_response,
                'sources': [],
                'context': '',
                'rag_mode': False,
                'fallback_reason': rag_fallback_reason,
                'similarity': None
            })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'模型调用失败: {str(e)}'
        }), 500