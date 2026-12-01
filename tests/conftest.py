import os
from pathlib import Path
import sys
import pytest
from fastapi.testclient import TestClient

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

# Configurar un secreto de prueba y una BD temporal aislada para pytest
os.environ["JWT_SECRET"] = "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"


@pytest.fixture()
def test_env(tmp_path: Path):
    db_file = tmp_path / "test_ingresos.db"
    db_url = f"sqlite:///{db_file}"
    os.environ["DATABASE_URL"] = db_url

    from ingresos.database import reconfigure_database
    from ingresos.main import app
    from ingresos.seed_demo import seed_demo_data

    reconfigure_database(db_url)
    summary = seed_demo_data(reset=True)

    with TestClient(app) as client:
        yield client, summary
