"""The error a kit definition or rule file raises when it breaks its contract."""


class DefinitionError(Exception):
    """One or more definition files break the contract."""

    def __init__(self, issues: list[str]) -> None:
        self.issues = tuple(issues)
        super().__init__("\n".join(self.issues))
