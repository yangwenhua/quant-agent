"""Custom exceptions for the quantitative investment analysis system."""


class QuantAgentError(Exception):
    """Base exception for quant agent system."""
    pass


class DataCollectionError(QuantAgentError):
    """Raised when data collection fails."""
    pass


class AgentExecutionError(QuantAgentError):
    """Raised when an agent task execution fails."""
    pass


class ValidationError(QuantAgentError):
    """Raised when data validation fails."""
    pass


class ReportGenerationError(QuantAgentError):
    """Raised when report generation fails."""
    pass
