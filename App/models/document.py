from App.database import db
from .document_state import CreatedState, SubmittedState, PendingChangesState, ApprovedState


class Document(db.Model):
    """Document model with state pattern implementation."""
    
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=True)
    author_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    state_name = db.Column(db.String(50), nullable=False, default='created')
    created_at = db.Column(db.DateTime, nullable=False, server_default=db.func.now())
    updated_at = db.Column(db.DateTime, nullable=False, server_default=db.func.now(), onupdate=db.func.now())
    
    # Relationship to User
    author = db.relationship('User', backref=db.backref('documents', lazy=True))
    
    def __init__(self, title, content, author_id, **kwargs):
        super(Document, self).__init__(**kwargs)
        self.title = title
        self.content = content
        self.author_id = author_id
        self.state_name = 'created'
        self._state = CreatedState()
    
    def _get_state_from_name(self, state_name):
        """Get state object from state name."""
        state_map = {
            'created': CreatedState(),
            'submitted': SubmittedState(),
            'pending_changes': PendingChangesState(),
            'approved': ApprovedState()
        }
        return state_map.get(state_name, CreatedState())
    
    @property
    def state(self):
        """Get current state object, loading from database if needed."""
        if not hasattr(self, '_state') or self._state.get_state_name() != self.state_name:
            self._state = self._get_state_from_name(self.state_name)
        return self._state
    
    
    def can_update(self):
        """Check if document can be updated."""
        return self.state.can_update()
    
    def can_delete(self):
        """Check if document can be deleted."""
        return self.state.can_delete()
    
    def can_user_update(self, user):
        """Check if user can update this document."""
        return user.can_update_document(self)
    
    def can_user_delete(self, user):
        """Check if user can delete this document."""
        return user.can_delete_document(self)
    
    def can_user_submit(self, user):
        """Check if user can submit this document."""
        return user.can_submit_document(self)
    
    def can_user_approve(self, user):
        """Check if user can approve this document."""
        return user.can_approve_document()
    
    def can_user_request_changes(self, user):
        """Check if user can request changes on this document."""
        return user.can_request_changes()
    
    def update(self, title=None, content=None, user=None):
        """Update document content. Raises ValueError if not allowed."""
        if user and not self.can_user_update(user):
            raise PermissionError(f"User '{user.username}' ({user.role}) cannot update this document.")
        
        if not self.can_update():
            raise ValueError(f"Cannot update document in {self.state_name} state.")
        
        if title is not None:
            self.title = title
        if content is not None:
            self.content = content
        
        return True
    
    def delete(self, user=None):
        """Delete document. Raises ValueError if not allowed."""
        if user and not self.can_user_delete(user):
            raise PermissionError(f"User '{user.username}' ({user.role}) cannot delete this document.")
        
        if not self.can_delete():
            raise ValueError(f"Cannot delete document in {self.state_name} state.")
        
        db.session.delete(self)
        return True
    
    def submit(self, user=None):
        """Submit the document for review. Raises PermissionError if user cannot submit."""
        if user and not self.can_user_submit(user):
            raise PermissionError(f"User '{user.username}' ({user.role}) cannot submit this document.")
        
        self.state.submit(self)
        self.state_name = self._state.get_state_name()
        return True
    
    def request_changes(self, user=None):
        """Request changes on the document. Raises PermissionError if user cannot request changes."""
        if user and not self.can_user_request_changes(user):
            raise PermissionError(f"User '{user.username}' ({user.role}) cannot request changes on this document.")
        
        self.state.request_changes(self)
        self.state_name = self._state.get_state_name()
        return True
    
    def approve(self, user=None):
        """Approve and publish the document. Raises PermissionError if user cannot approve."""
        if user and not self.can_user_approve(user):
            raise PermissionError(f"User '{user.username}' ({user.role}) cannot approve this document.")
        
        self.state.approve(self)
        self.state_name = self._state.get_state_name()
        return True
    
    def get_json(self):
        """Get document as JSON representation."""
        return {
            'id': self.id,
            'title': self.title,
            'content': self.content,
            'author_id': self.author_id,
            'author': self.author.get_json() if self.author else None,
            'state': self.state_name,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'can_update': self.can_update(),
            'can_delete': self.can_delete()
        }
    
    def __repr__(self):
        return f'<Document {self.id}: {self.title} ({self.state_name})>'
