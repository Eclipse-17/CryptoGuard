import io
import os
import sys
import tempfile
from pathlib import Path

# Harus diset SEBELUM modul aplikasi di-import
_tmp = tempfile.mkdtemp(prefix="cg-test-")
os.environ["CRYPTOGUARD_DB"] = str(Path(_tmp) / "test.db")
os.environ["CRYPTOGUARD_MAX_IMAGE_MB"] = "2"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest
from fastapi.testclient import TestClient

from main import app

PASSWORD = "Sup3r-Secret-Passphrase!"


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture
def password():
    return PASSWORD
