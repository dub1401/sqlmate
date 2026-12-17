from contextlib import asynccontextmanager
from typing import TYPE_CHECKING, Literal, overload

from sqlalchemy.exc import NoResultFound
from sqlalchemy.ext.asyncio import (
	AsyncEngine,
	async_sessionmaker,
	create_async_engine,
)
from sqlmodel.ext.asyncio.session import AsyncSession

from ._base import _BaseSQLMate

if TYPE_CHECKING:
	from collections.abc import AsyncGenerator

	from sqlalchemy import ScalarResult
	from sqlmodel import MetaData, SQLModel
	from sqlmodel.sql.expression import SelectOfScalar

__all__ = ["AsyncSQLMate", "create_async_engine"]

class AsyncSQLMate(_BaseSQLMate):
	"""Async database operator."""

	def __init__(self, engine: AsyncEngine, expire_on_commit: bool = False):
		"""
		Async database operator.

		Args:
			engine (AsyncEngine): Database engine.
			expire_on_commit (bool): Expire on commit option for session maker.
		"""

		self._engine: AsyncEngine = engine

		self._session_maker: async_sessionmaker[AsyncSession] = async_sessionmaker(
			bind = self._engine,
			class_ = AsyncSession,
			expire_on_commit = expire_on_commit,
		)

	async def initialize_database(self, metadata: MetaData):
		"""Initialize database and create tables if missing."""

		async with self._engine.begin() as conn:
			await conn.run_sync(metadata.create_all)

	@asynccontextmanager
	async def get_editable_row[T: SQLModel](self, statement: SelectOfScalar[T]) -> AsyncGenerator[T]:
		"""
		Get first found editable row. Automatically commit on work end and rollback on errors.

		Yields:
			T: Editable row.

		Raises:
			sqlalchemy.exc.NoResultFound: No rows was found for the given statement.
		"""

		async with self.session_maker() as session:
			result = await session.exec(statement)
			data: T | None = result.first()

			if not data:
				raise NoResultFound(self._not_found_message)

			yield data
			await session.commit()

	@overload
	async def get_row[T: SQLModel](self, statement: SelectOfScalar[T], not_found_error: Literal[False] = False) -> T | None: ...
	@overload
	async def get_row[T: SQLModel](self, statement: SelectOfScalar[T], not_found_error: Literal[True]) -> T: ...

	async def get_row[T: SQLModel](self, statement: SelectOfScalar[T], not_found_error: bool = False) -> T | None:
		"""
		Get first row by statement. Result is read-only.

		Args:
			statement (SelectOfScalar[T]): Selection statement.
			not_found_error (bool): Condition: raise exception if no results found.

		Returns:
			T | None: Row or `None`.

		Raises:
			sqlalchemy.exc.NoResultFound: No rows was found for the given statement (only if `not_found_error` option enabled).
		"""

		async with self.session_maker() as session:
			return await self.get_row_with_session(session, statement, not_found_error)

	@overload
	async def get_row_with_session[T: SQLModel](self, session: AsyncSession, statement: SelectOfScalar[T], not_found_error: Literal[False] = False) -> T | None: ...
	@overload
	async def get_row_with_session[T: SQLModel](self, session: AsyncSession, statement: SelectOfScalar[T], not_found_error: Literal[True]) -> T: ...

	async def get_row_with_session[T: SQLModel](self, session: AsyncSession, statement: SelectOfScalar[T], not_found_error: bool = False) -> T | None:
		"""
		Get first row by statement.

		Args:
			statement (SelectOfScalar[T]): Selection statement.
			not_found_error (bool): Condition: raise exception if no results found.

		Returns:
			T | None: Row or `None`.

		Raises:
			sqlalchemy.exc.NoResultFound: No rows was found for the given statement (only if `not_found_error` option enabled).
		"""

		rows: tuple[T, ...] = await self.get_rows_with_session(session, statement, not_found_error)

		if rows:
			return rows[0]

	async def get_rows[T: SQLModel](self, statement: SelectOfScalar[T], not_found_error: bool = False) -> tuple[T, ...]:
		"""
		Get rows by statement. Results is read-only.

		Args:
			statement (SelectOfScalar[T]): Selection statement.
			not_found_error (bool): Condition: raise exception if no results found.

		Returns:
			tuple[T, ...]: Rows.

		Raises:
			sqlalchemy.exc.NoResultFound: No rows was found for the given statement (only if `not_found_error` option enabled).
		"""

		async with self.session_maker() as session:
			return await self.get_rows_with_session(session, statement, not_found_error)

	async def get_rows_with_session[T: SQLModel](self, session: AsyncSession, statement: SelectOfScalar[T], not_found_error: bool = False) -> tuple[T, ...]:
		"""
		Get rows by statement with exists session.

		Args:
			session (AsyncSession): Database session.
			statement (SelectOfScalar[T]): Selection statement.
			not_found_error (bool): Condition: raise exception if no results found.

		Returns:
			tuple[T, ...]: Rows.

		Raises:
			sqlalchemy.exc.NoResultFound: No rows was found for the given statement (only if `not_found_error` option enabled).
		"""

		result: ScalarResult[T] = await session.exec(statement)
		rows: tuple[T, ...] = tuple(result.all())

		if not rows and not_found_error:
			raise NoResultFound(self._not_found_message)

		return rows

	async def is_row_exists(self, statement: SelectOfScalar) -> bool:
		"""
		Check if row with statement exists.

		Args:
			statement (SelectOfScalar): Selection statement.
			not_found_error (bool): Condition: raise exception if no results found.

		Returns:
			bool: `True` if row exists.

		Raises:
			sqlalchemy.exc.NoResultFound: No rows was found for the given statement (only if `not_found_error` option enabled).
		"""

		return bool(await self.get_row(statement))

	@property
	def engine(self) -> AsyncEngine:
		"""Database engine."""

		return self._engine

	@property
	def session_maker(self) -> async_sessionmaker[AsyncSession]:
		"""Async session maker."""

		return self._session_maker
