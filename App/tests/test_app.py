import os, tempfile, pytest, logging, unittest
from werkzeug.security import check_password_hash, generate_password_hash

from App.main import create_app
from App.database import db, create_db
from App.models import User
from App.controllers import (
    create_user,
    get_all_users_json,
    login,
    get_user,
    get_user_by_username,
    update_user
)


LOGGER = logging.getLogger(__name__)

'''
   Unit Tests
'''
class UserUnitTests(unittest.TestCase):

    def test_new_user(self):
        user = User("bob", "bobpass")
        assert user.username == "bob"

    # pure function no side effects or integrations called
    def test_get_json(self):
        user = User("bob", "bobpass")
        user_json = user.get_json()
        self.assertDictEqual(user_json, {"id":None, "username":"bob", "role":"author", "document_count":0})
    
    def test_hashed_password(self):
        password = "mypass"
        hashed = generate_password_hash(password)
        user = User("bob", password)
        assert user.password != password

    def test_check_password(self):
        password = "mypass"
        user = User("bob", password)
        assert user.check_password(password)

'''
    Integration Tests
'''

# This fixture creates an empty database for the test and deletes it after the test
# scope="class" would execute the fixture once and resued for all methods in the class
@pytest.fixture(autouse=True, scope="module")
def empty_db():
    app = create_app({'TESTING': True, 'SQLALCHEMY_DATABASE_URI': 'sqlite:///test.db'})
    create_db()
    yield app.test_client()
    db.drop_all()


def test_authenticate():
    user = create_user("bob", "bobpass")
    assert login("bob", "bobpass") != None

class UsersIntegrationTests(unittest.TestCase):

    def test_create_user(self):
        user = create_user("rick", "bobpass")
        assert user.username == "rick"

    def test_get_all_users_json(self):
        users_json = get_all_users_json()
        # Sort by id to ensure consistent ordering
        users_json = sorted(users_json, key=lambda x: x['id'])
        # Check that we have both users with correct structure
        self.assertEqual(len(users_json), 2)
        # Verify structure includes all expected fields
        for user_json in users_json:
            self.assertIn('id', user_json)
            self.assertIn('username', user_json)
            self.assertIn('role', user_json)
            self.assertIn('document_count', user_json)
        # Verify usernames are present
        usernames = [u['username'] for u in users_json]
        self.assertIn('bob', usernames)
        self.assertIn('rick', usernames)

    # Tests data changes in the database
    def test_update_user(self):
        # Get the first user (bob) by username to avoid hardcoded IDs
        bob_user = get_user_by_username("bob")
        self.assertIsNotNone(bob_user, "User 'bob' should exist from test_authenticate")
        update_user(bob_user.id, "ronnie")
        user = get_user(bob_user.id)
        assert user.username == "ronnie"
        

