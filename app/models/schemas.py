from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator


class ScoreRequestPayload(BaseModel):
	model_config = ConfigDict(extra="allow")

	talent_id: Optional[str] = None
	id: Optional[str] = None
	verified: Optional[bool] = None
	last_login_at: Optional[datetime] = None
	talent_profile: Optional[Dict[str, Any]] = None
	request: Optional[Dict[str, Any]] = None
	base_match_score: Optional[float] = Field(default=None, ge=0, le=100)

	@model_validator(mode="after")
	def validate_payload_shape(self) -> "ScoreRequestPayload":
		has_direct_profile = isinstance(self.talent_profile, dict)
		has_wrapped_request = isinstance(self.request, dict)
		if not has_direct_profile and not has_wrapped_request:
			raise ValueError("Payload invalide: fournir `talent_profile` (direct) ou `request` (wrapped).")
		return self


class ProfileUpdatedEvent(BaseModel):
	model_config = ConfigDict(extra="allow")

	event_type: str = Field(default="PROFILE_UPDATED")
	event_id: Optional[str] = None
	occurred_at: Optional[datetime] = None
	source_system: Optional[str] = None
	payload: ScoreRequestPayload


class ScoreResult(BaseModel):
	ok: bool
	type: str
	scoring_version: str
	talent_id: Optional[str]
	score: int = Field(ge=0, le=100)
	score_band: str
	threshold: int
	threshold_passed: bool
	breakdown: Dict[str, int]
	notes: List[str]
	recommendations: List[str]
	strengths: List[str]
	weaknesses: List[str]
	matching_score: int = Field(ge=0, le=100)
	matching_delta: Optional[int] = None
	matching_breakdown: Dict[str, int]
	computed_at: datetime


class ProfileUpdatedEventResult(BaseModel):
	ok: bool
	event_type: str
	event_id: Optional[str]
	processed_at: datetime
	result: ScoreResult
