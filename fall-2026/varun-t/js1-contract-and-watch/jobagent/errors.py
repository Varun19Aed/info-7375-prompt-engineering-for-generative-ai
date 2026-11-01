class JobAgentError(Exception):
    """Base class; the CLI prints these and exits non-zero."""


class FetchError(JobAgentError):
    pass


class DisallowedHostError(FetchError):
    pass


class PostingValidationError(JobAgentError):
    pass


class CredentialsError(JobAgentError):
    pass


class JudgeError(JobAgentError):
    pass
