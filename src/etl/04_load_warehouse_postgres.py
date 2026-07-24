"""
04_load_warehouse_postgres.py
WAREHOUSE LAYER (part 2: load into PostgreSQL)

Deliberately "dumb": all business logic already happened in
03_build_dimensions.py. This script only (a) executes the DDL files in
sql/ddl/ in order, and (b) bulk-loads the pre-built CSVs with COPY, which is
10-50x faster than row-by-row INSERT for a table this size.

Connection: reads a single DATABASE_URL environment variable, e.g.
    postgresql://postgres:yourpassword@localhost:5432/salary_dw

Run:
    export DATABASE_URL="postgresql://postgres:yourpassword@localhost:5432/salary_dw"
    python src/etl/04_load_warehouse_postgres.py
"""

import os
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[2]))
from src.etl.utils.logger import get_logger

log = get_logger("load_warehouse")

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DDL_DIR = PROJECT_ROOT / "sql" / "ddl"
WAREHOUSE_DIR = PROJECT_ROOT / "data" / "warehouse"

DDL_FILES_IN_ORDER = [
    "01_create_schema_and_dims.sql",
    "02_create_fact_table.sql",
    "03_indexes.sql",
    "04_views.sql",
    "05_materialized_views.sql",
    "06_functions_procedures_triggers.sql",
]

# Load order matters: dimensions first, fact table last (FK constraints)
TABLE_LOAD_ORDER = [
    "dim_role_family", "dim_job_title", "dim_geography", "dim_experience",
    "dim_company_size", "dim_employment_type", "dim_remote_status",
    "dim_source", "dim_year", "fact_salary",
]


def get_connection():
    import psycopg2
    dsn = os.environ.get("DATABASE_URL")
    if not dsn:
        log.error("DATABASE_URL environment variable not set. Example:\n"
                   '  export DATABASE_URL="postgresql://postgres:PASSWORD@localhost:5432/salary_dw"')
        raise SystemExit(1)
    return psycopg2.connect(dsn)


def run_ddl(conn):
    with conn.cursor() as cur:
        for filename in DDL_FILES_IN_ORDER:
            path = DDL_DIR / filename
            log.info(f"Executing DDL: {filename}")
            cur.execute(path.read_text())
            conn.commit()
    log.info("All DDL executed successfully")


def load_tables(conn):
    with conn.cursor() as cur:
        cur.execute("SET search_path TO salary_dw;")
        for table in TABLE_LOAD_ORDER:
            csv_path = WAREHOUSE_DIR / f"{table}.csv"
            if not csv_path.exists():
                log.error(f"Missing warehouse CSV: {csv_path}. Run 03_build_dimensions.py first.")
                raise SystemExit(1)
            log.info(f"Loading {table} from {csv_path.name} ...")
            cur.execute(f"TRUNCATE TABLE {table} CASCADE;")
            with open(csv_path, "r") as f:
                # Read just the header row to build an explicit column list.
                # This matters for fact_salary specifically: its table has
                # a loaded_at column with a DEFAULT now() that is NOT in the
                # CSV (it's populated at load time, not exported by
                # 03_build_dimensions.py). A plain "COPY table FROM STDIN"
                # with no column list expects a value for every table
                # column and errors with "missing data for column
                # loaded_at". Listing only the CSV's own columns tells
                # Postgres which columns are being supplied, so it fills
                # every other column (loaded_at) with its DEFAULT instead.
                header_cols = f.readline().strip().split(",")
                col_list = ", ".join(header_cols)
                cur.copy_expert(
                    f"COPY salary_dw.{table} ({col_list}) FROM STDIN WITH (FORMAT csv, NULL '')", f
                )
            cur.execute(f"SELECT COUNT(*) FROM salary_dw.{table};")
            n = cur.fetchone()[0]
            log.info(f"{table}: {n:,} rows loaded")
        conn.commit()
    log.info("All tables loaded successfully")


def main():
    log.info("=== WAREHOUSE LOAD: PostgreSQL started ===")
    conn = get_connection()
    try:
        run_ddl(conn)
        load_tables(conn)
        with conn.cursor() as cur:
            # SET search_path TO salary_dw; inside the DDL files only affects
            # the session that ran the DDL (this one). Every other tool that
            # connects afterwards -- a fresh psql session, Power BI, DBeaver
            # -- starts with the server default search_path ("public"),
            # so unqualified table/view names like "vw_salary_enriched"
            # would fail to resolve unless the caller always types the
            # salary_dw. prefix. Setting the search_path at the DATABASE
            # level makes it the default for every NEW connection from now
            # on, which is the convenience fix; pinning search_path
            # directly on each function/procedure (sql/ddl/06_...) is the
            # correctness fix that makes them work regardless of the
            # caller's own search_path -- both are needed, they solve
            # different halves of the same underlying problem.
            cur.execute("SELECT current_database();")
            dbname = cur.fetchone()[0]
            cur.execute(f'ALTER DATABASE "{dbname}" SET search_path TO salary_dw, public;')
            conn.commit()
            log.info(f"Set default search_path=salary_dw,public on database {dbname} "
                     f"(applies to new connections; reconnect if this session was already open)")
        with conn.cursor() as cur:
            cur.execute("CALL salary_dw.sp_refresh_dashboard_data();")
            conn.commit()
        log.info("Materialized views refreshed")
    finally:
        conn.close()
    log.info("=== WAREHOUSE LOAD: complete ===")


if __name__ == "__main__":
    main()
