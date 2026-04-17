import asyncio
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from sqlalchemy import text
from core.database import engine


async def verify():
    print("\n[*] Conectando a Supabase...")
    print("    Host: aws-1-us-east-2.pooler.supabase.com:6543")
    print("    DB:   postgres\n")
    try:
        async with engine.connect() as conn:
            result = await conn.execute(text("SELECT version()"))
            version = result.scalar()
            print("[OK] Conexion exitosa")
            print(f"     {version[:70]}\n")

            result = await conn.execute(text("""
                SELECT table_name
                FROM information_schema.tables
                WHERE table_schema = 'public'
                  AND table_type = 'BASE TABLE'
                ORDER BY table_name
            """))
            tables = [row[0] for row in result.fetchall()]
            print(f"[DB] Tablas encontradas ({len(tables)}):")
            for t in tables:
                print(f"     - {t}")

            result = await conn.execute(text("""
                SELECT id, name, price_monthly,
                       COALESCE(max_products::TEXT, 'ilimitado') AS max_prod
                FROM plans ORDER BY price_monthly
            """))
            planes = result.fetchall()
            if planes:
                print(f"\n[PLANES] Cargados ({len(planes)}):")
                for p in planes:
                    print(f"     - {p[1]}: ${p[2]}/mes | max productos: {p[3]}")
            else:
                print("\n[WARN] Tabla plans vacia -- ejecuta scripts/seed.py")

            print("\n[LISTO] Backend conectado a Supabase. Corre: uvicorn main:app --reload\n")

    except Exception as e:
        print(f"\n[ERROR] {e}\n")
        print("Posibles causas:")
        print("  1. Password incorrecta en DATABASE_URL del .env")
        print("  2. asyncpg no instalado: pip install asyncpg")
        print("  3. Falta sslmode=require en la URL")
        print("  4. El venv no esta activo\n")
        sys.exit(1)
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(verify())
