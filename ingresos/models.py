from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
import hashlib
import hmac
import os
import secrets
from typing import Optional
import jwt
from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Session, relationship

from . import database as db_module
from .database import Base, get_session


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def hash_password(password: str) -> str:
    """Calcula un hash PBKDF2-HMAC-SHA256 con sal aleatoria para guardar en users."""
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt.encode("utf-8"), 100_000
    ).hex()
    return f"pbkdf2_sha256${salt}${digest}"


def verify_password(plain_password: str, stored_hash: str) -> bool:
    """Comprueba si la contraseña coincide con el hash almacenado en users."""
    if not stored_hash or "$" not in stored_hash:
        return False
    try:
        scheme, salt, digest = stored_hash.split("$", 2)
        if scheme != "pbkdf2_sha256":
            return False
        candidate = hashlib.pbkdf2_hmac(
            "sha256", plain_password.encode("utf-8"), salt.encode("utf-8"), 100_000
        ).hex()
        return hmac.compare_digest(candidate, digest)
    except ValueError:
        return False


def obtener_secreto_jwt() -> str:
    """
    Lee el secreto de firma JWT desde la variable de ambiente JWT_SECRET.
    El secreto nunca se guarda en el código fuente ni se expone en las respuestas.
    """
    secreto = os.getenv("JWT_SECRET", "").strip()
    if not secreto:
        raise RuntimeError(
            "La variable de ambiente JWT_SECRET no está configurada en el servidor."
        )
    return secreto


def crear_token(
    company_user_id: int,
    company_id: int,
    minutes: int = 30,
) -> str:
    """
    Genera y firma un JWT con vigencia de 30 minutos usando HS256.
    El payload contiene únicamente companyUserId, companyId y exp (sin contraseña,
    sin hash y sin lista de permisos).
    """
    ahora = datetime.now(timezone.utc)
    datos = {
        "companyUserId": int(company_user_id),
        "companyId": int(company_id),
        "exp": ahora + timedelta(minutes=minutes),
    }
    return jwt.encode(datos, obtener_secreto_jwt(), algorithm="HS256")


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    name = Column(String(120), nullable=False)
    email = Column(String(150), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)

    company_memberships = relationship("CompanyUser", back_populates="user")


class Company(Base):
    __tablename__ = "companies"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    name = Column(String(150), unique=True, nullable=False)
    rfc = Column(String(20), nullable=True)
    currency = Column(String(10), default="MXN", nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)

    members = relationship("CompanyUser", back_populates="company")
    accounts = relationship("Account", back_populates="company")
    concepts = relationship("Concept", back_populates="company")
    transactions = relationship("Transaction", back_populates="company")


class CompanyUser(Base):
    __tablename__ = "company_users"
    __table_args__ = (
        UniqueConstraint("company_id", "user_id", name="uq_company_user"),
    )

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    is_admin = Column(Boolean, default=False, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)

    company = relationship("Company", back_populates="members")
    user = relationship("User", back_populates="company_memberships")
    user_roles = relationship("CompanyUserRole", back_populates="company_user")


class Role(Base):
    __tablename__ = "roles"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    code = Column(String(50), unique=True, nullable=False, index=True)
    name = Column(String(100), nullable=False)
    description = Column(String(255), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)

    role_permissions = relationship("RolePermission", back_populates="role")
    company_user_roles = relationship("CompanyUserRole", back_populates="role")


class Permission(Base):
    __tablename__ = "permissions"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    code = Column(String(100), unique=True, nullable=False, index=True)
    name = Column(String(150), nullable=False)
    description = Column(String(255), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)

    role_permissions = relationship("RolePermission", back_populates="permission")


class RolePermission(Base):
    __tablename__ = "role_permissions"
    __table_args__ = (
        UniqueConstraint("role_id", "permission_id", name="uq_role_permission"),
    )

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    role_id = Column(Integer, ForeignKey("roles.id"), nullable=False, index=True)
    permission_id = Column(
        Integer, ForeignKey("permissions.id"), nullable=False, index=True
    )
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)

    role = relationship("Role", back_populates="role_permissions")
    permission = relationship("Permission", back_populates="role_permissions")


class CompanyUserRole(Base):
    __tablename__ = "company_user_roles"
    __table_args__ = (
        UniqueConstraint(
            "company_user_id", "role_id", name="uq_company_user_role"
        ),
    )

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    company_user_id = Column(
        Integer, ForeignKey("company_users.id"), nullable=False, index=True
    )
    role_id = Column(Integer, ForeignKey("roles.id"), nullable=False, index=True)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)

    company_user = relationship("CompanyUser", back_populates="user_roles")
    role = relationship("Role", back_populates="company_user_roles")


class Account(Base):
    __tablename__ = "accounts"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False, index=True)
    name = Column(String(120), nullable=False)
    account_number = Column(String(50), nullable=True)
    currency = Column(String(10), default="MXN", nullable=False)
    balance = Column(Numeric(14, 2), default=Decimal("0.00"), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)

    company = relationship("Company", back_populates="accounts")
    concepts = relationship("Concept", back_populates="account")
    transactions = relationship("Transaction", back_populates="account")


class Concept(Base):
    __tablename__ = "concepts"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False, index=True)
    account_id = Column(Integer, ForeignKey("accounts.id"), nullable=True, index=True)
    name = Column(String(120), nullable=False)
    concept_type = Column(String(20), default="INGRESO", nullable=False)
    description = Column(String(255), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)

    company = relationship("Company", back_populates="concepts")
    account = relationship("Account", back_populates="concepts")
    transactions = relationship("Transaction", back_populates="concept")


class Transaction(Base):
    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False, index=True)
    account_id = Column(Integer, ForeignKey("accounts.id"), nullable=False, index=True)
    concept_id = Column(Integer, ForeignKey("concepts.id"), nullable=True, index=True)
    created_by_company_user_id = Column(
        Integer, ForeignKey("company_users.id"), nullable=True, index=True
    )
    amount = Column(Numeric(14, 2), nullable=False)
    transaction_type = Column(String(20), default="INGRESO", nullable=False)
    transaction_date = Column(Date, default=date.today, nullable=False, index=True)
    description = Column(String(255), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False, index=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)

    company = relationship("Company", back_populates="transactions")
    account = relationship("Account", back_populates="transactions")
    concept = relationship("Concept", back_populates="transactions")


ROLES_CATALOG = [
    (
        "ADMINISTRADOR",
        "Administrador",
        "Configura el acceso, invita usuarios y administra cuentas y movimientos",
    ),
    (
        "CONTADOR",
        "Contador",
        "Crea cuentas y conceptos, registra movimientos y consulta roles",
    ),
    (
        "CAPTURISTA",
        "Capturista",
        "Registra movimientos y consulta cuentas y conceptos",
    ),
    (
        "CONSULTA",
        "Consulta",
        "Consulta usuarios, cuentas, conceptos, movimientos y gráficas sin permisos de escritura",
    ),
]

PERMISSIONS_CATALOG = [
    ("company.users.read", "Ver los usuarios de la empresa"),
    ("company.users.write", "Invitar usuarios y desactivar su lugar"),
    ("accounts.read", "Ver cuentas"),
    ("accounts.write", "Crear cuentas"),
    ("concepts.read", "Ver conceptos"),
    ("concepts.write", "Crear conceptos y asignarlos a una cuenta"),
    ("transactions.read", "Ver movimientos"),
    ("transactions.write", "Registrar un ingreso o un egreso"),
    ("roles.read", "Ver roles y la lista de cada uno"),
    ("roles.write", "Cambiar la lista de un rol y asignar un rol"),
]

INITIAL_ROLE_PERMISSIONS = {
    "ADMINISTRADOR": [
        "company.users.read",
        "company.users.write",
        "accounts.read",
        "accounts.write",
        "concepts.read",
        "concepts.write",
        "transactions.read",
        "transactions.write",
        "roles.read",
        "roles.write",
    ],
    "CONTADOR": [
        "company.users.read",
        "accounts.read",
        "accounts.write",
        "concepts.read",
        "concepts.write",
        "transactions.read",
        "transactions.write",
        "roles.read",
    ],
    "CAPTURISTA": [
        "accounts.read",
        "concepts.read",
        "transactions.read",
        "transactions.write",
    ],
    "CONSULTA": [
        "company.users.read",
        "accounts.read",
        "concepts.read",
        "transactions.read",
    ],
}


def leer_actor(db: Session, info) -> int:
    """
    Lee y valida el JWT del encabezado HTTP Authorization: Bearer <token>.
    1. ¿Vino el encabezado y la firma es válida con HS256?
    2. ¿exp todavía no pasó?
    3. ¿La membresía existe, está activa y su empresa coincide con companyId del token?
    """
    request = None
    if info and info.context:
        if isinstance(info.context, dict):
            request = info.context.get("request")
        else:
            request = getattr(info.context, "request", None)

    encabezado = ""
    if request is not None and hasattr(request, "headers"):
        encabezado = request.headers.get("authorization", "")

    if not encabezado.startswith("Bearer "):
        raise PermissionError("Falta el token")

    try:
        datos = jwt.decode(
            encabezado.removeprefix("Bearer ").strip(),
            obtener_secreto_jwt(),
            algorithms=["HS256"],
        )
    except jwt.PyJWTError as exc:
        raise PermissionError("El token no es válido") from exc

    try:
        company_user_id = int(datos["companyUserId"])
        token_company_id = int(datos["companyId"])
    except (KeyError, TypeError, ValueError) as exc:
        raise PermissionError("El token no es válido") from exc

    membresia = db.get(CompanyUser, company_user_id)
    if membresia is None or not membresia.is_active:
        raise PermissionError("La membresía no existe o no está activa")
    if membresia.company_id != token_company_id:
        raise PermissionError("El token no corresponde a esa empresa")

    return company_user_id


def exigir_permiso(
    session: Session,
    actor_company_user_id: int | str,
    permission_code: str,
    company_id: Optional[int | str] = None,
) -> CompanyUser:
    """
    Verifica antes de continuar que la membresía obtenida del token esté activa,
    pertenezca a la empresa objetivo (si aplica) y que su rol activo en la base
    tenga activo el permiso solicitado en role_permissions.
    """
    actor_id = int(actor_company_user_id)
    actor = (
        session.query(CompanyUser)
        .filter(CompanyUser.id == actor_id, CompanyUser.is_active.is_(True))
        .first()
    )
    if not actor:
        raise PermissionError("La membresía no existe o no está activa")

    if company_id is not None and str(company_id).strip() != "":
        target_company_id = int(company_id)
        if actor.company_id != target_company_id:
            raise PermissionError("El token no corresponde a esa empresa")

    active_user_role = (
        session.query(CompanyUserRole)
        .join(Role, Role.id == CompanyUserRole.role_id)
        .filter(
            CompanyUserRole.company_user_id == actor.id,
            CompanyUserRole.is_active.is_(True),
            Role.is_active.is_(True),
        )
        .first()
    )
    if not active_user_role:
        raise PermissionError(
            f"El usuario en la membresía {actor.id} no tiene ningún rol activo."
        )

    role = active_user_role.role

    has_permission = (
        session.query(RolePermission)
        .join(Permission, Permission.id == RolePermission.permission_id)
        .filter(
            RolePermission.role_id == role.id,
            RolePermission.is_active.is_(True),
            Permission.code == permission_code,
            Permission.is_active.is_(True),
        )
        .first()
    )

    if not has_permission:
        user_name = actor.user.name if actor.user else f"CompanyUser#{actor.id}"
        raise PermissionError(
            f"Permiso denegado para {user_name} (rol {role.code}): "
            f"no cuenta con el permiso '{permission_code}'."
        )

    return actor


def seed_catalog(session: Session, reset_to_initial: bool = False) -> None:
    """Asegura de forma idempotente los 4 roles y los 10 permisos sin duplicarlos."""
    roles_by_code: dict[str, Role] = {}
    for code, name, description in ROLES_CATALOG:
        role = session.query(Role).filter(Role.code == code).first()
        if not role:
            role = Role(code=code, name=name, description=description, is_active=True)
            session.add(role)
            session.flush()
        else:
            role.name = name
            role.description = description
            role.is_active = True
        roles_by_code[code] = role

    perms_by_code: dict[str, Permission] = {}
    for code, description in PERMISSIONS_CATALOG:
        perm = session.query(Permission).filter(Permission.code == code).first()
        if not perm:
            perm = Permission(
                code=code,
                name=description,
                description=description,
                is_active=True,
            )
            session.add(perm)
            session.flush()
        else:
            perm.name = description
            perm.description = description
            perm.is_active = True
        perms_by_code[code] = perm

    for role_code, perm_codes in INITIAL_ROLE_PERMISSIONS.items():
        role = roles_by_code[role_code]
        existing_rows = (
            session.query(RolePermission)
            .filter(RolePermission.role_id == role.id)
            .all()
        )
        if not existing_rows or reset_to_initial:
            existing_by_perm_id = {rp.permission_id: rp for rp in existing_rows}
            desired_perm_ids = {perms_by_code[c].id for c in perm_codes}

            for perm_code in perm_codes:
                perm = perms_by_code[perm_code]
                if perm.id in existing_by_perm_id:
                    existing_by_perm_id[perm.id].is_active = True
                else:
                    session.add(
                        RolePermission(
                            role_id=role.id,
                            permission_id=perm.id,
                            is_active=True,
                        )
                    )

            if reset_to_initial:
                for perm_id, rp in existing_by_perm_id.items():
                    if perm_id not in desired_perm_ids:
                        rp.is_active = False

    session.commit()


def init_db(reset_to_initial: bool = False) -> None:
    """Crea las tablas si no existen y carga el catálogo inicial sin duplicar."""
    Base.metadata.create_all(bind=db_module.engine)
    with get_session() as session:
        seed_catalog(session, reset_to_initial=reset_to_initial)
