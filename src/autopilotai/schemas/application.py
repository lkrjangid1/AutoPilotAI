from pydantic import BaseModel, Field
from typing import Optional, Any
from datetime import datetime
from autopilotai.config.constants import ApplicationStatus, ApplicationFlowState, FieldType, ActionType


class FormField(BaseModel):
    name: str = ""
    label: str
    field_type: FieldType = FieldType.TEXT
    html_type: str = "text"  # input, select, textarea, file
    placeholder: str = ""
    required: bool = False
    options: list[str] = Field(default_factory=list)  # for select/radio
    selector: str = ""
    value: Optional[Any] = None
    confidence: float = 0.0
    is_filled: bool = False


class FormStep(BaseModel):
    step_number: int
    fields: list[FormField] = Field(default_factory=list)
    action_type: ActionType = ActionType.UNKNOWN
    page_url: str = ""


class ApplicationError(BaseModel):
    step: str
    error_type: str
    message: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    retry_count: int = 0


class ApplicationState(BaseModel):
    job_id: str
    platform: str
    status: ApplicationStatus = ApplicationStatus.PENDING
    flow_state: ApplicationFlowState = ApplicationFlowState.INIT
    current_step: int = 0
    steps_completed: list[int] = Field(default_factory=list)
    error_log: list[ApplicationError] = Field(default_factory=list)
    retry_count: int = 0
    resume_path: Optional[str] = None
    started_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None
    notes: str = ""

    def add_error(self, step: str, error_type: str, message: str) -> None:
        self.error_log.append(ApplicationError(
            step=step,
            error_type=error_type,
            message=message,
        ))
        self.updated_at = datetime.utcnow()

    def advance_step(self) -> None:
        self.steps_completed.append(self.current_step)
        self.current_step += 1
        self.updated_at = datetime.utcnow()

    def mark_complete(self) -> None:
        self.status = ApplicationStatus.COMPLETED
        self.flow_state = ApplicationFlowState.COMPLETE
        self.completed_at = datetime.utcnow()
        self.updated_at = datetime.utcnow()

    def mark_failed(self, reason: str = "") -> None:
        self.status = ApplicationStatus.FAILED
        self.flow_state = ApplicationFlowState.ERROR
        self.notes = reason
        self.updated_at = datetime.utcnow()
