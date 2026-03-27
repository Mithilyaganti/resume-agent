from dataclasses import dataclass, field


@dataclass
class JobPosting:
    id: int
    title: str
    company: str
    url: str
    description: str
    requirements: list[str]
    nice_to_have: list[str] = field(default_factory=list)
    resume_path: str = ""


@dataclass
class PipelineResult:
    job: JobPosting
    screenshot_path: str = ""
    resume_path: str = ""
    email_sent: bool = False
    errors: list[str] = field(default_factory=list)

    @property
    def success(self) -> bool:
        return len(self.errors) == 0

    def add_error(self, error: str) -> None:
        self.errors.append(error)
