from pydantic import BaseModel, Field, field_validator
from typing import Optional, List, Any
from datetime import datetime

class VitalsIn(BaseModel):
    pulse: Optional[float] = None
    spo2: Optional[float] = None
    temperature: Optional[float] = None
    blood_pressure: Optional[str] = None
    respiratory_rate: Optional[float] = None
    weight: Optional[float] = None  # NEW — optional, kg
    # NEWS2 inputs (RCP NEWS2): a missing value is reported as missing, never scored as 0
    supplemental_oxygen: Optional[bool] = None   # True = receiving supplemental oxygen, False = breathing air
    consciousness: Optional[str] = Field(None, pattern="^[ACVPUacvpu]$")   # ACVPU
    new_confusion: Optional[bool] = None
    # Self-reported, asked for female patients only. 'yes' -> NEWS2 not calculated (RCP Rec 2).
    pregnancy_status: Optional[str] = Field(None, pattern="^(yes|no|unsure)$")

class LifestyleIn(BaseModel):
    sleep_quality: Optional[str] = None        # Poor / Fair / Good / Excellent
    water_intake_liters: Optional[float] = None
    activity_level: Optional[str] = None       # Sedentary / Light / Moderate / Active
    diet_quality: Optional[str] = None         # Poor / Fair / Good / Excellent
    stress_level: Optional[str] = None         # Low / Moderate / High
    smoking: Optional[str] = None              # optional
    alcohol: Optional[str] = None              # optional

class ExposureHistoryIn(BaseModel):
    recent_travel: Optional[str] = None
    contact_with_sick: Optional[str] = None
    recent_injury: Optional[str] = None
    animal_insect_bite: Optional[str] = None   # optional

class VisitCreate(BaseModel):
    patient_id: str
    visit_date: Optional[datetime] = None
    vitals: Optional[VitalsIn] = None
    symptoms: List[str] = []
    risk_factors: List[str] = []  # e.g. obesity, family_history -- not symptoms, contextual risk factors
    symptom_duration: Optional[str] = None    # e.g. "3 days"
    symptom_severity: Optional[str] = None    # Mild / Moderate / Severe (legacy)
    symptom_onset: Optional[str] = None       # Sudden / Gradual
    current_disease: Optional[str] = ""
    current_medications: Optional[str] = ""
    symptoms_freetext: Optional[str] = None  # NEW — patient's own-words symptom description, factored into structured matching (see symptom_matching.py)

    # NEW — Symptom Details
    symptom_severity_score: Optional[int] = Field(None, ge=1, le=10)
    symptom_frequency: Optional[str] = None   # Constant / Intermittent / Occasional
    associated_symptoms: List[str] = []

    # NEW — Medical Background (per-visit)
    recent_surgery_hospitalization: Optional[str] = None
    family_medical_history: Optional[str] = None
    allergies: Optional[str] = None            # overrides patient.allergies for THIS prediction only (not persisted)
    existing_conditions: Optional[str] = None  # used for prediction context only (not persisted)

    # NEW — Lifestyle & Exposure
    lifestyle: Optional[LifestyleIn] = None
    exposure_history: Optional[ExposureHistoryIn] = None

class DiseaseResult(BaseModel):
    name: str
    probability: float
    description: str

class FirstAidItem(BaseModel):
    disease: str
    steps: List[str]

class NEWS2Result(BaseModel):
    news2_score: Optional[int] = None
    parameter_scores: dict = {}
    parameter_values: dict = {}
    spo2_scale: int = 1
    supplemental_oxygen: Optional[bool] = None
    consciousness_status: Optional[str] = None
    single_parameter_escalation: bool = False
    aggregate_category: Optional[str] = None
    escalation_recommendation: str = ""
    missing_parameters: List[str] = []
    validation_warnings: List[str] = []
    reference_name: str = ""
    reference_version: str = ""
    score_status: str = "NO_DATA"
    news2_applicable: bool = True
    clinician_review_required: bool = False
    population_limitations: List[str] = []

class TriageResult(BaseModel):
    triage_category: Optional[str] = None      # RED / YELLOW / GREEN only from an approved rule set; never BLACK
    triage_label: str
    triage_reason: str
    contributing_symptoms: List[dict] = []
    contributing_vitals: List[dict] = []
    news2_contribution: dict = {}
    clinical_concern: str
    missing_information: List[str] = []
    clinician_review_required: bool = True
    recommended_next_action: str
    source_reference: List[str] = []

class VisitResult(BaseModel):
    predicted_diseases: List[DiseaseResult]
    first_aid: List[FirstAidItem]
    news2: NEWS2Result
    triage: TriageResult
    drug_interactions: List[str]
    allergy_warnings: List[str]
    when_to_hospital: str
    risk_engine: str

class VisitOut(BaseModel):
    id: int
    patient_id: str
    visit_date: datetime
    pulse: Optional[float]
    spo2: Optional[float]
    temperature: Optional[float]
    blood_pressure: Optional[str]
    respiratory_rate: Optional[float]
    weight: Optional[float] = None
    symptoms: List[str]
    symptoms_freetext: Optional[str] = None
    risk_factors: List[str] = []
    symptom_duration: Optional[str] = None
    symptom_severity: Optional[str] = None
    symptom_onset: Optional[str] = None
    symptom_severity_score: Optional[int] = None
    symptom_frequency: Optional[str] = None
    associated_symptoms: List[str] = []
    recent_surgery_hospitalization: Optional[str] = None
    family_medical_history: Optional[str] = None
    lifestyle: Optional[dict] = None
    exposure_history: Optional[dict] = None
    current_disease: str
    current_medications: str
    predicted_diseases: List[Any]
    first_aid: List[Any]
    risk_score: Optional[float] = None          # LEGACY (retired 0-100 score); never set for new visits
    news2_score: Optional[int]
    news2_risk: Optional[str]
    news2_flags: List[str]
    triage_level: Optional[str] = None          # LEGACY P1-P4; never set for new visits
    news2_detail: Optional[dict] = None
    triage_category: Optional[str] = None
    triage_result: Optional[dict] = None
    clinician_review_required: Optional[bool] = None
    scoring_version: Optional[str] = None       # None / 'legacy_v1' = old scoring; 'clinical_v2' = redesign
    drug_interactions: List[str]
    allergy_warnings: List[str]
    when_to_hospital: str
    risk_engine: str

    # Rows saved before a column existed come back from the DB as NULL (None).
    # Treat those as empty instead of letting ONE old row crash the whole
    # /visits/patient/{id} response with a 500.
    @field_validator(
        "symptoms", "risk_factors", "associated_symptoms", "news2_flags",
        "drug_interactions", "allergy_warnings", "first_aid", "predicted_diseases",
        mode="before",
    )
    @classmethod
    def _none_to_empty_list(cls, v):
        return [] if v is None else v

    @field_validator("current_disease", "current_medications", "when_to_hospital", "risk_engine", mode="before")
    @classmethod
    def _none_to_empty_str(cls, v):
        return "" if v is None else v

    class Config:
        from_attributes = True
