# Copyright 2026-2027 dub1401

# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at

# http://www.apache.org/licenses/LICENSE-2.0

# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

from contextlib import contextmanager
from typing import TYPE_CHECKING, Literal, overload

from sqlalchemy import Engine, create_engine
from sqlalchemy.exc import NoResultFound
from sqlalchemy.orm import sessionmaker
from sqlmodel import MetaData, Session, SQLModel

from ._base import _BaseSQLMate

if TYPE_CHECKING:
	from collections.abc import Generator

	from sqlalchemy import ScalarResult
	from sqlmodel.sql.expression import SelectOfScalar

__all__ = ["SQLMate", "create_engine"]

class SQLMate(_BaseSQLMate):
	"""Database operator."""

	def __init__(self, engine: Engine, expire_on_commit: bool = False):
		"""
		Database operator.

		Args:
			engine (Engine): Database engine.
			expire_on_commit (bool): Expire on commit option for session maker.
		"""

		self._engine: Engine = engine

		self._session_maker: sessionmaker[Session] = sessionmaker(
			bind = self._engine,
			class_ = Session,
			expire_on_commit = expire_on_commit,
		)

	def initialize_database(self, metadata: MetaData):
		"""Initialize database and create tables if missing."""

		metadata.create_all(self.engine)

	@contextmanager
	def get_editable_row[T: SQLModel](self, statement: SelectOfScalar[T]) -> Generator[T]:
		"""
		Get first found editable row. Automatically commit on work end and rollback on errors.

		Yields:
			T: Editable row.

		Raises:
			sqlalchemy.exc.NoResultFound: No rows was found for the given statement.
		"""

		with self.session_maker() as session:
			result: ScalarResult[T] = session.exec(statement)
			data: T | None = result.first()

			if not data:
				raise NoResultFound(self._not_found_message)

			yield data
			session.commit()

	@overload
	def get_row[T: SQLModel](self, statement: SelectOfScalar[T], not_found_error: Literal[False] = False) -> T | None: ...
	@overload
	def get_row[T: SQLModel](self, statement: SelectOfScalar[T], not_found_error: Literal[True]) -> T: ...

	def get_row[T: SQLModel](self, statement: SelectOfScalar[T], not_found_error: bool = False) -> T | None:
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

		with self.session_maker() as session:
			return self.get_row_with_session(session, statement, not_found_error)

	@overload
	def get_row_with_session[T: SQLModel](self, session: Session, statement: SelectOfScalar[T], not_found_error: Literal[False] = False) -> T | None: ...
	@overload
	def get_row_with_session[T: SQLModel](self, session: Session, statement: SelectOfScalar[T], not_found_error: Literal[True]) -> T: ...

	def get_row_with_session[T: SQLModel](self, session: Session, statement: SelectOfScalar[T], not_found_error: bool = False) -> T | None:
		"""
		Get first row by statement.

		Args:
			session (Session): Database session.
			statement (SelectOfScalar[T]): Selection statement.
			not_found_error (bool): Condition: raise exception if no results found.

		Returns:
			T | None: Row or `None`.

		Raises:
			sqlalchemy.exc.NoResultFound: No rows was found for the given statement (only if `not_found_error` option enabled).
		"""

		rows: tuple[T, ...] = self.get_rows_with_session(session, statement.limit(1), not_found_error)

		if rows:
			return rows[0]

	def get_rows[T: SQLModel](self, statement: SelectOfScalar[T], not_found_error: bool = False) -> tuple[T, ...]:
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

		with self.session_maker() as session:
			return self.get_rows_with_session(session, statement, not_found_error)

	def get_rows_with_session[T: SQLModel](self, session: Session, statement: SelectOfScalar[T], not_found_error: bool = False) -> tuple[T, ...]:
		"""
		Get rows by statement with exists session.

		Args:
			session (Session): Database session.
			statement (SelectOfScalar[T]): Selection statement.
			not_found_error (bool): Condition: raise exception if no results found.

		Returns:
			tuple[T, ...]: Rows.
		"""

		results: tuple[T, ...] = tuple(session.exec(statement).all())

		if not results and not_found_error:
			raise NoResultFound(self._not_found_message)

		return results

	def is_row_exists(self, statement: SelectOfScalar) -> bool:
		"""
		Check if row with statement exists.

		Args:
			statement (SelectOfScalar): Selection statement.

		Returns:
			bool: `True` if row exists.
		"""

		return bool(self.get_row(statement))

	@property
	def engine(self) -> Engine:
		"""Database engine."""

		return self._engine

	@property
	def session_maker(self) -> sessionmaker[Session]:
		"""Async session maker."""

		return self._session_maker
