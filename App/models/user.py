from werkzeug.security import check_password_hash, generate_password_hash
from App.database import db

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username =  db.Column(db.String(20), nullable=False, unique=True)
    password = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='author')  # 'admin' or 'author'

    def __init__(self, username, password, role='author'):
        self.username = username
        self.set_password(password)
        self.role = role

    def is_admin(self):
        """Check if user is an admin."""
        return self.role == 'admin'
    
    def is_author(self):
        """Check if user is an author."""
        return self.role == 'author'
    
    def can_create_document(self):
        """Authors can create documents."""
        return self.is_author()
    
    def can_update_document(self, document):
        """Authors can update their own documents (if document allows it)."""
        if not self.is_author():
            return False
        return document.author_id == self.id and document.can_update()
    
    def can_delete_document(self, document):
        """Authors can delete their own documents (if document allows it)."""
        if not self.is_author():
            return False
        return document.author_id == self.id and document.can_delete()
    
    def can_submit_document(self, document):
        """Authors can submit their own documents."""
        if not self.is_author():
            return False
        return document.author_id == self.id
    
    def can_approve_document(self):
        """Admins can approve documents."""
        return self.is_admin()
    
    def can_request_changes(self):
        """Admins can request changes on documents."""
        return self.is_admin()
    
    def can_publish_document(self):
        """Admins can publish (approve) documents."""
        return self.is_admin()

    def get_json(self):
        return{
            'id': self.id,
            'username': self.username,
            'role': self.role,
            'document_count': len(self.documents) if hasattr(self, 'documents') else 0
        }

    def set_password(self, password):
        """Create hashed password."""
        self.password = generate_password_hash(password)
    
    def check_password(self, password):
        """Check hashed password."""
        return check_password_hash(self.password, password)

