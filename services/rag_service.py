"""RAG核心服务 - 文档处理、向量化、检索"""
import os
import re
import json
from datetime import datetime
from typing import List, Dict, Optional, Tuple

os.environ['HF_HUB_URL'] = 'https://hf-mirror.com'

from docx import Document as DocxDocument

PDF_BACKEND = None
try:
    from PyPDF2 import PdfReader
    PDF_BACKEND = 'pypdf2'
except ImportError:
    try:
        import pdfplumber
        PDF_BACKEND = 'pdfplumber'
    except ImportError:
        PDF_BACKEND = None

from sentence_transformers import SentenceTransformer, util
import torch

from models import db
from rag_models import Document, DocumentChunk, SearchHistory

class RAGService:
    def __init__(self):
        self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
        self.chunk_size = 512
        self.chunk_overlap = 50
        self.device = 'cuda' if torch.cuda.is_available() else 'cpu'
        self.embedding_model.to(self.device)
        
    def extract_text_from_file(self, file_path: str, file_type: str) -> str:
        """从文件中提取文本内容"""
        try:
            if file_type == 'txt':
                with open(file_path, 'r', encoding='utf-8') as f:
                    return f.read()
            elif file_type == 'docx':
                doc = DocxDocument(file_path)
                return '\n'.join([para.text for para in doc.paragraphs])
            elif file_type == 'pdf':
                if PDF_BACKEND == 'pypdf2':
                    text = ''
                    reader = PdfReader(file_path)
                    for page in reader.pages:
                        page_text = page.extract_text()
                        if page_text:
                            text += page_text + '\n'
                    return text
                elif PDF_BACKEND == 'pdfplumber':
                    text = ''
                    with pdfplumber.open(file_path) as pdf:
                        for page in pdf.pages:
                            page_text = page.extract_text()
                            if page_text:
                                text += page_text + '\n'
                    return text
                else:
                    raise Exception("未安装 PDF 处理库，请运行: pip install PyPDF2")
            else:
                raise ValueError(f"不支持的文件类型: {file_type}")
        except Exception as e:
            raise Exception(f"文件解析失败: {str(e)}")
    
    def split_text_into_chunks(self, text: str) -> List[str]:
        """将文本切分为固定大小的块"""
        chunks = []
        sentences = re.split(r'(?<=[。！？])', text)
        
        current_chunk = ''
        current_length = 0
        
        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence:
                continue
            
            sentence_tokens = len(sentence)
            
            if current_length + sentence_tokens > self.chunk_size and current_chunk:
                chunks.append(current_chunk.strip())
                # 保留重叠部分
                overlap = self.chunk_overlap
                current_chunk = current_chunk[-overlap:] + sentence if overlap > 0 else sentence
                current_length = len(current_chunk)
            else:
                current_chunk += sentence
                current_length += sentence_tokens
        
        if current_chunk:
            chunks.append(current_chunk.strip())
        
        return chunks
    
    def generate_embedding(self, text: str) -> List[float]:
        """生成文本的向量表示"""
        embedding = self.embedding_model.encode(text, convert_to_tensor=False)
        return embedding.tolist()
    
    def store_embedding(self, chunk: DocumentChunk, embedding: List[float]):
        """存储向量化数据到数据库"""
        import numpy as np
        chunk.embedding = np.array(embedding, dtype=np.float32).tobytes()
    
    def load_embedding(self, chunk: DocumentChunk) -> Optional[List[float]]:
        """从数据库加载向量化数据"""
        if chunk.embedding:
            import numpy as np
            return np.frombuffer(chunk.embedding, dtype=np.float32).tolist()
        return None
    
    def process_document(self, user_id: int, file_path: str, filename: str) -> Document:
        """处理上传的文档：提取文本、切分、向量化"""
        file_type = filename.split('.')[-1].lower()
        
        # 提取文本
        text = self.extract_text_from_file(file_path, file_type)
        
        # 创建文档记录
        document = Document(
            user_id=user_id,
            title=filename,
            filename=filename,
            file_type=file_type,
            file_path=file_path,
            content=text,
            status='uploaded',
            word_count=len(text)
        )
        db.session.add(document)
        db.session.commit()
        
        # 切分文本
        chunks = self.split_text_into_chunks(text)
        
        # 向量化并存储
        for i, chunk_content in enumerate(chunks):
            chunk = DocumentChunk(
                document_id=document.id,
                chunk_index=i,
                content=chunk_content,
                token_count=len(chunk_content)
            )
            
            # 生成并存储向量
            embedding = self.generate_embedding(chunk_content)
            self.store_embedding(chunk, embedding)
            
            db.session.add(chunk)
        
        document.chunk_count = len(chunks)
        document.status = 'indexed'
        db.session.commit()
        
        return document
    
    def process_document_from_fileobj(self, user_id: int, file_obj) -> Document:
        """直接从文件对象处理文档，避免 Windows 文件锁定问题"""
        filename = file_obj.filename
        file_type = filename.split('.')[-1].lower()
        
        # 直接从文件对象读取内容
        text = self.extract_text_from_fileobj(file_obj, file_type)
        
        # 创建文档记录（不保存文件到磁盘）
        document = Document(
            user_id=user_id,
            title=filename,
            filename=filename,
            file_type=file_type,
            file_path='',
            content=text,
            status='uploaded',
            word_count=len(text)
        )
        db.session.add(document)
        db.session.commit()
        
        # 切分文本
        chunks = self.split_text_into_chunks(text)
        
        # 向量化并存储
        for i, chunk_content in enumerate(chunks):
            chunk = DocumentChunk(
                document_id=document.id,
                chunk_index=i,
                content=chunk_content,
                token_count=len(chunk_content)
            )
            
            # 生成并存储向量
            embedding = self.generate_embedding(chunk_content)
            self.store_embedding(chunk, embedding)
            
            db.session.add(chunk)
        
        document.chunk_count = len(chunks)
        document.status = 'indexed'
        db.session.commit()
        
        return document
    
    def extract_text_from_fileobj(self, file_obj, file_type: str) -> str:
        """从文件对象中提取文本内容"""
        try:
            if file_type == 'txt':
                return file_obj.read().decode('utf-8')
            elif file_type == 'docx':
                from io import BytesIO
                doc = DocxDocument(BytesIO(file_obj.read()))
                return '\n'.join([para.text for para in doc.paragraphs])
            elif file_type == 'pdf':
                from io import BytesIO
                if PDF_BACKEND == 'pypdf2':
                    text = ''
                    reader = PdfReader(BytesIO(file_obj.read()))
                    for page in reader.pages:
                        page_text = page.extract_text()
                        if page_text:
                            text += page_text + '\n'
                    return text
                elif PDF_BACKEND == 'pdfplumber':
                    text = ''
                    with pdfplumber.open(BytesIO(file_obj.read())) as pdf:
                        for page in pdf.pages:
                            page_text = page.extract_text()
                            if page_text:
                                text += page_text + '\n'
                    return text
                else:
                    raise Exception("未安装 PDF 处理库")
            else:
                raise ValueError(f"不支持的文件类型: {file_type}")
        except Exception as e:
            raise Exception(f"文件解析失败: {str(e)}")
    
    def search_documents(self, user_id: int, query: str, top_k: int = 5) -> List[Dict]:
        """在知识库中检索相关文档块"""
        # 生成查询向量
        query_embedding = self.generate_embedding(query)
        
        # 获取用户所有已索引的文档块
        chunks = DocumentChunk.query.join(Document).filter(
            Document.user_id == user_id,
            Document.status == 'indexed'
        ).all()
        
        if not chunks:
            return []
        
        # 计算相似度
        scores = []
        for chunk in chunks:
            chunk_embedding = self.load_embedding(chunk)
            if chunk_embedding:
                similarity = util.cos_sim(
                    torch.tensor(query_embedding), 
                    torch.tensor(chunk_embedding)
                ).item()
                scores.append((chunk, similarity))
        
        # 按相似度排序
        scores.sort(key=lambda x: x[1], reverse=True)
        
        # 返回top_k结果
        results = []
        for chunk, similarity in scores[:top_k]:
            results.append({
                'chunk_id': chunk.id,
                'document_id': chunk.document_id,
                'document_title': chunk.document.title,
                'content': chunk.content,
                'similarity': round(similarity, 4),
                'chunk_index': chunk.chunk_index
            })
        
        # 保存检索历史
        search_history = SearchHistory(
            user_id=user_id,
            query=query,
            results=results,
            result_count=len(results)
        )
        db.session.add(search_history)
        db.session.commit()
        
        return results
    
    def build_context(self, search_results: List[Dict], max_tokens: int = 2048) -> str:
        """构建检索结果上下文"""
        context = ""
        total_tokens = 0
        
        for result in search_results:
            content = result['content']
            tokens = len(content)
            
            if total_tokens + tokens > max_tokens:
                break
            
            context += f"【来源: {result['document_title']}】\n{content}\n\n"
            total_tokens += tokens
        
        return context.strip()
    
    def get_document_list(self, user_id: int) -> List[Dict]:
        """获取用户的文档列表"""
        documents = Document.query.filter_by(user_id=user_id).order_by(Document.created_at.desc()).all()
        return [doc.to_dict() for doc in documents]
    
    def get_document_by_id(self, user_id: int, document_id: int) -> Optional[Document]:
        """获取单个文档"""
        return Document.query.filter_by(user_id=user_id, id=document_id).first()
    
    def delete_document(self, user_id: int, document_id: int) -> bool:
        """删除文档及其所有块"""
        document = self.get_document_by_id(user_id, document_id)
        if not document:
            return False
        
        # 删除相关的文档块
        DocumentChunk.query.filter_by(document_id=document_id).delete()
        
        # 删除文档文件
        if document.file_path and os.path.exists(document.file_path):
            os.remove(document.file_path)
        
        # 删除文档记录
        db.session.delete(document)
        db.session.commit()
        
        return True
    
    def update_document(self, user_id: int, document_id: int, title: str) -> Optional[Document]:
        """更新文档标题"""
        document = self.get_document_by_id(user_id, document_id)
        if not document:
            return None
        
        document.title = title
        db.session.commit()
        return document

# 全局RAG服务实例
rag_service = RAGService()