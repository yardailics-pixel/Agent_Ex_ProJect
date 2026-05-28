from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin
from cryptography.fernet import Fernet
import base64
import hashlib

db = SQLAlchemy()

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='user')
    encryption_key = db.Column(db.String(255), nullable=True)
    
    chats = db.relationship('Chat', backref='user', lazy=True)
    preferences = db.relationship('UserPreference', backref='user', lazy=True, uselist=False)
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def get_encryption_key(self):
        if not self.encryption_key:
            self.encryption_key = Fernet.generate_key().decode()
            db.session.commit()
        return self.encryption_key.encode()

class Chat(db.Model):
    __tablename__ = 'chats'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    model_id = db.Column(db.Integer, db.ForeignKey('ai_models.id'), nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    
    histories = db.relationship('History', backref='chat', lazy=True)
    memories = db.relationship('ConversationMemory', backref='chat', lazy=True)

class History(db.Model):
    __tablename__ = 'histories'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    chat_id = db.Column(db.Integer, db.ForeignKey('chats.id'), nullable=False)
    role = db.Column(db.String(20), nullable=False)
    content = db.Column(db.Text, nullable=False)
    timestamp = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

class AIModel(db.Model):
    __tablename__ = 'ai_models'
    
    id = db.Column(db.Integer, primary_key=True)
    model_name = db.Column(db.String(100), unique=True, nullable=False)
    display_name = db.Column(db.String(100), nullable=False)
    provider = db.Column(db.String(50), nullable=False)
    api_endpoint = db.Column(db.String(255), nullable=False)
    model_type = db.Column(db.String(50), nullable=False)
    max_tokens = db.Column(db.Integer, default=4096)
    temperature = db.Column(db.Float, default=0.7)
    cost_per_1k_tokens = db.Column(db.Float, default=0.0)
    description = db.Column(db.Text, nullable=True)
    capabilities = db.Column(db.JSON, nullable=True)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    
    chats = db.relationship('Chat', backref='model', lazy=True)
    performances = db.relationship('ModelPerformance', backref='model', lazy=True)

class PromptTemplate(db.Model):
    __tablename__ = 'prompt_templates'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, nullable=True)
    category = db.Column(db.String(50), nullable=True)
    template_content = db.Column(db.Text, nullable=False)
    variables = db.Column(db.JSON, nullable=True)
    is_public = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    versions = db.relationship('PromptVersion', backref='template', lazy=True, order_by='desc(PromptVersion.version_number)')

class PromptVersion(db.Model):
    __tablename__ = 'prompt_versions'
    
    id = db.Column(db.Integer, primary_key=True)
    template_id = db.Column(db.Integer, db.ForeignKey('prompt_templates.id'), nullable=False)
    version_number = db.Column(db.Integer, nullable=False)
    template_content = db.Column(db.Text, nullable=False)
    variables = db.Column(db.JSON, nullable=True)
    change_log = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)

class UserPreference(db.Model):
    __tablename__ = 'user_preferences'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, unique=True)
    default_model_id = db.Column(db.Integer, db.ForeignKey('ai_models.id'), nullable=True)
    theme = db.Column(db.String(20), default='light')
    language = db.Column(db.String(10), default='zh-CN')
    auto_save_memory = db.Column(db.Boolean, default=True)
    memory_retention_days = db.Column(db.Integer, default=30)
    max_memory_items = db.Column(db.Integer, default=100)
    enable_cache = db.Column(db.Boolean, default=True)
    cache_ttl = db.Column(db.Integer, default=3600)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

class ConversationMemory(db.Model):
    __tablename__ = 'conversation_memories'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    chat_id = db.Column(db.Integer, db.ForeignKey('chats.id'), nullable=False)
    memory_type = db.Column(db.String(20), nullable=False)
    content = db.Column(db.Text, nullable=False)
    encrypted_content = db.Column(db.Text, nullable=True)
    memory_metadata = db.Column(db.JSON, nullable=True)
    importance_score = db.Column(db.Float, default=0.5)
    access_count = db.Column(db.Integer, default=0)
    last_accessed_at = db.Column(db.DateTime, nullable=True)
    expires_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    
    def encrypt_content(self, encryption_key):
        if self.content:
            fernet = Fernet(encryption_key)
            self.encrypted_content = fernet.encrypt(self.content.encode()).decode()
    
    def decrypt_content(self, encryption_key):
        if self.encrypted_content:
            fernet = Fernet(encryption_key)
            self.content = fernet.decrypt(self.encrypted_content.encode()).decode()
            return self.content
        return None

class ModelPerformance(db.Model):
    __tablename__ = 'model_performances'
    
    id = db.Column(db.Integer, primary_key=True)
    model_id = db.Column(db.Integer, db.ForeignKey('ai_models.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    response_time = db.Column(db.Float, nullable=False)
    tokens_used = db.Column(db.Integer, nullable=False)
    success = db.Column(db.Boolean, default=True)
    error_message = db.Column(db.Text, nullable=True)
    timestamp = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

class ModelCache(db.Model):
    __tablename__ = 'model_cache'
    
    id = db.Column(db.Integer, primary_key=True)
    cache_key = db.Column(db.String(255), unique=True, nullable=False)
    model_id = db.Column(db.Integer, db.ForeignKey('ai_models.id'), nullable=False)
    request_hash = db.Column(db.String(64), nullable=False)
    response_content = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    expires_at = db.Column(db.DateTime, nullable=False)
    hit_count = db.Column(db.Integer, default=0)
    
    @staticmethod
    def generate_hash(message, model_config):
        hash_input = f"{message}_{model_config.get('temperature', 0.7)}_{model_config.get('max_tokens', 4096)}"
        return hashlib.sha256(hash_input.encode()).hexdigest()
