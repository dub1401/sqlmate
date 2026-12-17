from contextlib import asynccontextmanager
from typing import TYPE_CHECKING

from sqlalchemy.exc import NoResultFound
from sqlalchemy.ext.asyncio import (
	AsyncEngine,
	async_sessionmaker,
	create_async_engine,
)
from sqlmodel.ext.asyncio.session import AsyncSession

if TYPE_CHECKING:
	from collections.abc import AsyncGenerator

	from sqlalchemy import ScalarResult
	from sqlmodel import MetaData, SQLModel
	from sqlmodel.sql.expression import SelectOfScalar

__all__ = ["AsyncSQLMate", "create_async_engine"]

class AsyncSQLMate:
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
			NoResultFound: Row not found.
		"""

		async with self.session_maker() as session:
			result = await session.exec(statement)
			data: T | None = result.first()

			if not data:
				raise NoResultFound("Row not found by statement.")

			yield data
			await session.commit()

	async def get_row[T: SQLModel](self, statement: SelectOfScalar[T]) -> T | None:
		"""
		Get first row by statement.

		Args:
			statement (SelectOfScalar[T]): Selection statement.

		Returns:
			T | None: Row or `None`.
		"""

		rows: tuple[T, ...] = await self.get_rows(statement)

		if rows:
			return rows[0]

	async def get_row_with_session[T: SQLModel](self, session: AsyncSession, statement: SelectOfScalar[T]) -> T | None:
		"""
		Get first row by statement.

		Args:
			statement (SelectOfScalar[T]): Selection statement.

		Returns:
			T | None: Row or `None`.
		"""

		rows: tuple[T, ...] = await self.get_rows_with_session(session, statement)

		if rows:
			return rows[0]

	async def get_rows[T: SQLModel](self, statement: SelectOfScalar[T]) -> tuple[T, ...]:
		"""
		Get rows by statement.

		Args:
			statement (SelectOfScalar[T]): Selection statement.

		Returns:
			tuple[T, ...]: Rows.
		"""

		async with self.session_maker() as session:
			return await self.get_rows_with_session(session, statement)

	async def get_rows_with_session[T: SQLModel](self, session: AsyncSession, statement: SelectOfScalar[T]) -> tuple[T, ...]:
		"""
		Get rows by statement with exists session.

		Args:
			session (AsyncSession): Database session.
			statement (SelectOfScalar[T]): Selection statement.

		Returns:
			tuple[T, ...]: Rows.
		"""

		result: ScalarResult = await session.exec(statement)

		return tuple(result.all())

	async def is_row_exists(self, statement: SelectOfScalar) -> bool:
		"""
		Check if row with statement exists.

		Args:
			statement (SelectOfScalar): Selection statement.

		Returns:
			bool: `True` if row exists.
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
