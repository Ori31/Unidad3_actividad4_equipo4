import os
import socket
from contextlib import contextmanager
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

load_dotenv()

DEFAULT_MYSQL_URL = (
    "mysql+pymysql://ingresos_user:ingresos_password@127.0.0.1:3306/sistema_ingresos"
)
DEFAULT_SQLITE_URL = "sqlite:///./sistema_ingresos.db"


def _is_mysql_port_open(host: str = "127.0.0.1", port: int = 3306) -> bool:
    """Comprueba si hay un servidor MySQL escuchando en el puerto local."""
    try:
        with socket.create_connection((host, port), timeout=0.5):
            return True
    except OSError:
        return False


def get_database_url() -> str:
    env_url = os.getenv("DATABASE_URL", "").strip()
    if env_url:
        return env_url
    if _is_mysql_port_open():
        return DEFAULT_MYSQL_URL
    return DEFAULT_SQLITE_URL


def _build_engine(url: str):
    connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
    return create_engine(
        url,
        connect_args=connect_args,
        future=True,
        pool_pre_ping=True,
    )


DATABASE_URL = get_database_url()
engine = _build_engine(DATABASE_URL)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
    expire_on_commit=False,
    future=True,
)

Base = declarative_base()


def reconfigure_database(url: str) -> None:
    """Reconfigura el motor y la fábrica de sesiones (útil para pruebas automatizadas)."""
    global DATABASE_URL, engine
    engine.dispose()
    DATABASE_URL = url
    engine = _build_engine(url)
    SessionLocal.configure(bind=engine)


@contextmanager
def get_session():
    """Provee una sesión transaccional de base de datos."""
    session = SessionLocal()
    try:
        yield session
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
