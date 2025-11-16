# Document Review System - State Pattern Implementation

This project demonstrates the **State Pattern** applied to a document review and publishing system. Documents progress through a lifecycle: `created` → `submitted` → `pending_changes` → `submitted` → `approved`. The State Pattern encapsulates state-specific behavior, eliminating the need for scattered guard checks throughout the application.

## Table of Contents

- [State Pattern Overview](#state-pattern-overview)
- [Architecture](#architecture)
- [Key Benefits](#key-benefits)
- [State Transitions](#state-transitions)
- [Usage Examples](#usage-examples)
- [Class Diagram](#class-diagram)

---

## State Pattern Overview

The **State Pattern** is a behavioral design pattern that allows an object to alter its behavior when its internal state changes. The object appears to change its class, but in reality, it delegates behavior to state objects.

In this implementation:
- **Document** is the context that maintains a reference to the current state
- **DocumentState** is the abstract state interface
- **CreatedState**, **SubmittedState**, **PendingChangesState**, and **ApprovedState** are concrete state implementations

Each state encapsulates:
- Valid state transitions
- Permissions (can update, can delete)
- State-specific behavior

---

## Architecture

### Core Components

**State Classes** (`App/models/document_state.py`):
- Pure Python classes (not persisted)
- Encapsulate state-specific logic
- Handle state transitions

**Document Model** (`App/models/document.py`):
- SQLAlchemy model (persisted to database)
- Delegates behavior to current state object
- Stores state name as `state_name` column

---

## Key Benefits

### 1. **Elimination of Guard Checks**

**Without State Pattern** (Traditional Approach):
```python
# Scattered throughout controllers, views, and services
def update_document(doc_id, title, content):
    doc = Document.query.get(doc_id)
    
    # Guard check needed here
    if doc.state_name not in ['created', 'pending_changes']:
        raise ValueError("Cannot update document")
    
    doc.title = title
    doc.content = content
    db.session.commit()

def delete_document(doc_id):
    doc = Document.query.get(doc_id)
    
    # Same guard check repeated
    if doc.state_name not in ['created', 'pending_changes']:
        raise ValueError("Cannot delete document")
    
    db.session.delete(doc)
    db.session.commit()

# In API endpoints
@app.route('/api/documents/<id>', methods=['PUT'])
def update_document_api(id):
    doc = Document.query.get(id)
    
    # Guard check duplicated again
    if doc.state_name not in ['created', 'pending_changes']:
        return jsonify({'error': 'Cannot update'}), 403
    
    # ... update logic
```

**With State Pattern** (This Implementation):
```python
# Single source of truth - in the Document model
def update(self, title=None, content=None):
    if not self.can_update():  # Delegates to state
        raise ValueError(f"Cannot update document in {self.state_name} state.")
    # ... update logic

# Controllers/API endpoints - NO guard checks needed
def update_document(doc_id, title, content):
    doc = Document.query.get(doc_id)
    doc.update(title=title, content=content)  # State handles validation
    db.session.commit()

@app.route('/api/documents/<id>', methods=['PUT'])
def update_document_api(id):
    doc = Document.query.get(id)
    try:
        doc.update(title=request.json['title'])
        db.session.commit()
        return jsonify(doc.get_json())
    except ValueError as e:
        return jsonify({'error': str(e)}), 403
```

### 2. **Centralized State Logic**

All state-related logic is encapsulated in state classes:

```python
class CreatedState(DocumentState):
    def can_update(self):
        return True  # Only defined once
    
    def can_delete(self):
        return True  # Only defined once

class SubmittedState(DocumentState):
    def can_update(self):
        return False  # Clear, explicit
    
    def can_delete(self):
        return False
```

### 3. **Easy API Evolution**

When requirements change, you only modify state classes:

```python
# Adding a new state? Just create a new class
class UnderReviewState(DocumentState):
    def can_update(self):
        return False
    
    def can_delete(self):
        return True  # New business rule

# No changes needed in:
# - Controllers
# - API endpoints  
# - Views
# - Services
```

### 4. **Type Safety Through Polymorphism**

The same interface works across all states:

```python
# Works regardless of current state
doc.submit()        # State handles transition logic
doc.can_update()    # State returns appropriate value
doc.can_delete()    # State returns appropriate value
```

---

## State Transitions

The document lifecycle follows this flow:

```
┌─────────┐
│ Created │ ──────submit()──────> ┌──────────┐
└─────────┘                       │Submitted│
     │                            └──────────┘
     │                                  │
     │                                  ├──request_changes()──> ┌──────────────┐
     │                                  │                       │PendingChanges│
     │                                  │                       └──────────────┘
     │                                  │                              │
     │                                  │                              │
     │                                  │                              └──submit()──> ┌──────────┐
     │                                  │                                              │Submitted│
     │                                  │                                              └──────────┘
     │                                  │                                                    │
     │                                  └──────────────────approve()───────────────────────> │
     │                                                                                      │
     │                                                                                      ▼
     │                                                                                ┌──────────┐
     └───────────────────────────────────────────────────────────────────────────────>│ Approved │
                                                                                      └──────────┘
```

### Valid Operations by State

| State | Update | Delete | Submit | Request Changes | Approve |
|-------|--------|--------|--------|-----------------|---------|
| `created` | ✅ | ✅ | ✅ | ❌ | ❌ |
| `submitted` | ❌ | ❌ | ❌ | ✅ | ✅ |
| `pending_changes` | ✅ | ✅ | ✅ | ❌ | ❌ |
| `approved` | ❌ | ❌ | ❌ | ❌ | ❌ |

---

## Usage Examples

### Basic Usage

```python
from App.models import Document, User

# Create a document (starts in 'created' state)
user = User.query.first()
doc = Document(
    title="My Document",
    content="Initial content",
    author_id=user.id
)
db.session.add(doc)
db.session.commit()

# Update in created state (allowed)
doc.update(title="Updated Title", content="New content")

# Submit for review
doc.submit()  # State: created → submitted

# Try to update (will fail)
try:
    doc.update(title="Should Fail")
except ValueError as e:
    print(e)  # "Cannot update document in submitted state."

# Request changes
doc.request_changes()  # State: submitted → pending_changes

# Update again (now allowed)
doc.update(content="Revised content")

# Resubmit
doc.submit()  # State: pending_changes → submitted

# Approve
doc.approve()  # State: submitted → approved
```

### CLI Commands

The project includes comprehensive CLI commands demonstrating the State Pattern:

```bash
# Initialize database
flask init

# Run complete demo workflow
flask document demo

# Individual commands
flask document create "Title" "Content" 1
flask document submit 1
flask document request-changes 1
flask document update 1 "New Title" "New Content"
flask document approve 1
flask document show 1
flask document list
```

---

## Class Diagram

```mermaid
classDiagram
    class DocumentState {
        <<abstract>>
        +submit(document) bool*
        +request_changes(document) bool*
        +approve(document) bool*
        +can_update() bool*
        +can_delete() bool*
        +get_state_name() str*
    }
    
    class CreatedState {
        +submit(document) bool
        +request_changes(document) bool
        +approve(document) bool
        +can_update() bool
        +can_delete() bool
        +get_state_name() str
    }
    
    class SubmittedState {
        +submit(document) bool
        +request_changes(document) bool
        +approve(document) bool
        +can_update() bool
        +can_delete() bool
        +get_state_name() str
    }
    
    class PendingChangesState {
        +submit(document) bool
        +request_changes(document) bool
        +approve(document) bool
        +can_update() bool
        +can_delete() bool
        +get_state_name() str
    }
    
    class ApprovedState {
        +submit(document) bool
        +request_changes(document) bool
        +approve(document) bool
        +can_update() bool
        +can_delete() bool
        +get_state_name() str
    }
    
    class Document {
        <<SQLAlchemy Model>>
        +id: int
        +title: str
        +content: str
        +author_id: int
        +state_name: str
        +created_at: datetime
        +updated_at: datetime
        -_state: DocumentState
        +submit() bool
        +request_changes() bool
        +approve() bool
        +can_update() bool
        +can_delete() bool
        +update(title, content) bool
        +delete() bool
        +get_json() dict
    }
    
    class User {
        <<SQLAlchemy Model>>
        +id: int
        +username: str
        +password: str
    }
    
    DocumentState <|-- CreatedState
    DocumentState <|-- SubmittedState
    DocumentState <|-- PendingChangesState
    DocumentState <|-- ApprovedState
    
    Document "1" --> "1" DocumentState : delegates to
    Document "1" --> "1" User : author_id
    
    note for Document "Persisted to database\nvia SQLAlchemy"
    note for User "Persisted to database\nvia SQLAlchemy"
    note for DocumentState "Pure Python classes\nNOT persisted"
    note for CreatedState "Pure Python classes\nNOT persisted"
    note for SubmittedState "Pure Python classes\nNOT persisted"
    note for PendingChangesState "Pure Python classes\nNOT persisted"
    note for ApprovedState "Pure Python classes\nNOT persisted"
```

### Diagram Legend

- **SQLAlchemy Models** (persisted to database): `Document`, `User`
- **Pure State Classes** (not persisted): `DocumentState`, `CreatedState`, `SubmittedState`, `PendingChangesState`, `ApprovedState`
- **Relationships**: 
  - Document delegates behavior to DocumentState (composition)
  - Document references User via `author_id` (foreign key)

---

## Project Structure

```
App/
├── models/
│   ├── document.py          # Document SQLAlchemy model
│   ├── document_state.py    # State pattern classes (pure Python)
│   └── user.py              # User SQLAlchemy model
├── controllers/             # Business logic
├── views/                   # API endpoints
└── static/                  # Frontend assets

wsgi.py                      # CLI commands with State Pattern demo
```

---

## Key Takeaways

1. **Single Responsibility**: Each state class handles one state's behavior
2. **Open/Closed Principle**: Add new states without modifying existing code
3. **No Guard Checks**: Controllers/APIs don't need state validation logic
4. **Maintainability**: State logic changes in one place
5. **Testability**: Each state can be tested independently
6. **Clear Intent**: Code clearly expresses what operations are valid in each state

---

## Running the Project

```bash
# Install dependencies
pip install -r requirements.txt

# Initialize database
flask init

# Run State Pattern demo
flask document demo

# Start development server
flask run
```

---

## Testing the State Pattern

The CLI includes a comprehensive demo that walks through the entire state lifecycle:

```bash
flask document demo
```

This demonstrates:
- ✅ Creating documents
- ✅ Updating in allowed states
- ✅ State transitions
- ✅ Preventing invalid operations
- ✅ Complete workflow from creation to approval
