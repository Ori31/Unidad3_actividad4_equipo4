from datetime import date
from decimal import Decimal
from typing import List, Optional
import strawberry
from strawberry.types import Info

from .database import get_session
from .models import (
    Account,
    Company,
    CompanyUser,
    CompanyUserRole,
    Concept,
    Permission,
    Role,
    RolePermission,
    Transaction,
    User,
    crear_token,
    exigir_permiso,
    hash_password,
    leer_actor,
    verify_password,
)
from .services import (
    ZERO,
    calcular_balance_cuenta,
    calcular_balance_general,
    calcular_serie_cuenta,
    calcular_serie_empresa,
    obtener_cuenta_empresa,
    q2,
)


# ============================================================================
# GraphQL Object Types
# ============================================================================


@strawberry.type
class PermissionType:
    id: strawberry.ID
    code: str
    name: str
    description: Optional[str]
    is_active: bool


@strawberry.type
class RoleType:
    id: strawberry.ID
    code: str
    name: str
    description: Optional[str]
    is_active: bool

    @strawberry.field
    def permissions(self) -> List[PermissionType]:
        with get_session() as session:
            rows = (
                session.query(Permission)
                .join(RolePermission, RolePermission.permission_id == Permission.id)
                .filter(
                    RolePermission.role_id == int(self.id),
                    RolePermission.is_active.is_(True),
                    Permission.is_active.is_(True),
                )
                .order_by(Permission.code)
                .all()
            )
            return [_to_permission_type(p) for p in rows]


@strawberry.type
class RolePermissionType:
    id: strawberry.ID
    role_id: strawberry.ID
    permission_id: strawberry.ID
    is_active: bool
    role: RoleType
    permission: PermissionType


@strawberry.type
class UserType:
    """Datos mínimos del usuario. Nunca expone password_hash."""

    id: strawberry.ID
    name: str
    email: str
    is_active: bool


@strawberry.type
class AuthPayload:
    """Respuesta de login con el JWT firmado y los datos mínimos del usuario."""

    token: str
    token_type: str
    user: UserType


@strawberry.type
class CompanyType:
    id: strawberry.ID
    name: str
    rfc: Optional[str]
    currency: str
    is_active: bool


@strawberry.type
class CompanyUserRoleBasicType:
    id: strawberry.ID
    role_id: strawberry.ID
    is_active: bool
    role: RoleType


@strawberry.type
class CompanyUserType:
    id: strawberry.ID
    company_id: strawberry.ID
    user_id: strawberry.ID
    is_admin: bool
    is_active: bool
    user: UserType
    company: CompanyType

    @strawberry.field
    def active_role(self) -> Optional[RoleType]:
        with get_session() as session:
            cur = (
                session.query(CompanyUserRole)
                .join(Role, Role.id == CompanyUserRole.role_id)
                .filter(
                    CompanyUserRole.company_user_id == int(self.id),
                    CompanyUserRole.is_active.is_(True),
                )
                .first()
            )
            if not cur or not cur.role:
                return None
            return _to_role_type(cur.role)


@strawberry.type
class SessionInfoType:
    company_user_id: strawberry.ID
    company_id: strawberry.ID
    company_name: str
    currency: str
    user: UserType
    active_role: Optional[RoleType]
    permissions: List[str]


@strawberry.type
class CompanyUserRoleType:
    id: strawberry.ID
    company_user_id: strawberry.ID
    role_id: strawberry.ID
    is_active: bool
    company_user: CompanyUserType
    role: RoleType


@strawberry.type
class AccountType:
    id: strawberry.ID
    company_id: strawberry.ID
    name: str
    account_number: Optional[str]
    currency: str
    balance: Decimal
    is_active: bool


@strawberry.type
class ConceptType:
    id: strawberry.ID
    company_id: strawberry.ID
    account_id: Optional[strawberry.ID]
    name: str
    concept_type: str
    description: Optional[str]
    is_active: bool


@strawberry.type
class TransactionType:
    id: strawberry.ID
    company_id: strawberry.ID
    account_id: strawberry.ID
    account_name: Optional[str]
    concept_id: Optional[strawberry.ID]
    concept_name: Optional[str]
    created_by_company_user_id: Optional[strawberry.ID]
    amount: Decimal
    transaction_type: str
    transaction_date: date
    description: Optional[str]
    is_active: bool


# ============================================================================
# Financial Balances & Time Series Types (Unidad III · Actividad 4)
# ============================================================================


@strawberry.type
class FinancialPoint:
    date: date
    total_income: Decimal
    total_expense: Decimal
    net: Decimal
    balance: Decimal


@strawberry.type
class AccountFinancialSeries:
    account_id: strawberry.ID
    account_name: str
    currency: str
    from_date: date
    to_date: date
    opening_balance: Decimal
    closing_balance: Decimal
    points: List[FinancialPoint]


@strawberry.type
class CompanyFinancialSeries:
    company_id: strawberry.ID
    currency: str
    from_date: date
    to_date: date
    opening_balance: Decimal
    closing_balance: Decimal
    points: List[FinancialPoint]


@strawberry.type
class AccountBalance:
    account_id: strawberry.ID
    account_name: str
    currency: str
    from_date: date
    to_date: date
    opening_balance: Decimal
    total_income: Decimal
    total_expense: Decimal
    profit: Decimal
    closing_balance: Decimal
    is_in_red: bool
    transaction_count: int


@strawberry.type
class GeneralBalance:
    company_id: strawberry.ID
    company_name: str
    currency: str
    from_date: date
    to_date: date
    opening_balance: Decimal
    total_income: Decimal
    total_expense: Decimal
    profit: Decimal
    closing_balance: Decimal
    is_in_red: bool
    accounts_in_red: int
    accounts: List[AccountBalance]


# ============================================================================
# Helper Builders
# ============================================================================


def _to_role_type(role: Role) -> RoleType:
    return RoleType(
        id=strawberry.ID(str(role.id)),
        code=role.code,
        name=role.name,
        description=role.description,
        is_active=role.is_active,
    )


def _to_permission_type(perm: Permission) -> PermissionType:
    return PermissionType(
        id=strawberry.ID(str(perm.id)),
        code=perm.code,
        name=perm.name,
        description=perm.description,
        is_active=perm.is_active,
    )


def _to_role_permission_type(rp: RolePermission) -> RolePermissionType:
    return RolePermissionType(
        id=strawberry.ID(str(rp.id)),
        role_id=strawberry.ID(str(rp.role_id)),
        permission_id=strawberry.ID(str(rp.permission_id)),
        is_active=rp.is_active,
        role=_to_role_type(rp.role),
        permission=_to_permission_type(rp.permission),
    )


def _to_company_user_type(cu: CompanyUser) -> CompanyUserType:
    return CompanyUserType(
        id=strawberry.ID(str(cu.id)),
        company_id=strawberry.ID(str(cu.company_id)),
        user_id=strawberry.ID(str(cu.user_id)),
        is_admin=cu.is_admin,
        is_active=cu.is_active,
        user=UserType(
            id=strawberry.ID(str(cu.user.id)),
            name=cu.user.name,
            email=cu.user.email,
            is_active=cu.user.is_active,
        ),
        company=CompanyType(
            id=strawberry.ID(str(cu.company.id)),
            name=cu.company.name,
            rfc=cu.company.rfc,
            currency=cu.company.currency or "MXN",
            is_active=cu.company.is_active,
        ),
    )


def _to_account_balance_type(data: dict) -> AccountBalance:
    return AccountBalance(
        account_id=strawberry.ID(str(data["account_id"])),
        account_name=data["account_name"],
        currency=data["currency"],
        from_date=data["from_date"],
        to_date=data["to_date"],
        opening_balance=data["opening_balance"],
        total_income=data["total_income"],
        total_expense=data["total_expense"],
        profit=data["profit"],
        closing_balance=data["closing_balance"],
        is_in_red=data["is_in_red"],
        transaction_count=data["transaction_count"],
    )


def _to_financial_point(pt: dict) -> FinancialPoint:
    return FinancialPoint(
        date=pt["date"],
        total_income=pt["total_income"],
        total_expense=pt["total_expense"],
        net=pt["net"],
        balance=pt["balance"],
    )


def _to_transaction_type(tx: Transaction) -> TransactionType:
    return TransactionType(
        id=strawberry.ID(str(tx.id)),
        company_id=strawberry.ID(str(tx.company_id)),
        account_id=strawberry.ID(str(tx.account_id)),
        account_name=tx.account.name if tx.account else None,
        concept_id=strawberry.ID(str(tx.concept_id)) if tx.concept_id else None,
        concept_name=tx.concept.name if tx.concept else None,
        created_by_company_user_id=(
            strawberry.ID(str(tx.created_by_company_user_id))
            if tx.created_by_company_user_id
            else None
        ),
        amount=q2(tx.amount),
        transaction_type=tx.transaction_type,
        transaction_date=tx.transaction_date,
        description=tx.description,
        is_active=tx.is_active,
    )


# ============================================================================
# Input Types
# ============================================================================


@strawberry.input
class LoginInput:
    email: str
    password: str
    company_id: Optional[strawberry.ID] = None


@strawberry.input
class CreateCompanyInput:
    name: str
    rfc: Optional[str] = None
    currency: Optional[str] = "MXN"


@strawberry.input
class CreateCompanyAdminInput:
    company_name: str
    user_name: str
    user_email: str
    password: str = "secreto"
    rfc: Optional[str] = None


@strawberry.input
class CreateCompanyUserInput:
    user_name: str
    user_email: str
    password: str = "secreto"
    role_code: Optional[str] = "CONSULTA"


@strawberry.input
class DeactivateCompanyUserInput:
    company_user_id: strawberry.ID


@strawberry.input
class AssignRoleInput:
    company_user_id: strawberry.ID
    role_id: Optional[strawberry.ID] = None
    role_code: Optional[str] = None


@strawberry.input
class AssignPermissionToRoleInput:
    role_id: strawberry.ID
    permission_id: strawberry.ID


@strawberry.input
class SetRolePermissionsInput:
    role_id: strawberry.ID
    permission_codes: List[str]


@strawberry.input
class CreateAccountInput:
    name: str
    account_number: Optional[str] = None
    currency: Optional[str] = "MXN"
    balance: Optional[Decimal] = ZERO


@strawberry.input
class CreateConceptInput:
    name: str
    concept_type: Optional[str] = "INGRESO"
    account_id: Optional[strawberry.ID] = None
    description: Optional[str] = None


@strawberry.input
class AssignConceptToAccountInput:
    concept_id: strawberry.ID
    account_id: strawberry.ID


@strawberry.input
class CreateTransactionInput:
    account_id: strawberry.ID
    amount: Decimal
    transaction_type: Optional[str] = "INGRESO"
    transaction_date: Optional[date] = None
    concept_id: Optional[strawberry.ID] = None
    description: Optional[str] = None


@strawberry.input
class DeactivateTransactionInput:
    transaction_id: strawberry.ID


# ============================================================================
# Queries
# ============================================================================


@strawberry.type
class Query:
    @strawberry.field(
        description="Información de la sesión autenticada desde el JWT."
    )
    def me(self, info: Info) -> SessionInfoType:
        with get_session() as session:
            actor_id = leer_actor(session, info)
            actor = session.get(CompanyUser, actor_id)
            if not actor or not actor.is_active:
                raise PermissionError("La membresía no existe o no está activa")

            cur = (
                session.query(CompanyUserRole)
                .join(Role, Role.id == CompanyUserRole.role_id)
                .filter(
                    CompanyUserRole.company_user_id == actor.id,
                    CompanyUserRole.is_active.is_(True),
                    Role.is_active.is_(True),
                )
                .first()
            )
            active_role = _to_role_type(cur.role) if cur and cur.role else None
            perm_codes: List[str] = []
            if cur and cur.role:
                perms = (
                    session.query(Permission.code)
                    .join(
                        RolePermission, RolePermission.permission_id == Permission.id
                    )
                    .filter(
                        RolePermission.role_id == cur.role.id,
                        RolePermission.is_active.is_(True),
                        Permission.is_active.is_(True),
                    )
                    .order_by(Permission.code)
                    .all()
                )
                perm_codes = [row[0] for row in perms]

            return SessionInfoType(
                company_user_id=strawberry.ID(str(actor.id)),
                company_id=strawberry.ID(str(actor.company_id)),
                company_name=actor.company.name,
                currency=actor.company.currency or "MXN",
                user=UserType(
                    id=strawberry.ID(str(actor.user.id)),
                    name=actor.user.name,
                    email=actor.user.email,
                    is_active=actor.user.is_active,
                ),
                active_role=active_role,
                permissions=perm_codes,
            )

    @strawberry.field(
        description="Balance de una cuenta para un período. Requiere accounts.read y transactions.read."
    )
    def account_balance(
        self,
        info: Info,
        account_id: strawberry.ID,
        from_date: date,
        to_date: date,
    ) -> AccountBalance:
        with get_session() as session:
            actor_id = leer_actor(session, info)
            actor = exigir_permiso(session, actor_id, "accounts.read")
            exigir_permiso(session, actor_id, "transactions.read")

            account = obtener_cuenta_empresa(session, actor.company_id, int(account_id))
            data = calcular_balance_cuenta(
                session, actor.company_id, account, from_date, to_date
            )
            return _to_account_balance_type(data)

    @strawberry.field(
        description="Balance consolidado de la empresa autenticada. Requiere accounts.read y transactions.read."
    )
    def general_balance(
        self,
        info: Info,
        from_date: date,
        to_date: date,
    ) -> GeneralBalance:
        with get_session() as session:
            actor_id = leer_actor(session, info)
            actor = exigir_permiso(session, actor_id, "accounts.read")
            exigir_permiso(session, actor_id, "transactions.read")

            company = session.get(Company, actor.company_id)
            if not company:
                raise PermissionError("Empresa no encontrada.")

            data = calcular_balance_general(session, company, from_date, to_date)
            return GeneralBalance(
                company_id=strawberry.ID(str(data["company_id"])),
                company_name=data["company_name"],
                currency=data["currency"],
                from_date=data["from_date"],
                to_date=data["to_date"],
                opening_balance=data["opening_balance"],
                total_income=data["total_income"],
                total_expense=data["total_expense"],
                profit=data["profit"],
                closing_balance=data["closing_balance"],
                is_in_red=data["is_in_red"],
                accounts_in_red=data["accounts_in_red"],
                accounts=[_to_account_balance_type(a) for a in data["accounts"]],
            )

    @strawberry.field(
        description="Serie diaria de ingresos, egresos y saldo acumulado por cuenta. Requiere accounts.read y transactions.read."
    )
    def account_financial_series(
        self,
        info: Info,
        account_id: strawberry.ID,
        from_date: date,
        to_date: date,
    ) -> AccountFinancialSeries:
        with get_session() as session:
            actor_id = leer_actor(session, info)
            actor = exigir_permiso(session, actor_id, "accounts.read")
            exigir_permiso(session, actor_id, "transactions.read")

            account = obtener_cuenta_empresa(session, actor.company_id, int(account_id))
            data = calcular_serie_cuenta(
                session, actor.company_id, account, from_date, to_date
            )
            return AccountFinancialSeries(
                account_id=strawberry.ID(str(data["account_id"])),
                account_name=data["account_name"],
                currency=data["currency"],
                from_date=data["from_date"],
                to_date=data["to_date"],
                opening_balance=data["opening_balance"],
                closing_balance=data["closing_balance"],
                points=[_to_financial_point(p) for p in data["points"]],
            )

    @strawberry.field(
        description="Serie diaria consolidada de la empresa autenticada. Requiere accounts.read y transactions.read."
    )
    def company_financial_series(
        self,
        info: Info,
        from_date: date,
        to_date: date,
    ) -> CompanyFinancialSeries:
        with get_session() as session:
            actor_id = leer_actor(session, info)
            actor = exigir_permiso(session, actor_id, "accounts.read")
            exigir_permiso(session, actor_id, "transactions.read")

            company = session.get(Company, actor.company_id)
            if not company:
                raise PermissionError("Empresa no encontrada.")

            data = calcular_serie_empresa(session, company, from_date, to_date)
            return CompanyFinancialSeries(
                company_id=strawberry.ID(str(data["company_id"])),
                currency=data["currency"],
                from_date=data["from_date"],
                to_date=data["to_date"],
                opening_balance=data["opening_balance"],
                closing_balance=data["closing_balance"],
                points=[_to_financial_point(p) for p in data["points"]],
            )

    @strawberry.field(description="Catálogo de roles del sistema. Requiere roles.read.")
    def roles(self, info: Info) -> List[RoleType]:
        with get_session() as session:
            actor_id = leer_actor(session, info)
            exigir_permiso(session, actor_id, "roles.read")
            rows = (
                session.query(Role)
                .filter(Role.is_active.is_(True))
                .order_by(Role.id)
                .all()
            )
            return [_to_role_type(r) for r in rows]

    @strawberry.field(
        description="Catálogo de permisos disponibles. Requiere roles.read."
    )
    def permission_catalog(self, info: Info) -> List[PermissionType]:
        with get_session() as session:
            actor_id = leer_actor(session, info)
            exigir_permiso(session, actor_id, "roles.read")
            rows = session.query(Permission).order_by(Permission.id).all()
            return [_to_permission_type(p) for p in rows]

    @strawberry.field(
        description="Consulta la lista de permisos activos de un rol. Requiere roles.read."
    )
    def preview_role_permissions(
        self,
        info: Info,
        role_id: Optional[strawberry.ID] = None,
        role_code: Optional[str] = None,
    ) -> List[RolePermissionType]:
        with get_session() as session:
            actor_id = leer_actor(session, info)
            exigir_permiso(session, actor_id, "roles.read")
            query = (
                session.query(RolePermission)
                .join(Role, Role.id == RolePermission.role_id)
                .join(Permission, Permission.id == RolePermission.permission_id)
                .filter(RolePermission.is_active.is_(True))
            )
            if role_id is not None:
                query = query.filter(RolePermission.role_id == int(role_id))
            if role_code is not None:
                query = query.filter(Role.code == role_code.strip().upper())
            rows = query.order_by(Role.code, Permission.code).all()
            return [_to_role_permission_type(rp) for rp in rows]

    @strawberry.field(
        description="Lista las cuentas activas de la empresa autenticada. Requiere accounts.read."
    )
    def accounts(self, info: Info) -> List[AccountType]:
        with get_session() as session:
            actor_id = leer_actor(session, info)
            actor = exigir_permiso(session, actor_id, "accounts.read")
            rows = (
                session.query(Account)
                .filter(
                    Account.company_id == actor.company_id,
                    Account.is_active.is_(True),
                )
                .order_by(Account.id)
                .all()
            )
            return [
                AccountType(
                    id=strawberry.ID(str(a.id)),
                    company_id=strawberry.ID(str(a.company_id)),
                    name=a.name,
                    account_number=a.account_number,
                    currency=a.currency or "MXN",
                    balance=q2(a.balance),
                    is_active=a.is_active,
                )
                for a in rows
            ]

    @strawberry.field(
        description="Lista los conceptos de la empresa autenticada. Requiere concepts.read."
    )
    def concepts(self, info: Info) -> List[ConceptType]:
        with get_session() as session:
            actor_id = leer_actor(session, info)
            actor = exigir_permiso(session, actor_id, "concepts.read")
            rows = (
                session.query(Concept)
                .filter(
                    Concept.company_id == actor.company_id,
                    Concept.is_active.is_(True),
                )
                .order_by(Concept.id)
                .all()
            )
            return [
                ConceptType(
                    id=strawberry.ID(str(c.id)),
                    company_id=strawberry.ID(str(c.company_id)),
                    account_id=(
                        strawberry.ID(str(c.account_id)) if c.account_id else None
                    ),
                    name=c.name,
                    concept_type=c.concept_type or "INGRESO",
                    description=c.description,
                    is_active=c.is_active,
                )
                for c in rows
            ]

    @strawberry.field(
        description="Lista los movimientos financieros de la empresa autenticada. Requiere transactions.read."
    )
    def transactions(
        self,
        info: Info,
        account_id: Optional[strawberry.ID] = None,
        from_date: Optional[date] = None,
        to_date: Optional[date] = None,
        include_inactive: bool = False,
    ) -> List[TransactionType]:
        with get_session() as session:
            actor_id = leer_actor(session, info)
            actor = exigir_permiso(session, actor_id, "transactions.read")

            query = session.query(Transaction).filter(
                Transaction.company_id == actor.company_id
            )
            if not include_inactive:
                query = query.filter(Transaction.is_active.is_(True))
            if account_id is not None:
                obtener_cuenta_empresa(session, actor.company_id, int(account_id))
                query = query.filter(Transaction.account_id == int(account_id))
            if from_date is not None:
                query = query.filter(Transaction.transaction_date >= from_date)
            if to_date is not None:
                query = query.filter(Transaction.transaction_date <= to_date)

            rows = query.order_by(
                Transaction.transaction_date.desc(), Transaction.id.desc()
            ).all()
            return [_to_transaction_type(t) for t in rows]

    @strawberry.field(
        description="Lista las membresías de la empresa autenticada. Requiere company.users.read."
    )
    def company_users(self, info: Info) -> List[CompanyUserType]:
        with get_session() as session:
            actor_id = leer_actor(session, info)
            actor = exigir_permiso(session, actor_id, "company.users.read")
            rows = (
                session.query(CompanyUser)
                .filter(CompanyUser.company_id == actor.company_id)
                .order_by(CompanyUser.id)
                .all()
            )
            return [_to_company_user_type(cu) for cu in rows]


# ============================================================================
# Mutations
# ============================================================================


@strawberry.type
class Mutation:
    @strawberry.mutation(
        description="Autentica con correo y contraseña y devuelve un JWT firmado con HS256 (30 min)."
    )
    def login(self, input: LoginInput) -> AuthPayload:
        with get_session() as session:
            email = input.email.strip().lower()
            user = (
                session.query(User)
                .filter(User.email == email, User.is_active.is_(True))
                .first()
            )
            if not user or not verify_password(input.password, user.password_hash):
                raise PermissionError(
                    "Credenciales inválidas: correo o contraseña incorrectos"
                )

            query_cu = session.query(CompanyUser).filter(
                CompanyUser.user_id == user.id,
                CompanyUser.is_active.is_(True),
            )
            if input.company_id is not None:
                query_cu = query_cu.filter(
                    CompanyUser.company_id == int(input.company_id)
                )

            membresia = query_cu.order_by(CompanyUser.id).first()
            if not membresia:
                raise PermissionError(
                    "El usuario no tiene una membresía activa en la empresa"
                )

            token = crear_token(
                company_user_id=membresia.id,
                company_id=membresia.company_id,
            )
            return AuthPayload(
                token=token,
                token_type="bearer",
                user=UserType(
                    id=strawberry.ID(str(user.id)),
                    name=user.name,
                    email=user.email,
                    is_active=user.is_active,
                ),
            )

    @strawberry.mutation(
        description="Crea una empresa nueva (no pide token inicial)."
    )
    def create_company(self, input: CreateCompanyInput) -> CompanyType:
        with get_session() as session:
            company = (
                session.query(Company)
                .filter(Company.name == input.name.strip())
                .first()
            )
            if not company:
                company = Company(
                    name=input.name.strip(),
                    rfc=input.rfc,
                    currency=(input.currency or "MXN").upper(),
                    is_active=True,
                )
                session.add(company)
                session.commit()
                session.refresh(company)
            return CompanyType(
                id=strawberry.ID(str(company.id)),
                name=company.name,
                rfc=company.rfc,
                currency=company.currency or "MXN",
                is_active=company.is_active,
            )

    @strawberry.mutation(
        description="Crea una empresa y su primer administrador (no pide token inicial)."
    )
    def create_company_admin(self, input: CreateCompanyAdminInput) -> CompanyUserType:
        with get_session() as session:
            company = (
                session.query(Company)
                .filter(Company.name == input.company_name.strip())
                .first()
            )
            if not company:
                company = Company(
                    name=input.company_name.strip(),
                    rfc=input.rfc,
                    currency="MXN",
                    is_active=True,
                )
                session.add(company)
                session.flush()

            email = input.user_email.strip().lower()
            user = session.query(User).filter(User.email == email).first()
            if not user:
                user = User(
                    name=input.user_name.strip(),
                    email=email,
                    password_hash=hash_password(input.password),
                    is_active=True,
                )
                session.add(user)
                session.flush()
            else:
                user.password_hash = hash_password(input.password)
                user.is_active = True

            company_user = (
                session.query(CompanyUser)
                .filter(
                    CompanyUser.company_id == company.id,
                    CompanyUser.user_id == user.id,
                )
                .first()
            )
            if not company_user:
                company_user = CompanyUser(
                    company_id=company.id,
                    user_id=user.id,
                    is_admin=True,
                    is_active=True,
                )
                session.add(company_user)
                session.flush()
            else:
                company_user.is_admin = True
                company_user.is_active = True

            admin_role = (
                session.query(Role).filter(Role.code == "ADMINISTRADOR").first()
            )
            if not admin_role:
                raise ValueError("El rol ADMINISTRADOR no existe en el catálogo.")

            for cur in (
                session.query(CompanyUserRole)
                .filter(CompanyUserRole.company_user_id == company_user.id)
                .all()
            ):
                cur.is_active = False

            admin_cur = (
                session.query(CompanyUserRole)
                .filter(
                    CompanyUserRole.company_user_id == company_user.id,
                    CompanyUserRole.role_id == admin_role.id,
                )
                .first()
            )
            if admin_cur:
                admin_cur.is_active = True
            else:
                session.add(
                    CompanyUserRole(
                        company_user_id=company_user.id,
                        role_id=admin_role.id,
                        is_active=True,
                    )
                )

            session.commit()
            session.refresh(company_user)
            return _to_company_user_type(company_user)

    @strawberry.mutation(
        description="Invita un usuario a la empresa del token. Requiere company.users.write."
    )
    def create_company_user(
        self,
        info: Info,
        input: CreateCompanyUserInput,
    ) -> CompanyUserType:
        with get_session() as session:
            actor_id = leer_actor(session, info)
            actor = exigir_permiso(session, actor_id, "company.users.write")

            email = input.user_email.strip().lower()
            user = session.query(User).filter(User.email == email).first()
            if not user:
                user = User(
                    name=input.user_name.strip(),
                    email=email,
                    password_hash=hash_password(input.password),
                    is_active=True,
                )
                session.add(user)
                session.flush()
            else:
                user.password_hash = hash_password(input.password)
                user.is_active = True

            company_user = (
                session.query(CompanyUser)
                .filter(
                    CompanyUser.company_id == actor.company_id,
                    CompanyUser.user_id == user.id,
                )
                .first()
            )
            if not company_user:
                company_user = CompanyUser(
                    company_id=actor.company_id,
                    user_id=user.id,
                    is_admin=False,
                    is_active=True,
                )
                session.add(company_user)
                session.flush()
            else:
                company_user.is_active = True

            if input.role_code:
                role = (
                    session.query(Role)
                    .filter(
                        Role.code == input.role_code.strip().upper(),
                        Role.is_active.is_(True),
                    )
                    .first()
                )
                if role:
                    for cur in (
                        session.query(CompanyUserRole)
                        .filter(CompanyUserRole.company_user_id == company_user.id)
                        .all()
                    ):
                        cur.is_active = False
                    existing_cur = (
                        session.query(CompanyUserRole)
                        .filter(
                            CompanyUserRole.company_user_id == company_user.id,
                            CompanyUserRole.role_id == role.id,
                        )
                        .first()
                    )
                    if existing_cur:
                        existing_cur.is_active = True
                    else:
                        session.add(
                            CompanyUserRole(
                                company_user_id=company_user.id,
                                role_id=role.id,
                                is_active=True,
                            )
                        )
                    company_user.is_admin = role.code == "ADMINISTRADOR"

            session.commit()
            session.refresh(company_user)
            return _to_company_user_type(company_user)

    @strawberry.mutation(
        description="Desactiva la membresía de un usuario en la empresa. Requiere company.users.write."
    )
    def deactivate_company_user(
        self,
        info: Info,
        input: DeactivateCompanyUserInput,
    ) -> CompanyUserType:
        with get_session() as session:
            actor_id = leer_actor(session, info)
            target_cu = session.get(CompanyUser, int(input.company_user_id))
            if not target_cu:
                raise ValueError("Membresía no encontrada.")

            exigir_permiso(
                session,
                actor_id,
                "company.users.write",
                company_id=target_cu.company_id,
            )
            target_cu.is_active = False
            session.commit()
            session.refresh(target_cu)
            return _to_company_user_type(target_cu)

    @strawberry.mutation(
        description="Asigna un rol a una membresía desactivando el anterior. Requiere roles.write."
    )
    def assign_role(
        self,
        info: Info,
        input: AssignRoleInput,
    ) -> CompanyUserRoleType:
        with get_session() as session:
            actor_id = leer_actor(session, info)
            target_cu = session.get(CompanyUser, int(input.company_user_id))
            if not target_cu:
                raise ValueError("Membresía no encontrada.")

            exigir_permiso(
                session,
                actor_id,
                "roles.write",
                company_id=target_cu.company_id,
            )

            role = None
            if input.role_id is not None:
                role = (
                    session.query(Role)
                    .filter(Role.id == int(input.role_id), Role.is_active.is_(True))
                    .first()
                )
            elif input.role_code is not None:
                role = (
                    session.query(Role)
                    .filter(
                        Role.code == input.role_code.strip().upper(),
                        Role.is_active.is_(True),
                    )
                    .first()
                )

            if not role:
                raise ValueError("Rol no encontrado o inactivo.")

            existing_roles = (
                session.query(CompanyUserRole)
                .filter(CompanyUserRole.company_user_id == target_cu.id)
                .all()
            )
            target_cur = None
            for cur in existing_roles:
                if cur.role_id == role.id:
                    target_cur = cur
                else:
                    cur.is_active = False

            if target_cur is not None:
                target_cur.is_active = True
            else:
                target_cur = CompanyUserRole(
                    company_user_id=target_cu.id,
                    role_id=role.id,
                    is_active=True,
                )
                session.add(target_cur)

            target_cu.is_admin = role.code == "ADMINISTRADOR"
            session.commit()
            session.refresh(target_cur)
            return CompanyUserRoleType(
                id=strawberry.ID(str(target_cur.id)),
                company_user_id=strawberry.ID(str(target_cur.company_user_id)),
                role_id=strawberry.ID(str(target_cur.role_id)),
                is_active=target_cur.is_active,
                company_user=_to_company_user_type(target_cur.company_user),
                role=_to_role_type(target_cur.role),
            )

    @strawberry.mutation(
        description="Reemplaza la lista activa de permisos de un rol. Requiere roles.write."
    )
    def set_role_permissions(
        self,
        info: Info,
        input: SetRolePermissionsInput,
    ) -> List[RolePermissionType]:
        with get_session() as session:
            actor_id = leer_actor(session, info)
            exigir_permiso(session, actor_id, "roles.write")

            role = session.get(Role, int(input.role_id))
            if not role or not role.is_active:
                raise ValueError("Rol no encontrado o inactivo.")

            desired_codes = {c.strip() for c in input.permission_codes}
            perms = (
                session.query(Permission)
                .filter(Permission.code.in_(desired_codes))
                .all()
            )
            desired_ids = {p.id for p in perms}

            existing = (
                session.query(RolePermission)
                .filter(RolePermission.role_id == role.id)
                .all()
            )
            existing_map = {rp.permission_id: rp for rp in existing}

            for p in perms:
                if p.id in existing_map:
                    existing_map[p.id].is_active = True
                else:
                    session.add(
                        RolePermission(
                            role_id=role.id,
                            permission_id=p.id,
                            is_active=True,
                        )
                    )

            for perm_id, rp in existing_map.items():
                if perm_id not in desired_ids:
                    rp.is_active = False

            session.commit()
            rows = (
                session.query(RolePermission)
                .filter(
                    RolePermission.role_id == role.id,
                    RolePermission.is_active.is_(True),
                )
                .all()
            )
            return [_to_role_permission_type(r) for r in rows]

    @strawberry.mutation(
        description="Crea una cuenta bancaria/contable en la empresa del token. Requiere accounts.write."
    )
    def create_account(
        self,
        info: Info,
        input: CreateAccountInput,
    ) -> AccountType:
        with get_session() as session:
            actor_id = leer_actor(session, info)
            actor = exigir_permiso(session, actor_id, "accounts.write")

            account = Account(
                company_id=actor.company_id,
                name=input.name.strip(),
                account_number=input.account_number,
                currency=(input.currency or "MXN").upper(),
                balance=q2(input.balance),
                is_active=True,
            )
            session.add(account)
            session.commit()
            session.refresh(account)
            return AccountType(
                id=strawberry.ID(str(account.id)),
                company_id=strawberry.ID(str(account.company_id)),
                name=account.name,
                account_number=account.account_number,
                currency=account.currency,
                balance=q2(account.balance),
                is_active=account.is_active,
            )

    @strawberry.mutation(
        description="Crea un concepto en la empresa del token. Requiere concepts.write."
    )
    def create_concept(
        self,
        info: Info,
        input: CreateConceptInput,
    ) -> ConceptType:
        with get_session() as session:
            actor_id = leer_actor(session, info)
            actor = exigir_permiso(session, actor_id, "concepts.write")

            target_account_id = None
            if input.account_id is not None:
                acc = obtener_cuenta_empresa(
                    session, actor.company_id, int(input.account_id)
                )
                target_account_id = acc.id

            c_type = (input.concept_type or "INGRESO").strip().upper()
            if c_type not in {"INGRESO", "EGRESO"}:
                raise ValueError("conceptType debe ser INGRESO o EGRESO.")

            concept = Concept(
                company_id=actor.company_id,
                account_id=target_account_id,
                name=input.name.strip(),
                concept_type=c_type,
                description=input.description,
                is_active=True,
            )
            session.add(concept)
            session.commit()
            session.refresh(concept)
            return ConceptType(
                id=strawberry.ID(str(concept.id)),
                company_id=strawberry.ID(str(concept.company_id)),
                account_id=(
                    strawberry.ID(str(concept.account_id))
                    if concept.account_id
                    else None
                ),
                name=concept.name,
                concept_type=concept.concept_type,
                description=concept.description,
                is_active=concept.is_active,
            )

    @strawberry.mutation(
        description="Asocia un concepto existente a una cuenta de la misma empresa. Requiere concepts.write."
    )
    def assign_concept_to_account(
        self,
        info: Info,
        input: AssignConceptToAccountInput,
    ) -> ConceptType:
        with get_session() as session:
            actor_id = leer_actor(session, info)
            actor = exigir_permiso(session, actor_id, "concepts.write")

            concept = (
                session.query(Concept)
                .filter(
                    Concept.id == int(input.concept_id),
                    Concept.company_id == actor.company_id,
                )
                .first()
            )
            if not concept:
                raise ValueError("Concepto no encontrado en la empresa del token.")

            acc = obtener_cuenta_empresa(
                session, actor.company_id, int(input.account_id)
            )
            concept.account_id = acc.id
            session.commit()
            session.refresh(concept)
            return ConceptType(
                id=strawberry.ID(str(concept.id)),
                company_id=strawberry.ID(str(concept.company_id)),
                account_id=strawberry.ID(str(concept.account_id)),
                name=concept.name,
                concept_type=concept.concept_type,
                description=concept.description,
                is_active=concept.is_active,
            )

    @strawberry.mutation(
        description="Registra un movimiento financiero en una cuenta con Decimal y transactionDate. Requiere transactions.write."
    )
    def create_transaction(
        self,
        info: Info,
        input: CreateTransactionInput,
    ) -> TransactionType:
        with get_session() as session:
            actor_id = leer_actor(session, info)
            actor = exigir_permiso(session, actor_id, "transactions.write")

            account = obtener_cuenta_empresa(
                session, actor.company_id, int(input.account_id)
            )

            target_concept_id = None
            if input.concept_id is not None:
                concept = (
                    session.query(Concept)
                    .filter(
                        Concept.id == int(input.concept_id),
                        Concept.company_id == actor.company_id,
                        Concept.is_active.is_(True),
                    )
                    .first()
                )
                if not concept:
                    raise ValueError(
                        "El concepto indicado no existe o no pertenece a la empresa autenticada."
                    )
                target_concept_id = concept.id

            tx_type = (input.transaction_type or "INGRESO").strip().upper()
            if tx_type not in {"INGRESO", "EGRESO"}:
                raise ValueError("transactionType debe ser INGRESO o EGRESO.")

            amount = q2(input.amount)
            if amount <= ZERO:
                raise ValueError("El importe debe ser mayor a 0.00.")

            tx_date = input.transaction_date or date.today()

            tx = Transaction(
                company_id=actor.company_id,
                account_id=account.id,
                concept_id=target_concept_id,
                created_by_company_user_id=actor.id,
                amount=amount,
                transaction_type=tx_type,
                transaction_date=tx_date,
                description=input.description,
                is_active=True,
            )
            session.add(tx)

            current_bal = q2(account.balance)
            if tx_type == "EGRESO":
                account.balance = q2(current_bal - amount)
            else:
                account.balance = q2(current_bal + amount)

            session.commit()
            session.refresh(tx)
            return _to_transaction_type(tx)

    @strawberry.mutation(
        description="Desactiva un movimiento financiero (soft delete) excluyéndolo de balances y gráficas. Requiere transactions.write."
    )
    def deactivate_transaction(
        self,
        info: Info,
        input: DeactivateTransactionInput,
    ) -> TransactionType:
        with get_session() as session:
            actor_id = leer_actor(session, info)
            actor = exigir_permiso(session, actor_id, "transactions.write")

            tx = (
                session.query(Transaction)
                .filter(
                    Transaction.id == int(input.transaction_id),
                    Transaction.company_id == actor.company_id,
                )
                .first()
            )
            if not tx:
                raise PermissionError(
                    "Movimiento no encontrado en la empresa autenticada."
                )

            if tx.is_active:
                tx.is_active = False
                acc = tx.account
                if acc:
                    current_bal = q2(acc.balance)
                    if tx.transaction_type == "EGRESO":
                        acc.balance = q2(current_bal + q2(tx.amount))
                    else:
                        acc.balance = q2(current_bal - q2(tx.amount))
                session.commit()
                session.refresh(tx)

            return _to_transaction_type(tx)


schema = strawberry.Schema(query=Query, mutation=Mutation)
