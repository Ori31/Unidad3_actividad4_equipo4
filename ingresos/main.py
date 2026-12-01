from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from strawberry.fastapi import GraphQLRouter

from .models import init_db
from .schema import schema

DASHBOARD_DIR = Path(__file__).resolve().parent.parent / "dashboard"


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db(reset_to_initial=False)
    yield


app = FastAPI(
    title="Sistema General de Ingresos · Unidad III Actividad 4 (Equipo 4)",
    description=(
        "Visualización gráfica de información financiera sobre GraphQL (Strawberry), "
        "JWT (HS256), RBAC, balances y series diarias con Decimal sobre MySQL/SQLAlchemy."
    ),
    version="3.4.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

router = GraphQLRouter(schema, graphql_ide="graphiql")
app.include_router(router, prefix="/graphql")

if DASHBOARD_DIR.exists():
    app.mount("/dashboard", StaticFiles(directory=str(DASHBOARD_DIR), html=True), name="dashboard")


@app.get("/", include_in_schema=False)
def root_dashboard():
    index_file = DASHBOARD_DIR / "index.html"
    if index_file.exists():
        return FileResponse(str(index_file))
    return RedirectResponse(url="/graphql")
