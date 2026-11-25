import pytest
import uuid
from fastapi.testclient import TestClient

from app.main import app
from app.db.database import get_db, SessionLocal
from app.db.models import User, Conversation, ConversationMessage
from app.core.security import create_access_token


@pytest.fixture
def client():
    return TestClient(app)


def test_user_registration_success(client):
    suffix = uuid.uuid4().hex[:6]
    payload = {
        "full_name": "Test Engineer",
        "email": f"test_{suffix}@example.com",
        "username": f"user_{suffix}",
        "password": "Password123!",
    }
    response = client.post("/auth/register", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == payload["email"]
    assert data["username"] == payload["username"]
    assert data["full_name"] == payload["full_name"]
    assert "id" in data
    # Password hash must NEVER be returned in response
    assert "password" not in data
    assert "password_hash" not in data


def test_user_registration_duplicate_email(client):
    suffix = uuid.uuid4().hex[:6]
    payload1 = {
        "full_name": "User One",
        "email": f"dup_{suffix}@example.com",
        "username": f"user_one_{suffix}",
        "password": "Password123!",
    }
    res1 = client.post("/auth/register", json=payload1)
    assert res1.status_code == 201

    payload2 = {
        "full_name": "User Two",
        "email": f"dup_{suffix}@example.com",
        "username": f"user_two_{suffix}",
        "password": "Password456!",
    }
    res2 = client.post("/auth/register", json=payload2)
    assert res2.status_code == 400
    assert "email address already exists" in res2.json()["detail"].lower()


def test_user_registration_duplicate_username(client):
    suffix = uuid.uuid4().hex[:6]
    payload1 = {
        "full_name": "Alex Smith",
        "email": f"alex1_{suffix}@example.com",
        "username": f"alex_{suffix}",
        "password": "Password123!",
    }
    res1 = client.post("/auth/register", json=payload1)
    assert res1.status_code == 201

    payload2 = {
        "full_name": "Alex Different",
        "email": f"alex2_{suffix}@example.com",
        "username": f"alex_{suffix}",
        "password": "Password789!",
    }
    res2 = client.post("/auth/register", json=payload2)
    assert res2.status_code == 400
    assert "username is already taken" in res2.json()["detail"].lower()


def test_user_registration_validation_errors(client):
    # Short password (<6 chars)
    res_short = client.post("/auth/register", json={
        "full_name": "Short Pwd",
        "email": "short@example.com",
        "username": "shortpwd",
        "password": "123",
    })
    assert res_short.status_code == 422

    # Invalid email
    res_email = client.post("/auth/register", json={
        "full_name": "Bad Email",
        "email": "not-an-email",
        "username": "bademail",
        "password": "ValidPassword123!",
    })
    assert res_email.status_code == 422


def test_user_login_success_with_email_and_username(client):
    suffix = uuid.uuid4().hex[:6]
    password = "StrongPassword456!"
    reg_payload = {
        "full_name": "Morgan Freeman",
        "email": f"morgan_{suffix}@example.com",
        "username": f"morgan_{suffix}",
        "password": password,
    }
    reg_res = client.post("/auth/register", json=reg_payload)
    assert reg_res.status_code == 201

    # Login using email
    login_email_res = client.post("/auth/login", json={
        "email_or_username": reg_payload["email"],
        "password": password,
    })
    assert login_email_res.status_code == 200
    data_email = login_email_res.json()
    assert "access_token" in data_email
    assert data_email["token_type"] == "bearer"
    assert data_email["user"]["email"] == reg_payload["email"]

    # Login using username
    login_user_res = client.post("/auth/login", json={
        "email_or_username": reg_payload["username"],
        "password": password,
    })
    assert login_user_res.status_code == 200
    data_user = login_user_res.json()
    assert "access_token" in data_user
    assert data_user["user"]["username"] == reg_payload["username"]


def test_user_login_invalid_password(client):
    suffix = uuid.uuid4().hex[:6]
    reg_payload = {
        "full_name": "Taylor Ray",
        "email": f"taylor_{suffix}@example.com",
        "username": f"taylor_{suffix}",
        "password": "CorrectPassword123!",
    }
    client.post("/auth/register", json=reg_payload)

    login_res = client.post("/auth/login", json={
        "email_or_username": reg_payload["username"],
        "password": "WrongPassword999!",
    })
    assert login_res.status_code == 401
    assert "invalid" in login_res.json()["detail"].lower()


def test_user_login_nonexistent_user(client):
    login_res = client.post("/auth/login", json={
        "email_or_username": "ghost_user_does_not_exist@example.com",
        "password": "SomePassword123!",
    })
    assert login_res.status_code == 401
    assert "invalid" in login_res.json()["detail"].lower()


def test_get_current_user_profile(client):
    suffix = uuid.uuid4().hex[:6]
    password = "ProfilePassword123!"
    reg_payload = {
        "full_name": "Sarah Connor",
        "email": f"sarah_{suffix}@example.com",
        "username": f"sarah_{suffix}",
        "password": password,
    }
    client.post("/auth/register", json=reg_payload)
    login_res = client.post("/auth/login", json={
        "email_or_username": reg_payload["username"],
        "password": password,
    })
    token = login_res.json()["access_token"]

    # Call /auth/me with Bearer token
    me_res = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me_res.status_code == 200
    me_data = me_res.json()
    assert me_data["username"] == reg_payload["username"]
    assert me_data["email"] == reg_payload["email"]
    assert me_data["full_name"] == reg_payload["full_name"]


def test_get_current_user_missing_or_invalid_jwt(client):
    # Missing header
    res_none = client.get("/auth/me")
    assert res_none.status_code == 401

    # Fake/tampered token
    res_fake = client.get("/auth/me", headers={"Authorization": "Bearer fake.invalid.jwt.token"})
    assert res_fake.status_code == 401


def test_user_conversation_isolation(client):
    # Register User A
    suffix_a = uuid.uuid4().hex[:6]
    res_a = client.post("/auth/register", json={
        "full_name": "User Alpha",
        "email": f"alpha_{suffix_a}@example.com",
        "username": f"alpha_{suffix_a}",
        "password": "Password123!",
    })
    user_a_id = res_a.json()["id"]
    token_a = client.post("/auth/login", json={
        "email_or_username": f"alpha_{suffix_a}",
        "password": "Password123!",
    }).json()["access_token"]

    # Register User B
    suffix_b = uuid.uuid4().hex[:6]
    token_b = client.post("/auth/register", json={
        "full_name": "User Beta",
        "email": f"beta_{suffix_b}@example.com",
        "username": f"beta_{suffix_b}",
        "password": "Password123!",
    })
    token_b = client.post("/auth/login", json={
        "email_or_username": f"beta_{suffix_b}",
        "password": "Password123!",
    }).json()["access_token"]

    # Create a conversation owned by User A directly in DB
    db = SessionLocal()
    conv_id = f"isolated-conv-{uuid.uuid4().hex[:8]}"
    try:
        conv = Conversation(id=conv_id, user_id=user_a_id)
        msg = ConversationMessage(conversation_id=conv_id, role="user", content="Secret prompt of User A", token_count=5)
        db.add(conv)
        db.add(msg)
        db.commit()
    finally:
        db.close()

    # User A CAN access their conversation
    res_owner = client.get(f"/api/conversations/{conv_id}", headers={"Authorization": f"Bearer {token_a}"})
    assert res_owner.status_code == 200
    assert res_owner.json()["conversation_id"] == conv_id

    # User B CANNOT access User A's conversation -> 403 Forbidden
    res_intruder = client.get(f"/api/conversations/{conv_id}", headers={"Authorization": f"Bearer {token_b}"})
    assert res_intruder.status_code == 403
    assert "access denied" in res_intruder.json()["detail"].lower()


def test_create_new_conversation_endpoint(client):
    suffix = uuid.uuid4().hex[:6]
    client.post("/auth/register", json={
        "full_name": "Conv Creator",
        "email": f"creator_{suffix}@example.com",
        "username": f"creator_{suffix}",
        "password": "Password123!",
    })
    token = client.post("/auth/login", json={
        "email_or_username": f"creator_{suffix}",
        "password": "Password123!",
    }).json()["access_token"]

    # Authenticated user creates a new conversation
    res = client.post("/api/conversations/new", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200
    data = res.json()
    assert "conversation_id" in data
    assert data["conversation_id"].startswith("conv-")
    assert data["user_id"] is not None

    # Verify that get conversation returns this conversation for the owner
    conv_id = data["conversation_id"]
    get_res = client.get(f"/api/conversations/{conv_id}", headers={"Authorization": f"Bearer {token}"})
    assert get_res.status_code == 200
    assert get_res.json()["conversation_id"] == conv_id


def test_new_chat_cross_user_chat_rejection(client):
    # Register Alice
    suffix_alice = uuid.uuid4().hex[:6]
    client.post("/auth/register", json={
        "full_name": "Alice Wonderland",
        "email": f"alice_{suffix_alice}@example.com",
        "username": f"alice_{suffix_alice}",
        "password": "Password123!",
    })
    token_alice = client.post("/auth/login", json={
        "email_or_username": f"alice_{suffix_alice}",
        "password": "Password123!",
    }).json()["access_token"]

    # Register Bob
    suffix_bob = uuid.uuid4().hex[:6]
    client.post("/auth/register", json={
        "full_name": "Bob Builder",
        "email": f"bob_{suffix_bob}@example.com",
        "username": f"bob_{suffix_bob}",
        "password": "Password123!",
    })
    token_bob = client.post("/auth/login", json={
        "email_or_username": f"bob_{suffix_bob}",
        "password": "Password123!",
    }).json()["access_token"]

    # Alice creates a new conversation via the new endpoint
    res_conv = client.post("/api/conversations/new", headers={"Authorization": f"Bearer {token_alice}"})
    assert res_conv.status_code == 200
    alice_conv_id = res_conv.json()["conversation_id"]

    # Bob tries to submit a prompt using Alice's conversation ID -> must be rejected with 403
    bob_chat_res = client.post("/api/chat", json={
        "prompt": "Hello Bob trying Alice thread",
        "conversation_id": alice_conv_id,
    }, headers={"Authorization": f"Bearer {token_bob}"})
    assert bob_chat_res.status_code == 403
    assert "access denied" in bob_chat_res.json()["detail"].lower()

