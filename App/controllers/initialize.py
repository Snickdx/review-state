from .user import create_user
from App.database import db
from App.models import User, Document


def initialize():
    db.drop_all()
    db.create_all()
    
    # Create default users (mix of admins and authors)
    print("Creating default users...")
    admin1 = create_user('admin', 'adminpass', role='admin')
    admin2 = create_user('supervisor', 'superpass', role='admin')
    author1 = create_user('alice', 'alicepass', role='author')
    author2 = create_user('bob', 'bobpass', role='author')
    author3 = create_user('charlie', 'charliepass', role='author')
    author4 = create_user('diana', 'dianapass', role='author')
    
    print(f"Created admins: {admin1.username}, {admin2.username}")
    print(f"Created authors: {author1.username}, {author2.username}, {author3.username}, {author4.username}")
    
    # Create documents in various states
    print("\nCreating documents in various states...")
    
    # Document 1: Created state (can be updated/deleted by author)
    doc1 = Document(
        title="Getting Started Guide",
        content="This is a draft document that hasn't been submitted yet.",
        author_id=author1.id
    )
    db.session.add(doc1)
    db.session.commit()
    print(f"✓ Created document: '{doc1.title}' (State: {doc1.state_name}) - Author: {author1.username} ({author1.role})")
    
    # Document 2: Submitted state (cannot be updated/deleted, awaiting admin review)
    doc2 = Document(
        title="API Documentation",
        content="Complete API reference documentation.",
        author_id=author1.id
    )
    db.session.add(doc2)
    doc2.submit(user=author1)  # Author submits
    db.session.commit()
    print(f"✓ Created document: '{doc2.title}' (State: {doc2.state_name}) - Author: {author1.username} ({author1.role})")
    
    # Document 3: Pending Changes state (can be updated/deleted by author)
    doc3 = Document(
        title="User Manual",
        content="Initial version of the user manual.",
        author_id=author2.id
    )
    db.session.add(doc3)
    doc3.submit(user=author2)  # Author submits
    doc3.request_changes(user=admin1)  # Admin requests changes
    db.session.commit()
    print(f"✓ Created document: '{doc3.title}' (State: {doc3.state_name}) - Author: {author2.username} ({author2.role})")
    
    # Document 4: Approved state (final state, cannot be updated/deleted)
    doc4 = Document(
        title="Project Requirements",
        content="Final approved project requirements document.",
        author_id=author2.id
    )
    db.session.add(doc4)
    doc4.submit(user=author2)  # Author submits
    doc4.approve(user=admin1)  # Admin approves
    db.session.commit()
    print(f"✓ Created document: '{doc4.title}' (State: {doc4.state_name}) - Author: {author2.username} ({author2.role})")
    
    # Document 5: Another submitted document
    doc5 = Document(
        title="Technical Specifications",
        content="Detailed technical specifications for the project.",
        author_id=author3.id
    )
    db.session.add(doc5)
    doc5.submit(user=author3)  # Author submits
    db.session.commit()
    print(f"✓ Created document: '{doc5.title}' (State: {doc5.state_name}) - Author: {author3.username} ({author3.role})")
    
    # Document 6: Another created document
    doc6 = Document(
        title="Meeting Notes",
        content="Notes from the weekly team meeting.",
        author_id=author3.id
    )
    db.session.add(doc6)
    db.session.commit()
    print(f"✓ Created document: '{doc6.title}' (State: {doc6.state_name}) - Author: {author3.username} ({author3.role})")
    
    # Document 7: Another pending changes document
    doc7 = Document(
        title="Design Document",
        content="System design document awaiting revisions.",
        author_id=author4.id
    )
    db.session.add(doc7)
    doc7.submit(user=author4)  # Author submits
    doc7.request_changes(user=admin2)  # Admin requests changes
    db.session.commit()
    print(f"✓ Created document: '{doc7.title}' (State: {doc7.state_name}) - Author: {author4.username} ({author4.role})")
    
    # Document 8: Another approved document
    doc8 = Document(
        title="Code Review Guidelines",
        content="Approved guidelines for code reviews.",
        author_id=author4.id
    )
    db.session.add(doc8)
    doc8.submit(user=author4)  # Author submits
    doc8.approve(user=admin2)  # Admin approves
    db.session.commit()
    print(f"✓ Created document: '{doc8.title}' (State: {doc8.state_name}) - Author: {author4.username} ({author4.role})")
    
    print("\n" + "="*60)
    print("Summary:")
    print("="*60)
    print(f"Users created: {User.query.count()}")
    print(f"Documents created: {Document.query.count()}")
    print("\nDocuments by state:")
    states = db.session.query(Document.state_name, db.func.count(Document.id)).group_by(Document.state_name).all()
    for state, count in states:
        print(f"  {state}: {count}")
    print("\nDocuments by author:")
    for user in User.query.all():
        doc_count = len(user.documents)
        print(f"  {user.username} ({user.role}): {doc_count} document(s)")
    print("\nRole Summary:")
    admins = User.query.filter_by(role='admin').all()
    authors = User.query.filter_by(role='author').all()
    print(f"  Admins: {len(admins)}")
    print(f"  Authors: {len(authors)}")
    print("="*60)
