
from io import BytesIO

from fastapi.testclient import TestClient
from pypdf import PdfReader

from app.main import app
from app.db.database import get_db

from app.db.database import SessionLocal
from app.models.user import User
from app.services.auth_service import create_user_access_token

def get_authenticated_client():
    db = SessionLocal()
    try:
        user = db.query(User).filter(
            User.id == 1,
            User.is_active.is_(True),
        ).first()

        assert user is not None, "Active admin test user not found"

        token = create_user_access_token(user)

    finally:
        db.close()

    test_client = TestClient(app)
    test_client.headers.update({
        "Authorization": f"Bearer {token}"
    })
    return test_client


client = get_authenticated_client()


def test_investigation_pdf_export_returns_200():
    response = client.get(
        "/api/v1/hos/drivers/1/audits/68/investigation/export/pdf"
    )

    assert response.status_code == 200


def test_investigation_pdf_export_content_type():
    response = client.get(
        "/api/v1/hos/drivers/1/audits/68/investigation/export/pdf"
    )

    assert response.status_code == 200
    assert "application/pdf" in response.headers["content-type"]


def test_investigation_pdf_export_content_disposition():
    response = client.get(
        "/api/v1/hos/drivers/1/audits/68/investigation/export/pdf"
    )

    assert response.status_code == 200
    assert "hos_investigation_68.pdf" in response.headers[
        "content-disposition"
    ]


def test_investigation_pdf_export_contains_valid_pdf():
    response = client.get(
        "/api/v1/hos/drivers/1/audits/68/investigation/export/pdf"
    )

    assert response.status_code == 200
    assert response.content.startswith(b"%PDF")

    reader = PdfReader(BytesIO(response.content))
    assert len(reader.pages) >= 1


def test_investigation_pdf_export_invalid_driver():
    response = client.get(
        "/api/v1/hos/drivers/99999/audits/68/investigation/export/pdf"
    )

    assert response.status_code == 404


def test_investigation_pdf_export_invalid_audit():
    response = client.get(
        "/api/v1/hos/drivers/1/audits/99999/investigation/export/pdf"
    )

    assert response.status_code == 404


def test_investigation_pdf_export_driver_audit_mismatch():
    response = client.get(
        "/api/v1/hos/drivers/2/audits/68/investigation/export/pdf"
    )

    assert response.status_code == 404
