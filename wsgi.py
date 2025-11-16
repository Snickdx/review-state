import click, pytest, sys
from flask.cli import with_appcontext, AppGroup

from App.database import db, get_migrate
from App.models import User, Document
from App.main import create_app
from App.controllers import ( create_user, get_all_users_json, get_all_users, initialize )


# This commands file allow you to create convenient CLI commands for testing controllers

app = create_app()
migrate = get_migrate(app)

# This command creates and initializes the database
@app.cli.command("init", help="Creates and initializes the database")
def init():
    initialize()
    print('database intialized')

'''
User Commands
'''

# Commands can be organized using groups

# create a group, it would be the first argument of the comand
# eg : flask user <command>
user_cli = AppGroup('user', help='User object commands') 

# Then define the command and any parameters and annotate it with the group (@)
@user_cli.command("create", help="Creates a user")
@click.argument("username", default="rob")
@click.argument("password", default="robpass")
@click.option("--role", default="author", type=click.Choice(['admin', 'author'], case_sensitive=False), help="User role (admin or author)")
def create_user_command(username, password, role):
    user = create_user(username, password, role=role)
    print(f'{username} created as {user.role}!')

# this command will be : flask user create bob bobpass

@user_cli.command("list", help="Lists users in the database")
@click.argument("format", default="string")
def list_user_command(format):
    if format == 'string':
        print(get_all_users())
    else:
        print(get_all_users_json())

app.cli.add_command(user_cli) # add the group to the cli

'''
Test Commands
'''

test = AppGroup('test', help='Testing commands') 

@test.command("user", help="Run User tests")
@click.argument("type", default="all")
def user_tests_command(type):
    if type == "unit":
        sys.exit(pytest.main(["-k", "UserUnitTests"]))
    elif type == "int":
        sys.exit(pytest.main(["-k", "UserIntegrationTests"]))
    else:
        sys.exit(pytest.main(["-k", "App"]))
    

app.cli.add_command(test)

'''
Document Commands - State Pattern Demo
'''

document_cli = AppGroup('document', help='Document object commands using State Pattern')

@document_cli.command("create", help="Creates a document")
@click.argument("title", default="Sample Document")
@click.argument("content", default="This is sample content")
@click.argument("author_id", default=1)
@with_appcontext
def create_document_command(title, content, author_id):
    """Create a new document in 'created' state."""
    try:
        doc = Document(title=title, content=content, author_id=author_id)
        db.session.add(doc)
        db.session.commit()
        print(f'✓ Document created successfully!')
        print(f'  ID: {doc.id}')
        print(f'  Title: {doc.title}')
        print(f'  State: {doc.state_name}')
        print(f'  Can Update: {doc.can_update()}')
        print(f'  Can Delete: {doc.can_delete()}')
    except Exception as e:
        db.session.rollback()
        print(f'✗ Error creating document: {e}')

@document_cli.command("show", help="Shows document details")
@click.argument("doc_id", type=int)
@with_appcontext
def show_document_command(doc_id):
    """Show document details and current state."""
    doc = Document.query.get(doc_id)
    if not doc:
        print(f'✗ Document with ID {doc_id} not found')
        return
    
    print(f'\n📄 Document Details:')
    print(f'  ID: {doc.id}')
    print(f'  Title: {doc.title}')
    print(f'  Content: {doc.content[:50]}...' if len(doc.content) > 50 else f'  Content: {doc.content}')
    print(f'  Author ID: {doc.author_id}')
    print(f'  State: {doc.state_name}')
    print(f'  Can Update: {doc.can_update()}')
    print(f'  Can Delete: {doc.can_delete()}')
    print(f'  Created: {doc.created_at}')
    print(f'  Updated: {doc.updated_at}')

@document_cli.command("submit", help="Submit document for review")
@click.argument("doc_id", type=int)
@click.option("--user-id", type=int, help="User ID performing the action (must be author)")
@with_appcontext
def submit_document_command(doc_id, user_id):
    """Submit document - transitions from created/pending_changes to submitted."""
    doc = Document.query.get(doc_id)
    if not doc:
        print(f'✗ Document with ID {doc_id} not found')
        return
    
    user = None
    if user_id:
        user = User.query.get(user_id)
        if not user:
            print(f'✗ User with ID {user_id} not found')
            return
    
    try:
        old_state = doc.state_name
        doc.submit(user=user)
        db.session.commit()
        user_info = f" by {user.username} ({user.role})" if user else ""
        print(f'✓ Document submitted successfully{user_info}!')
        print(f'  Previous State: {old_state}')
        print(f'  Current State: {doc.state_name}')
    except PermissionError as e:
        print(f'✗ Permission denied: {e}')
    except ValueError as e:
        print(f'✗ Cannot submit document: {e}')
    except Exception as e:
        db.session.rollback()
        print(f'✗ Error submitting document: {e}')

@document_cli.command("request-changes", help="Request changes on submitted document")
@click.argument("doc_id", type=int)
@click.option("--user-id", type=int, help="User ID performing the action (must be admin)")
@with_appcontext
def request_changes_command(doc_id, user_id):
    """Request changes - transitions from submitted to pending_changes."""
    doc = Document.query.get(doc_id)
    if not doc:
        print(f'✗ Document with ID {doc_id} not found')
        return
    
    user = None
    if user_id:
        user = User.query.get(user_id)
        if not user:
            print(f'✗ User with ID {user_id} not found')
            return
    
    try:
        old_state = doc.state_name
        doc.request_changes(user=user)
        db.session.commit()
        user_info = f" by {user.username} ({user.role})" if user else ""
        print(f'✓ Changes requested successfully{user_info}!')
        print(f'  Previous State: {old_state}')
        print(f'  Current State: {doc.state_name}')
        print(f'  Document can now be updated')
    except PermissionError as e:
        print(f'✗ Permission denied: {e}')
    except ValueError as e:
        print(f'✗ Cannot request changes: {e}')
    except Exception as e:
        db.session.rollback()
        print(f'✗ Error requesting changes: {e}')

@document_cli.command("approve", help="Approve and publish document")
@click.argument("doc_id", type=int)
@click.option("--user-id", type=int, help="User ID performing the action (must be admin)")
@with_appcontext
def approve_document_command(doc_id, user_id):
    """Approve document - transitions from submitted to approved."""
    doc = Document.query.get(doc_id)
    if not doc:
        print(f'✗ Document with ID {doc_id} not found')
        return
    
    user = None
    if user_id:
        user = User.query.get(user_id)
        if not user:
            print(f'✗ User with ID {user_id} not found')
            return
    
    try:
        old_state = doc.state_name
        doc.approve(user=user)
        db.session.commit()
        user_info = f" by {user.username} ({user.role})" if user else ""
        print(f'✓ Document approved and published{user_info}!')
        print(f'  Previous State: {old_state}')
        print(f'  Current State: {doc.state_name}')
    except PermissionError as e:
        print(f'✗ Permission denied: {e}')
    except ValueError as e:
        print(f'✗ Cannot approve document: {e}')
    except Exception as e:
        db.session.rollback()
        print(f'✗ Error approving document: {e}')

@document_cli.command("update", help="Update document content")
@click.argument("doc_id", type=int)
@click.argument("title", default=None, required=False)
@click.argument("content", default=None, required=False)
@click.option("--user-id", type=int, help="User ID performing the action (must be author and owner)")
@with_appcontext
def update_document_command(doc_id, title, content, user_id):
    """Update document - only works in created/pending_changes states by author."""
    doc = Document.query.get(doc_id)
    if not doc:
        print(f'✗ Document with ID {doc_id} not found')
        return
    
    if not title and not content:
        print('✗ Please provide at least one of: title or content')
        return
    
    user = None
    if user_id:
        user = User.query.get(user_id)
        if not user:
            print(f'✗ User with ID {user_id} not found')
            return
    
    try:
        old_title = doc.title
        old_content = doc.content[:30] + '...' if doc.content and len(doc.content) > 30 else doc.content
        doc.update(title=title, content=content, user=user)
        db.session.commit()
        user_info = f" by {user.username} ({user.role})" if user else ""
        print(f'✓ Document updated successfully{user_info}!')
        print(f'  State: {doc.state_name}')
        if title:
            print(f'  Title: {old_title} → {doc.title}')
        if content:
            print(f'  Content updated')
    except PermissionError as e:
        print(f'✗ Permission denied: {e}')
    except ValueError as e:
        print(f'✗ Cannot update document: {e}')
        print(f'  Current State: {doc.state_name}')
        print(f'  Allowed States: created, pending_changes')
    except Exception as e:
        db.session.rollback()
        print(f'✗ Error updating document: {e}')

@document_cli.command("delete", help="Delete document")
@click.argument("doc_id", type=int)
@click.option("--user-id", type=int, help="User ID performing the action (must be author and owner)")
@with_appcontext
def delete_document_command(doc_id, user_id):
    """Delete document - only works in created/pending_changes states by author."""
    doc = Document.query.get(doc_id)
    if not doc:
        print(f'✗ Document with ID {doc_id} not found')
        return
    
    user = None
    if user_id:
        user = User.query.get(user_id)
        if not user:
            print(f'✗ User with ID {user_id} not found')
            return
    
    try:
        title = doc.title
        state = doc.state_name
        doc.delete(user=user)
        db.session.commit()
        user_info = f" by {user.username} ({user.role})" if user else ""
        print(f'✓ Document "{title}" deleted successfully{user_info}!')
        print(f'  Was in state: {state}')
    except PermissionError as e:
        print(f'✗ Permission denied: {e}')
    except ValueError as e:
        print(f'✗ Cannot delete document: {e}')
        print(f'  Current State: {doc.state_name}')
        print(f'  Allowed States: created, pending_changes')
    except Exception as e:
        db.session.rollback()
        print(f'✗ Error deleting document: {e}')

@document_cli.command("list", help="List all documents")
@with_appcontext
def list_documents_command():
    """List all documents with their states."""
    docs = Document.query.all()
    if not docs:
        print('No documents found')
        return
    
    print(f'\n📚 Found {len(docs)} document(s):\n')
    for doc in docs:
        author_info = f" by {doc.author.username} ({doc.author.role})" if doc.author else ""
        print(f'  [{doc.id}] {doc.title}{author_info}')
        print(f'      State: {doc.state_name}')
        print(f'      Can Update: {doc.can_update()}, Can Delete: {doc.can_delete()}')
        print()

@document_cli.command("demo", help="Run complete State Pattern demo workflow with role-based permissions")
@with_appcontext
def demo_command():
    """Demonstrate the complete State Pattern workflow with role-based permissions."""
    print('\n' + '='*60)
    print('🚀 Document Review System - State Pattern & Role-Based Permissions Demo')
    print('='*60 + '\n')
    
    # Ensure we have an author and admin user
    author = User.query.filter_by(role='author').first()
    admin = User.query.filter_by(role='admin').first()
    
    if not author:
        print('Creating demo author user...')
        author = create_user('demo_author', 'demo_pass', role='author')
    if not admin:
        print('Creating demo admin user...')
        admin = create_user('demo_admin', 'admin_pass', role='admin')
    
    print(f'Using Author: {author.username} ({author.role})')
    print(f'Using Admin: {admin.username} ({admin.role})\n')
    
    try:
        # Step 1: Author creates document
        print('📝 Step 1: Author creating a new document...')
        doc = Document(
            title="State Pattern Demo Document",
            content="This document demonstrates the State pattern implementation.",
            author_id=author.id
        )
        db.session.add(doc)
        db.session.commit()
        print(f'✓ Document created (ID: {doc.id}, State: {doc.state_name})')
        print(f'  Author: {author.username}, Can Update: {doc.can_update()}, Can Delete: {doc.can_delete()}\n')
        
        # Step 2: Author updates in created state
        print('✏️  Step 2: Author updating document in "created" state...')
        doc.update(title="Updated Demo Document", content="Updated content for demo.", user=author)
        db.session.commit()
        print(f'✓ Document updated successfully by {author.username} (State: {doc.state_name})\n')
        
        # Step 3: Author submits
        print('📤 Step 3: Author submitting document for review...')
        doc.submit(user=author)
        db.session.commit()
        print(f'✓ Document submitted by {author.username} (State: {doc.state_name})')
        print(f'  Can Update: {doc.can_update()}, Can Delete: {doc.can_delete()}\n')
        
        # Step 4: Try to update as author (should fail - wrong state)
        print('⚠️  Step 4: Author attempting to update in "submitted" state...')
        try:
            doc.update(title="Should Fail", user=author)
            db.session.commit()
        except ValueError as e:
            print(f'✓ Correctly prevented update (state restriction): {e}\n')
        
        # Step 5: Admin requests changes
        print('🔄 Step 5: Admin requesting changes on submitted document...')
        doc.request_changes(user=admin)
        db.session.commit()
        print(f'✓ Changes requested by {admin.username} (State: {doc.state_name})')
        print(f'  Can Update: {doc.can_update()}, Can Delete: {doc.can_delete()}\n')
        
        # Step 6: Author updates in pending_changes state
        print('✏️  Step 6: Author updating document in "pending_changes" state...')
        doc.update(content="Revised content after reviewer feedback.", user=author)
        db.session.commit()
        print(f'✓ Document updated successfully by {author.username} (State: {doc.state_name})\n')
        
        # Step 7: Author resubmits
        print('📤 Step 7: Author resubmitting document after changes...')
        doc.submit(user=author)
        db.session.commit()
        print(f'✓ Document resubmitted by {author.username} (State: {doc.state_name})\n')
        
        # Step 8: Admin approves
        print('✅ Step 8: Admin approving and publishing document...')
        doc.approve(user=admin)
        db.session.commit()
        print(f'✓ Document approved and published by {admin.username}! (State: {doc.state_name})')
        print(f'  Can Update: {doc.can_update()}, Can Delete: {doc.can_delete()}\n')
        
        # Step 9: Try operations as author (should fail - wrong state)
        print('⚠️  Step 9: Author attempting operations on "approved" document...')
        try:
            doc.update(title="Should Fail", user=author)
        except ValueError as e:
            print(f'✓ Correctly prevented update (state restriction): {e}')
        
        try:
            doc.delete(user=author)
            db.session.commit()
        except ValueError as e:
            print(f'✓ Correctly prevented delete (state restriction): {e}')
        
        # Step 10: Try admin operations (should fail - wrong permissions)
        print('\n⚠️  Step 10: Testing role-based permissions...')
        try:
            doc.update(title="Admin trying to update", user=admin)
        except PermissionError as e:
            print(f'✓ Correctly prevented: {e} (admins cannot update documents)')
        
        try:
            doc.submit(user=admin)
        except PermissionError as e:
            print(f'✓ Correctly prevented: {e} (admins cannot submit documents)')
        
        print('\n' + '='*60)
        print('✅ Demo completed successfully!')
        print('='*60)
        print(f'\nFinal Document State: {doc.state_name}')
        print(f'Document ID: {doc.id} (still exists in database)')
        print(f'\nRole Summary:')
        print(f'  Authors can: create, update (own docs), delete (own docs), submit (own docs)')
        print(f'  Admins can: approve, request changes, publish')
        
    except Exception as e:
        db.session.rollback()
        print(f'\n✗ Demo failed with error: {e}')
        import traceback
        traceback.print_exc()

app.cli.add_command(document_cli)