"""
Clara AI - Onboarding Automation System
Data Models for Account Memo and Retell Agent Configuration
"""

from typing import List, Dict, Optional, Any
from dataclasses import dataclass, field, asdict
from datetime import datetime
from enum import Enum


def _now_iso():
    """Get current timestamp in ISO format"""
    return datetime.now().isoformat()


class DayOfWeek(Enum):
    MONDAY = "monday"
    TUESDAY = "tuesday"
    WEDNESDAY = "wednesday"
    THURSDAY = "thursday"
    FRIDAY = "friday"
    SATURDAY = "saturday"
    SUNDAY = "sunday"


@dataclass
class BusinessHours:
    days: List[str] = field(default_factory=list)
    start_time: str = ""
    end_time: str = ""
    timezone: str = ""
    
    def to_dict(self) -> Dict:
        return asdict(self)


@dataclass
class EmergencyRouting:
    contact_order: List[str] = field(default_factory=list)
    phone_numbers: List[str] = field(default_factory=list)
    timeout_seconds: int = 60
    retry_attempts: int = 1
    fallback_action: str = ""


@dataclass
class NonEmergencyRouting:
    handling_method: str = ""
    available_hours: Optional[BusinessHours] = None
    response_time_commitment: str = ""


@dataclass
class CallTransferRules:
    timeout_seconds: int = 60
    retry_attempts: int = 1
    failure_message: str = ""
    fallback_contacts: List[str] = field(default_factory=list)


@dataclass
class IntegrationConstraint:
    system: str = ""
    rule: str = ""
    action_if_violated: str = ""


@dataclass
class FlowSummary:
    greeting: str = ""
    steps: List[str] = field(default_factory=list)
    closing: str = ""


@dataclass
class AccountMemo:
    account_id: str = ""
    company_name: str = ""
    version: str = "v1"
    business_hours: Optional[BusinessHours] = None
    office_address: str = ""
    services_supported: List[str] = field(default_factory=list)
    emergency_definition: List[str] = field(default_factory=list)
    emergency_routing_rules: Optional[EmergencyRouting] = None
    non_emergency_routing_rules: Optional[NonEmergencyRouting] = None
    call_transfer_rules: Optional[CallTransferRules] = None
    integration_constraints: List[IntegrationConstraint] = field(default_factory=list)
    after_hours_flow_summary: Optional[FlowSummary] = None
    office_hours_flow_summary: Optional[FlowSummary] = None
    questions_or_unknowns: List[str] = field(default_factory=list)
    notes: str = ""
    created_at: str = ""
    updated_at: str = ""
    source: str = ""
    
    def __post_init__(self):
        if not self.created_at:
            self.created_at = _now_iso()
        if not self.updated_at:
            self.updated_at = _now_iso()
    
    def to_dict(self) -> Dict[str, Any]:
        result = {}
        for key, value in asdict(self).items():
            if isinstance(value, Enum):
                result[key] = value.value
            elif hasattr(value, 'to_dict'):
                result[key] = value.to_dict()
            else:
                result[key] = value
        return result
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'AccountMemo':
        if 'business_hours' in data and data['business_hours']:
            data['business_hours'] = BusinessHours(**data['business_hours'])
        if 'emergency_routing_rules' in data and data['emergency_routing_rules']:
            data['emergency_routing_rules'] = EmergencyRouting(**data['emergency_routing_rules'])
        if 'non_emergency_routing_rules' in data and data['non_emergency_routing_rules']:
            data['non_emergency_routing_rules'] = NonEmergencyRouting(**data['non_emergency_routing_rules'])
        if 'call_transfer_rules' in data and data['call_transfer_rules']:
            data['call_transfer_rules'] = CallTransferRules(**data['call_transfer_rules'])
        if 'integration_constraints' in data and data['integration_constraints']:
            data['integration_constraints'] = [
                IntegrationConstraint(**c) for c in data['integration_constraints']
            ]
        if 'after_hours_flow_summary' in data and data['after_hours_flow_summary']:
            data['after_hours_flow_summary'] = FlowSummary(**data['after_hours_flow_summary'])
        if 'office_hours_flow_summary' in data and data['office_hours_flow_summary']:
            data['office_hours_flow_summary'] = FlowSummary(**data['office_hours_flow_summary'])
        return cls(**data)


@dataclass
class RetellAgentSpec:
    agent_name: str = ""
    voice_style: str = "professional_friendly"
    system_prompt: str = ""
    timezone: str = ""
    business_hours_start: str = ""
    business_hours_end: str = ""
    office_address: str = ""
    emergency_contacts: List[str] = field(default_factory=list)
    tool_invocation_placeholders: List[str] = field(default_factory=list)
    transfer_timeout_seconds: int = 60
    transfer_failure_message: str = ""
    fallback_protocol: str = ""
    version: str = "v1"
    account_id: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class ChangeLogEntry:
    field: str = ""
    old_value: Any = None
    new_value: Any = None
    reason: str = ""
    timestamp: str = ""
    
    def __post_init__(self):
        if not self.timestamp:
            self.timestamp = _now_iso()


@dataclass
class VersionDiff:
    account_id: str = ""
    version_from: str = "v1"
    version_to: str = "v2"
    changes: List[ChangeLogEntry] = field(default_factory=list)
    new_questions: List[str] = field(default_factory=list)
    resolved_questions: List[str] = field(default_factory=list)
    generated_at: str = ""
    
    def __post_init__(self):
        if not self.generated_at:
            self.generated_at = _now_iso()
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'account_id': self.account_id,
            'version_from': self.version_from,
            'version_to': self.version_to,
            'changes': [asdict(c) for c in self.changes],
            'new_questions': self.new_questions,
            'resolved_questions': self.resolved_questions,
            'generated_at': self.generated_at
        }
