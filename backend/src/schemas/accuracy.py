from pydantic import BaseModel


class FewShotExample(BaseModel):
    file_path: str
    line_number: int
    severity: str
    category: str
    body: str
    signal: str


class NegativeExample(BaseModel):
    file_path: str
    body: str
    category: str


class CategoryAccuracy(BaseModel):
    category: str
    accepted: int
    false_positive: int
    total: int
    acceptance_rate: float


class AccuracyPoint(BaseModel):
    week_start: str
    acceptance_rate: float
    total_feedback: int


class FalsePositivePattern(BaseModel):
    pattern_text: str
    count: int
    category: str


class AccuracyMetrics(BaseModel):
    overall_acceptance_rate: float
    overall_false_positive_rate: float
    by_category: list[CategoryAccuracy]
    trend: list[AccuracyPoint]
    top_false_positive_patterns: list[FalsePositivePattern]
