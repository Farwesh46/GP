import asyncio
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy import text

async def check_schema():
    engine = create_async_engine('mysql+aiomysql://root:admin@localhost:3306/pubmed_monitor')
    try:
        async with engine.connect() as conn:
            print("DB Connected")
            result = await conn.execute(text("SHOW TABLES"))
            tables = [row[0] for row in result.fetchall()]
            print(f"Tables: {tables}")
            
            if 'users' in tables:
                columns = await conn.execute(text("DESCRIBE users"))
                print("Users table columns (Field, Type, Null, Key, Default, Extra):")
                for col in columns.fetchall():
                    print(f"  {col}")
                
                print("\nExisting Users:")
                users = await conn.execute(text("SELECT email, role FROM users LIMIT 5"))
                for u in users.fetchall():
                    print(f"  Email: {u[0]}, Role: {u[1]} (type: {type(u[1])})")
                print("\nAlert Preferences columns:")
                alert_cols = await conn.execute(text("DESCRIBE alert_preferences"))
                for col in alert_cols.fetchall():
                    print(f"  {col}")
                
                print("\nSubscriptions columns:")
                sub_cols = await conn.execute(text("DESCRIBE subscriptions"))
                for col in sub_cols.fetchall():
                    print(f"  {col}")
            else:
                print("CRITICAL: 'users' table is missing!")
                
    except Exception as e:
        print(f"DB Error: {e}")

if __name__ == "__main__":
    asyncio.run(check_schema())
