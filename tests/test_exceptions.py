from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError, IntegrityError

from exceptions import operational_error_handler, unhandled_exception_handler

from main import app


@app.get("/test-db-error")
def trigger_db_error():
    raise OperationalError("SELECT 1", {}, Exception("Connection refused"))

@app.get("/test-unhandled-error")
def trigger_unhandled_error():
    raise ValueError("Unexpected internal error")

@app.get("/test-integrity-error")
def trigger_integrity_error():
    raise IntegrityError("INSERT INTO users (email) VALUES (...)", {}, Exception("Duplicate email"))


client = TestClient(app, raise_server_exceptions=False)


def test_operational_error_handler():
    response = client.get("/test-db-error")

    assert response.status_code == 503
    assert response.json() == {"detail": "Database service temporarily unavailable"}

def test_unhandled_exception_handler(caplog):
    response = client.get("/test-unhandled-error")

    assert response.status_code == 500
    assert response.json() == {"detail": "Internal server error"}

    assert "Unhandled error on GET /test-unhandled-error" in caplog.text
    assert "Unexpected internal error" in caplog.text

def test_integrity_error_handler():
    response = client.get("/test-integrity-error")

    assert response.status_code == 409
    assert response.json() == {"detail": "Database integrity constraint violated"}
