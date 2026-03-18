from enum import Enum


class LLMProvider(str, Enum):
    OLLAMA = "ollama"
    CLAUDE = "claude"
    OPENAI = "openai"


class ApplicationStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"
    DUPLICATE = "duplicate"


class FieldType(str, Enum):
    TEXT = "text"
    EMAIL = "email"
    PHONE = "phone"
    NAME = "name"
    FIRST_NAME = "first_name"
    LAST_NAME = "last_name"
    COVER_LETTER = "cover_letter"
    SALARY = "salary"
    YEARS_EXPERIENCE = "years_experience"
    LOCATION = "location"
    URL = "url"
    LINKEDIN = "linkedin"
    GITHUB = "github"
    FILE = "file"
    SELECT = "select"
    CHECKBOX = "checkbox"
    RADIO = "radio"
    TEXTAREA = "textarea"
    DATE = "date"
    UNKNOWN = "unknown"


class ActionType(str, Enum):
    NEXT = "next"
    SUBMIT = "submit"
    CONTINUE = "continue"
    SAVE = "save"
    UNKNOWN = "unknown"


class ApplicationFlowState(str, Enum):
    INIT = "init"
    LOAD_PAGE = "load_page"
    DETECT_FIELDS = "detect_fields"
    MAP_FIELDS = "map_fields"
    FILL_FIELDS = "fill_fields"
    VALIDATE = "validate"
    DETECT_ACTION = "detect_action"
    NEXT_STEP = "next_step"
    SUBMIT = "submit"
    COMPLETE = "complete"
    ERROR = "error"
    CAPTCHA = "captcha"
    PAUSED = "paused"


class StealthMode(str, Enum):
    FAST = "fast"
    BALANCED = "balanced"
    SAFE = "safe"


class StrategyMode(str, Enum):
    AGGRESSIVE = "aggressive"
    SMART = "smart"
    CUSTOM = "custom"


class FailureType(str, Enum):
    SELECTOR_FAILURE = "selector_failure"
    TIMEOUT = "timeout"
    CAPTCHA = "captcha"
    NETWORK = "network"
    FORM_ERROR = "form_error"
    LOGIN_REQUIRED = "login_required"
    UNKNOWN = "unknown"


# Scoring weights
SCORING_WEIGHTS = {
    "skills_match": 0.40,
    "experience_match": 0.30,
    "location_salary": 0.20,
    "keyword_match": 0.10,
}

# Delay ranges per stealth mode (min_s, max_s)
DELAY_RANGES = {
    StealthMode.FAST: (0.3, 1.0),
    StealthMode.BALANCED: (1.0, 3.0),
    StealthMode.SAFE: (2.0, 6.0),
}

# Typing speed ranges (ms per character)
TYPING_SPEED = {
    StealthMode.FAST: (20, 60),
    StealthMode.BALANCED: (50, 150),
    StealthMode.SAFE: (80, 200),
}

# Field mapping rule-based patterns
FIELD_RULES = {
    "full name": FieldType.NAME,
    "name": FieldType.NAME,
    "first name": FieldType.FIRST_NAME,
    "given name": FieldType.FIRST_NAME,
    "last name": FieldType.LAST_NAME,
    "surname": FieldType.LAST_NAME,
    "family name": FieldType.LAST_NAME,
    "email": FieldType.EMAIL,
    "email address": FieldType.EMAIL,
    "e-mail": FieldType.EMAIL,
    "phone": FieldType.PHONE,
    "phone number": FieldType.PHONE,
    "mobile": FieldType.PHONE,
    "mobile number": FieldType.PHONE,
    "cover letter": FieldType.COVER_LETTER,
    "covering letter": FieldType.COVER_LETTER,
    "why should we hire you": FieldType.COVER_LETTER,
    "salary": FieldType.SALARY,
    "expected salary": FieldType.SALARY,
    "desired salary": FieldType.SALARY,
    "current salary": FieldType.SALARY,
    "ctc": FieldType.SALARY,
    "expected ctc": FieldType.SALARY,
    "years of experience": FieldType.YEARS_EXPERIENCE,
    "experience": FieldType.YEARS_EXPERIENCE,
    "total experience": FieldType.YEARS_EXPERIENCE,
    "location": FieldType.LOCATION,
    "city": FieldType.LOCATION,
    "current location": FieldType.LOCATION,
    "linkedin": FieldType.LINKEDIN,
    "linkedin profile": FieldType.LINKEDIN,
    "github": FieldType.GITHUB,
    "portfolio": FieldType.URL,
    "website": FieldType.URL,
    "resume": FieldType.FILE,
    "cv": FieldType.FILE,
    "upload resume": FieldType.FILE,
    "upload cv": FieldType.FILE,
}

# Confirmation message patterns
CONFIRMATION_PATTERNS = [
    "application submitted",
    "thank you for applying",
    "successfully applied",
    "application received",
    "we'll be in touch",
    "application complete",
    "you have applied",
]

# Next/Submit button text patterns
NEXT_BUTTON_PATTERNS = ["next", "continue", "proceed", "forward", "next step"]
SUBMIT_BUTTON_PATTERNS = ["submit", "apply", "send application", "submit application", "apply now"]
