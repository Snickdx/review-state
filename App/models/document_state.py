from abc import ABC, abstractmethod


class DocumentState(ABC):
    """Abstract base class for document states."""
    
    @abstractmethod
    def submit(self, document):
        """Transition document to submitted state."""
        pass
    
    @abstractmethod
    def request_changes(self, document):
        """Transition document to pending changes state."""
        pass
    
    @abstractmethod
    def approve(self, document):
        """Transition document to approved state."""
        pass
    
    @abstractmethod
    def can_update(self):
        """Check if document can be updated in this state."""
        pass
    
    @abstractmethod
    def can_delete(self):
        """Check if document can be deleted in this state."""
        pass
    
    @abstractmethod
    def get_state_name(self):
        """Get the name of the current state."""
        pass


class CreatedState(DocumentState):
    """State representing a newly created document."""
    
    def submit(self, document):
        """Transition from created to submitted."""
        document._state = SubmittedState()
        return True
    
    def request_changes(self, document):
        """Cannot request changes on a created document."""
        raise ValueError("Cannot request changes on a document that hasn't been submitted yet.")
    
    def approve(self, document):
        """Cannot approve a created document."""
        raise ValueError("Cannot approve a document that hasn't been submitted yet.")
    
    def can_update(self):
        """Documents can be updated in created state."""
        return True
    
    def can_delete(self):
        """Documents can be deleted in created state."""
        return True
    
    def get_state_name(self):
        return "created"


class SubmittedState(DocumentState):
    """State representing a submitted document awaiting review."""
    
    def submit(self, document):
        """Document is already submitted."""
        raise ValueError("Document is already in submitted state.")
    
    def request_changes(self, document):
        """Transition from submitted to pending changes."""
        document._state = PendingChangesState()
        return True
    
    def approve(self, document):
        """Transition from submitted to approved."""
        document._state = ApprovedState()
        return True
    
    def can_update(self):
        """Documents cannot be updated in submitted state."""
        return False
    
    def can_delete(self):
        """Documents cannot be deleted in submitted state."""
        return False
    
    def get_state_name(self):
        return "submitted"


class PendingChangesState(DocumentState):
    """State representing a document that needs changes."""
    
    def submit(self, document):
        """Transition from pending changes back to submitted."""
        document._state = SubmittedState()
        return True
    
    def request_changes(self, document):
        """Document is already in pending changes state."""
        raise ValueError("Document is already in pending changes state.")
    
    def approve(self, document):
        """Cannot approve a document with pending changes."""
        raise ValueError("Cannot approve a document with pending changes. Please resubmit first.")
    
    def can_update(self):
        """Documents can be updated in pending changes state."""
        return True
    
    def can_delete(self):
        """Documents can be deleted in pending changes state."""
        return True
    
    def get_state_name(self):
        return "pending_changes"


class ApprovedState(DocumentState):
    """State representing an approved and published document."""
    
    def submit(self, document):
        """Cannot resubmit an approved document."""
        raise ValueError("Cannot resubmit an approved document.")
    
    def request_changes(self, document):
        """Cannot request changes on an approved document."""
        raise ValueError("Cannot request changes on an approved document.")
    
    def approve(self, document):
        """Document is already approved."""
        raise ValueError("Document is already approved.")
    
    def can_update(self):
        """Documents cannot be updated once approved."""
        return False
    
    def can_delete(self):
        """Documents cannot be deleted once approved."""
        return False
    
    def get_state_name(self):
        return "approved"
