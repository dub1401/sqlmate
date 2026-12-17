# SQLMate
Low-level simplifier for databases interaction in sync/async modes, based on [SQLModel](https://github.com/fastapi/sqlmodel). This is small and light-weight operator, which can make life easier by:
- remove `first()` or `all()` calls;
- automatically check is row exists;
- incapsulate sessions creation;
- identical methods for sync and async modes.

## Getting start
```Python
import asyncio

from sqlmodel import Field, SQLModel, select

from sqlmate.asyncio import AsyncSQLMate, create_async_engine

class User(SQLModel, table = True):

    __tablename__: str = "users"

    id: int = Field(default = None, primary_key = True)
    name: str

DATABASE_URL: str = "..."

engine = create_async_engine(DATABASE_URL)
operator = AsyncSQLMate(engine)

async def async_main():

    await operator.initialize_database(User.metadata)

    user = User(name = "John")
    statement = select(User).where(User.id == user.id)

    async with operator.session_maker() as session:
        # Create row.
        session.add(user)
        await session.commit()
        await session.refresh(user)

        # Get row with exists session.
        user_from_db: User = await operator.get_row_with_session(
            session = session,
            statement = statement,
            not_found_error = True,
        )

        # Change field value.
        user_from_db.name = "David"
        await session.commit()

    # Get row with own session and without existing check.
    user_from_db: User | None = await operator.get_row(statement)

    if user_from_db:
        user_from_db.name = "Peter"
        # No changes, session automatically closed after request.
        # This is read-only mode.
        await session.commit()
    else:
        print("User not found.")

def main():
    asyncio.run(async_main())
```