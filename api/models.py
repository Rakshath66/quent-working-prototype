from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


class InputHash(BaseModel):
    filename: str
    sha256: str


class AssessRequest(BaseModel):
    jurisdiction: str = Field(..., examples=["VARA"])
    reg_version: str = Field(..., examples=["v1.0"])
    input_hashes: List[InputHash]
    flags: Optional[Dict[str, Any]] = None
    engine_version: Optional[str] = None


class OverrideRequest(BaseModel):
    obligation_id: str
    to_status: str
    reason: str
    reviewer_name: str


class SignRequest(BaseModel):
    name: str
    license_id: str
    attestation_text: Optional[str] = None


class UploadResponse(BaseModel):
    file_id: str
    sha256: str


class VerifyResponse(BaseModel):
    json_sha256: str
    anchor_tx: Optional[str]
    status: str
    reviewer: dict
    jurisdiction: str
    reg_version: str
    hashes: dict
    engine_version: str


class RevokeRequest(BaseModel):
    revoked_by: str
    reason: str


class ViewerPage(BaseModel):
    token: str
    file_sha: str
    filename: str
    page_index: int


class ViewerStartRequest(BaseModel):
    reviewer_name: str
    device_id: str


class ViewerStartResponse(BaseModel):
    session_id: str
    expires_at: str
    pages: List[ViewerPage]
