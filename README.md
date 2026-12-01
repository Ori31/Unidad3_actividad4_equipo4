# Sistema General de Ingresos · Visualización Gráfica de Información Financiera

**Unidad III · Actividad 4 (Actividad #15)**  
**Tecnológico de Software · TSU en Desarrollo e Innovación de Software**  
**Asignatura:** Fundamentos de Arquitectura de Software y Desarrollo Backend  
**Equipo 4:**
- Angel Abraham Lugo Saenz (`SW2409052`)
- Juan Jose Zapata Buenfil (`SW2509044`)
- Josue Enmanuel Poot Mateo (`SW2509033`)
- Sergio Orion Huerta Martinez (`SW2509012`)
- Diego Ramirez Magaña (`SW2509051`)

---

## Arquitectura y herramientas

- **Backend:** Python 3.12 · FastAPI · Strawberry GraphQL (`/graphql`) · SQLAlchemy 2 · PyJWT (`HS256`) · MySQL 8.0 (con fallback automático a SQLite para pruebas locales aisladas).
- **Dashboard y visualización:** HTML5 + CSS3 + JavaScript modular integrado en el mismo servidor (`/`) utilizando **Chart.js 4.4.7** (`dashboard/vendor/chart.umd.min.js`, servido localmente sin dependencia de internet).
- **Regla de fuente única de verdad:** Todas las series diarias (`accountFinancialSeries`, `companyFinancialSeries`) y balances (`accountBalance`, `generalBalance`) se calculan en el servidor con `Decimal` a partir de `transactions` activas (`is_active = True`) filtradas por `transactionDate` y por la empresa del JWT. Chart.js únicamente renderiza los puntos devueltos por GraphQL.

### Estructura del proyecto

```text
unidad3_actividad4_equipo4/
├── ingresos/                    # Backend FastAPI + Strawberry GraphQL + SQLAlchemy
│   ├── database.py              # Conexión MySQL / SQLAlchemy
│   ├── models.py                # Tablas, JWT HS256 y control de acceso RBAC
│   ├── services.py              # Reglas financieras con Decimal y series diarias
│   ├── schema.py                # Queries y mutations GraphQL
│   ├── seed_demo.py             # Carga/restauración reproducible (SEED=20261130)
│   └── main.py                  # Servidor FastAPI (/graphql y dashboard en /)
├── dashboard/                   # Cliente web integrado (Login, Financiero, Gráficas, Admin)
│   ├── index.html
│   ├── styles.css
│   ├── charts.js                # Gráficas Chart.js 4 (por cuenta, comparación, empresa)
│   ├── app.js                   # Consumo GraphQL con Bearer JWT y filtro único de fechas
│   └── vendor/chart.umd.min.js  # Chart.js 4.4.7 local
├── tests/                       # Pruebas automatizadas pytest (G01 a G10)
├── scripts/seed_demo.sql        # Script SQL reproducible equivalente para MySQL 8.0
├── variables/                   # Variables JSON para pruebas en GraphiQL
├── evidencias/                  # Capturas legibles de gráficas y casos G01 a G10
├── operaciones.graphql          # Operaciones GraphQL listas para ejecutar
├── datos_demo.md                # Documentación completa de datos de control y visualización
├── evidencias.md                # Tabla y detalle de comprobaciones G01 a G10
├── guion_exposicion_8min.md     # Guion de exposición (8 min + 2 min preguntas)
├── reporte_actividad_15_equipo4.pdf
├── docker-compose.yml           # Contenedor MySQL 8.0
├── .env.example                 # Variables de ambiente sin secreto real
└── requirements.txt
```

---

## Instrucciones para levantar MySQL, API y Dashboard

### 1. Levantar MySQL 8.0 con Docker Compose

```bash
docker compose up -d
```

Verifica que el contenedor `ingresos_mysql_equipo4` esté saludable (`healthy`):

```bash
docker compose ps
```

### 2. Configurar variables de ambiente (`.env`)

Crea un archivo `.env` a partir de `.env.example` y genera tu secreto JWT localmente:

```bash
cp .env.example .env
python3 -c "import secrets; print(secrets.token_hex(32))"
```

Coloca el secreto generado en `JWT_SECRET` dentro de `.env` (nunca subas `.env` a Git).

### 3. Crear ambiente virtual e instalar dependencias

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 4. Cargar o restaurar los datos de control y visualización

```bash
python3 -m ingresos.seed_demo
```

Esto crea las tablas, la matriz inicial de 4 roles y 10 permisos, las 2 empresas ficticias, los 5 usuarios de prueba (contraseña `secreto`), los datos de control (`26–30 oct 2026`) y los datos de visualización (`1–30 nov 2026`, 48 movimientos activos + 2 inactivos).  
También se incluye el respaldo SQL en `scripts/seed_demo.sql`. Consulta todos los totales esperados en [`datos_demo.md`](datos_demo.md).

### 5. Levantar el servidor (API GraphQL + Dashboard integrado)

```bash
uvicorn ingresos.main:app --host 0.0.0.0 --port 8000 --reload
```

- **Dashboard web (Login, Financiero, Gráficas y Administrativo):** [http://127.0.0.1:8000/](http://127.0.0.1:8000/)
- **GraphiQL (API GraphQL):** [http://127.0.0.1:8000/graphql](http://127.0.0.1:8000/graphql)

### 6. Ejecutar las pruebas automatizadas (G01 a G10)

```bash
pytest -v tests
```

Todas las pruebas corren sobre una base temporal aislada verificando G01, G02, G03, G04, G05, G06, G07, G08, G09, G10 y validación de períodos inválidos.

---

## Credenciales de prueba

Todas las cuentas de demostración usan la contraseña `secreto`:

| Correo | Rol | Uso recomendado en demo |
| :--- | :--- | :--- |
| `ana@empresa.test` | `ADMINISTRADOR` | Acceso completo (finanzas, gráficas y administración) |
| `luis@empresa.test` | `CONTADOR` | Cuentas, conceptos, movimientos y gráficas |
| `maria@empresa.test` | `CAPTURISTA` | Registro de movimientos (G10) y gráficas |
| `pedro@empresa.test` | `CONSULTA` | Ver gráficas en modo solo lectura (G07) |
| `roberto@otraempresa.test` | `ADMINISTRADOR` | Empresa secundaria para pruebas de aislamiento (G09) |
