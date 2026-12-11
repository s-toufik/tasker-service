import os
from dataclasses import dataclass

import dotenv
from pycraftcore.runtime.schema.safe_code_settings import SafeCodeSettings

DEFAULT_CODE_TIMEOUT: int = 30
DEFAULT_MAX_MEMORY_MB: int = 256
DEFAULT_MAX_CONCURRENCY: int = 4


@dataclass(frozen=True, slots=True)
class SandboxSettings:
    code: SafeCodeSettings
    max_concurrency: int

    @classmethod
    def from_environment(cls) -> SandboxSettings:
        dotenv.load_dotenv()
        return cls(
            code=SafeCodeSettings(
                code_timeout=int(os.getenv("SANDBOX_CODE_TIMEOUT", DEFAULT_CODE_TIMEOUT)),
                max_memory_mb=int(os.getenv("SANDBOX_MAX_MEMORY_MB", DEFAULT_MAX_MEMORY_MB)),
            ),
            max_concurrency=int(os.getenv("SANDBOX_MAX_CONCURRENCY", DEFAULT_MAX_CONCURRENCY)),
        )
