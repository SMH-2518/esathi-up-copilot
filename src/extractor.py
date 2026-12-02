"""Neural Layer: Structured Multimodal Extraction & Audio Transcription using Google GenAI SDK (Gemini 2.5 Flash).

Strict Neuro-Symbolic Separation:
- The neural layer is ONLY responsible for unstructured document OCR and audio transcription into validated Pydantic JSON / text.
- It NEVER decides scheme eligibility, date math, or discrepancy thresholds.
- Sensitive ID numbers (Aadhaar/UID) are intentionally absent from all schemas and prompts.
"""

import os
from typing import Any, Optional
from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydantic import BaseModel, Field

load_dotenv()


class IdentityDocData(BaseModel):
    """Structured extraction schema for Citizen Identity Card."""
    full_name: str = Field(
        ...,
        description="The full legal name of the card holder as printed on the identity card.",
    )
    date_of_birth_iso: Optional[str] = Field(
        None,
        description="Date of birth in ISO YYYY-MM-DD format (convert DD/MM/YYYY to YYYY-MM-DD).",
    )
    gender: Optional[str] = Field(
        None,
        description="Gender of the individual (e.g., Male, Female, Other).",
    )
    state: Optional[str] = Field(
        None,
        description="State of residence mentioned in the address (e.g., Uttar Pradesh).",
    )
    district: Optional[str] = Field(
        None,
        description="District or city mentioned in the address (e.g., Lucknow).",
    )
    extraction_confidence: float = Field(
        default=0.95,
        ge=0.0,
        le=1.0,
        description="Confidence score between 0.0 and 1.0 regarding document legibility and extraction.",
    )


class IncomeCertData(BaseModel):
    """Structured extraction schema for Government Income Certificate."""
    applicant_name: str = Field(
        ...,
        description="Full name of the certificate holder / applicant as printed.",
    )
    annual_income_inr: Optional[int] = Field(
        None,
        description="Total annual family income in Indian Rupees (INR) as an integer (e.g., 185000).",
    )
    issue_date_iso: Optional[str] = Field(
        None,
        description="Date of certificate issuance in ISO YYYY-MM-DD format (convert DD/MM/YYYY to YYYY-MM-DD).",
    )
    issuing_state: Optional[str] = Field(
        None,
        description="State government department issuing the certificate (e.g., Uttar Pradesh).",
    )
    issuing_authority: Optional[str] = Field(
        None,
        description="Designation of issuing officer (e.g., Tehsildar, Sub-Divisional Magistrate).",
    )
    extraction_confidence: float = Field(
        default=0.95,
        ge=0.0,
        le=1.0,
        description="Confidence score between 0.0 and 1.0 regarding document legibility and extraction.",
    )


class HandwrittenFormData(BaseModel):
    """Structured extraction schema for handwritten / stamped enrollment and fee verification slips."""
    institution_name: Optional[str] = Field(
        None,
        description="Name of the educational institution, college, or university.",
    )
    course_name: Optional[str] = Field(
        None,
        description="Course, degree, and semester or academic year enrolled (e.g., B.A. 2nd Year).",
    )
    bank_ifsc: Optional[str] = Field(
        None,
        description="Bank branch IFSC code designated for Direct Benefit Transfer (DBT) scholarship disbursement.",
    )
    declared_scheme: Optional[str] = Field(
        None,
        description="Welfare scheme cited on the document (e.g., UP Post-Matric Scholarship).",
    )
    handwritten_notes: Optional[str] = Field(
        None,
        description="Any handwritten officer notes, principal endorsements, or fee verification remarks.",
    )
    extraction_confidence: float = Field(
        default=0.95,
        ge=0.0,
        le=1.0,
        description="Confidence score between 0.0 and 1.0 regarding handwritten legibility.",
    )


class SupportingDocData(BaseModel):
    """Structured extraction schema for additional supporting credentials (Caste, Domicile, Passbook)."""
    document_type: str = Field(
        ...,
        description="Type of document (e.g., Caste Certificate, Domicile Certificate, Bank Passbook, Ration Card).",
    )
    holder_name: Optional[str] = Field(
        None,
        description="Full legal name of the beneficiary or credential holder.",
    )
    issuing_authority: Optional[str] = Field(
        None,
        description="Issuing department, tehsildar/officer title, or bank branch.",
    )
    reference_number: Optional[str] = Field(
        None,
        description="Certificate number, registration ID, or account/IFSC identifier.",
    )
    category_or_classification: Optional[str] = Field(
        None,
        description="Caste category (OBC/SC/ST/General), domicile state, or eligibility classification.",
    )
    summary_notes: Optional[str] = Field(
        None,
        description="Official remarks, validity statements, or endorsement notes.",
    )
    extraction_confidence: float = Field(
        default=0.95,
        ge=0.0,
        le=1.0,
        description="Confidence score between 0.0 and 1.0 regarding document legibility.",
    )


class DocumentExtractor:
    """Multimodal extractor and speech transcriber using gemini-2.5-flash on v1beta."""

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        if not self.api_key:
            self.client = None
        else:
            self.client = genai.Client(
                api_key=self.api_key,
                http_options={"api_version": "v1beta"},
            )

    def is_available(self) -> bool:
        return self.client is not None

    def _generate_with_retry(self, **kwargs) -> Any:
        """Call Gemini API with automatic exponential backoff and quota exhaustion fallback to gemini-3.5-flash-lite and gemini-3.1-flash-lite."""
        import time
        primary_model = kwargs.get("model", "gemini-2.5-flash")
        models_to_try = [primary_model, "gemini-3.5-flash-lite", "gemini-3.1-flash-lite"]
        models_to_try = list(dict.fromkeys(models_to_try))

        last_exc = None
        for m in models_to_try:
            curr_kwargs = dict(kwargs, model=m)
            max_retries = 2
            for attempt in range(max_retries):
                try:
                    return self.client.models.generate_content(**curr_kwargs)
                except Exception as e:
                    last_exc = e
                    err_str = str(e)
                    if "RESOURCE_EXHAUSTED" in err_str or "429" in err_str:
                        # Fallback immediately to next available model
                        break
                    if ("503" in err_str or "UNAVAILABLE" in err_str) and attempt < max_retries - 1:
                        time.sleep(1.5 * (attempt + 1))
                        continue
                    break

        raise last_exc

    def extract_identity_card(self, image_bytes: bytes, mime_type: str = "image/png") -> IdentityDocData:
        """Extract structured fields from Identity Card image using Gemini 2.5 Flash."""
        if not self.is_available():
            raise ValueError(
                "GEMINI_API_KEY is not configured. Please set GEMINI_API_KEY in your environment or .env file."
            )

        prompt = (
            "You are a specialized government document OCR assistant. "
            "Examine this official citizen identity card. "
            "Extract ONLY the citizen's legal name, date of birth (convert to YYYY-MM-DD), gender, state, and district. "
            "Do NOT attempt to look for, read, or output any national identity or citizen card numbers (e.g., Aadhaar digits) "
            "as they are masked for citizen privacy. "
            "Return valid JSON adhering strictly to the schema."
        )

        part = types.Part.from_bytes(data=image_bytes, mime_type=mime_type)
        response = self._generate_with_retry(
            model="gemini-2.5-flash",
            contents=[part, prompt],
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=IdentityDocData,
                temperature=0.0,
            ),
        )

        return IdentityDocData.model_validate_json(response.text)

    def extract_income_certificate(self, image_bytes: bytes, mime_type: str = "image/png") -> IncomeCertData:
        """Extract structured fields from Income Certificate image using Gemini 2.5 Flash."""
        if not self.is_available():
            raise ValueError(
                "GEMINI_API_KEY is not configured. Please set GEMINI_API_KEY in your environment or .env file."
            )

        prompt = (
            "You are a specialized government revenue document OCR assistant. "
            "Examine this official income certificate. "
            "Extract the applicant name, annual family income in INR (integer numbers only), "
            "date of certificate issuance (converted strictly to YYYY-MM-DD format), issuing state, and issuing authority. "
            "Even if the scan has phone shadows, stamps, or slight tilt, read the official text accurately. "
            "Return valid JSON adhering strictly to the schema."
        )

        part = types.Part.from_bytes(data=image_bytes, mime_type=mime_type)
        response = self._generate_with_retry(
            model="gemini-2.5-flash",
            contents=[part, prompt],
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=IncomeCertData,
                temperature=0.0,
            ),
        )

        return IncomeCertData.model_validate_json(response.text)

    def extract_handwritten_form(self, image_bytes: bytes, mime_type: str = "image/png") -> HandwrittenFormData:
        """Extract structured fields from handwritten or stamped student fee / enrollment verification slip."""
        if not self.is_available():
            raise ValueError(
                "GEMINI_API_KEY is not configured. Please set GEMINI_API_KEY in your environment or .env file."
            )

        prompt = (
            "You are a specialized educational document OCR assistant. "
            "Examine this handwritten or stamped college fee receipt and student enrollment slip. "
            "Extract the educational institution name, course and semester enrolled, bank IFSC code, declared scheme, "
            "and any handwritten or stamped endorsement notes. "
            "Return valid JSON adhering strictly to the schema."
        )

        part = types.Part.from_bytes(data=image_bytes, mime_type=mime_type)
        response = self._generate_with_retry(
            model="gemini-2.5-flash",
            contents=[part, prompt],
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=HandwrittenFormData,
                temperature=0.0,
            ),
        )

        return HandwrittenFormData.model_validate_json(response.text)

    def extract_supporting_doc(self, image_bytes: bytes, mime_type: str = "image/png") -> SupportingDocData:
        """Extract structured fields from supporting citizen credentials (Caste, Domicile, Passbook)."""
        if not self.is_available():
            raise ValueError(
                "GEMINI_API_KEY is not configured. Please set GEMINI_API_KEY in your environment or .env file."
            )

        prompt = (
            "You are a specialized government document OCR assistant. "
            "Examine this official citizen supporting credential (such as a Caste Certificate, Domicile Certificate, Bank Passbook, or Ration Card). "
            "Extract the document type, card/certificate holder name, issuing authority or bank branch, reference or certificate number, "
            "caste category or classification, and any summary remarks. "
            "Do NOT attempt to look for or output sensitive national identity numbers (e.g. Aadhaar digits). "
            "Return valid JSON adhering strictly to the schema."
        )

        part = types.Part.from_bytes(data=image_bytes, mime_type=mime_type)
        response = self._generate_with_retry(
            model="gemini-2.5-flash",
            contents=[part, prompt],
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=SupportingDocData,
                temperature=0.0,
            ),
        )

        return SupportingDocData.model_validate_json(response.text)

    def transcribe_vernacular_audio(self, audio_bytes: bytes, mime_type: str = "audio/wav") -> str:
        """
        Transcribe spoken citizen vernacular audio (Awadhi, Bhojpuri, Hindi, Urdu) using Gemini 2.5 Flash.
        Produces accurate, clean transcription in the speaker's language.
        """
        if not self.is_available():
            raise ValueError(
                "GEMINI_API_KEY is not configured. Please set GEMINI_API_KEY in your environment or .env file."
            )

        prompt = (
            "You are an expert vernacular transcription assistant for Uttar Pradesh citizen services. "
            "Listen to this citizen's spoken voice clip (which may be in Hindi, Bhojpuri, Awadhi, or Urdu). "
            "Transcribe the spoken words accurately and faithfully in the speaker's language "
            "(using Devanagari script for Hindi/Bhojpuri/Awadhi, or Nastaliq/Arabic script for Urdu). "
            "Output ONLY the transcribed text without extra preamble, quotation marks, or commentary."
        )

        part = types.Part.from_bytes(data=audio_bytes, mime_type=mime_type)
        response = self._generate_with_retry(
            model="gemini-2.5-flash",
            contents=[part, prompt],
        )

        return response.text.strip()
