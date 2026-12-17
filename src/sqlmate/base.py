class _BaseSQLMate:
	"""Base for database operator."""

	def __init__(self):
		"""Base for database operator."""

		self._not_found_message: str = "No rows was found for the given statement."
