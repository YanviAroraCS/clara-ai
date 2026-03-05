"""
Clara AI - Pipeline B: Onboarding Call to v2 Agent
Updates v1 agent with onboarding-confirmed configurations
"""

import json
from typing import Dict, List, Any
from pathlib import Path

from src.models import (
    AccountMemo, RetellAgentSpec, ChangeLogEntry, VersionDiff,
    BusinessHours, EmergencyRouting, NonEmergencyRouting, CallTransferRules,
    IntegrationConstraint
)
from src.utils.extractor import InformationExtractor
from src.utils.prompt_generator import PromptGenerator
from src.storage.storage_manager import StorageManager


class OnboardingToV2Pipeline:
    """Pipeline to update v1 agent to v2 using onboarding data"""
    
    def __init__(self, storage_path: str = "data/outputs"):
        self.extractor = InformationExtractor()
        self.prompt_generator = PromptGenerator()
        self.storage = StorageManager(storage_path)
    
    def process(self, transcript: str, account_id: str) -> Dict:
        """
        Process onboarding call and update to v2
        
        Args:
            transcript: Onboarding call transcript text
            account_id: Account identifier (must have v1)
            
        Returns:
            Dict with paths to v2 files, changelog, and summary
        """
        print(f"Processing onboarding call for account: {account_id}")
        
        # Step 1: Load v1 data
        v1_memo = self.storage.load_account_memo(account_id, version="v1")
        if not v1_memo:
            raise ValueError(f"No v1 found for account {account_id}. Run demo pipeline first.")
        
        v1_memo_obj = AccountMemo.from_dict(v1_memo)
        
        # Step 2: Extract new information from onboarding transcript
        extracted_v2 = self.extractor.extract_from_transcript(transcript, call_type="onboarding")
        
        # Step 3: Merge v1 with onboarding updates
        v2_memo = self._build_account_memo_v2(v1_memo_obj, extracted_v2)
        
        # Step 4: Generate changelog
        changelog = self._generate_changelog(v1_memo_obj, v2_memo)
        
        # Step 5: Generate v2 agent spec
        agent_spec = self._build_agent_spec_v2(v2_memo)
        
        # Step 6: Save v2 artifacts
        memo_path = self.storage.save_account_memo(
            v2_memo.to_dict(), 
            account_id, 
            version="v2"
        )
        spec_path = self.storage.save_agent_spec(
            agent_spec.to_dict(), 
            account_id, 
            version="v2"
        )
        changelog_path, changelog_md_path = self.storage.save_changelog(
            changelog.to_dict(),
            account_id
        )
        
        return {
            'account_id': account_id,
            'version': 'v2',
            'account_memo_path': memo_path,
            'agent_spec_path': spec_path,
            'changelog_path': changelog_path,
            'changelog_md_path': changelog_md_path,
            'changes_count': len(changelog.changes),
            'new_questions': changelog.new_questions,
            'resolved_questions': changelog.resolved_questions,
            'success': True
        }
    
    def _build_account_memo_v2(self, v1_memo: AccountMemo, extracted: Dict) -> AccountMemo:
        """Build v2 account memo by merging v1 with onboarding updates"""
        
        # Create new memo based on v1
        v2_memo = AccountMemo(
            account_id=v1_memo.account_id,
            company_name=self._update_field(v1_memo.company_name, extracted.get('company_name')),
            version='v2',
            office_address=self._update_field(v1_memo.office_address, extracted.get('office_address')),
            services_supported=self._merge_lists(v1_memo.services_supported, extracted.get('services_supported', [])),
            emergency_definition=self._merge_lists(v1_memo.emergency_definition, extracted.get('emergency_definition', [])),
            integration_constraints=self._merge_constraints(
                v1_memo.integration_constraints, 
                extracted.get('integration_constraints', [])
            ),
            questions_or_unknowns=[],  # Will be populated after merge
            notes="Updated after onboarding call. Configuration confirmed.",
            source="onboarding_call",
            created_at=v1_memo.created_at
        )
        
        # Update business hours (onboarding overrides demo)
        bh_v1 = v1_memo.business_hours
        bh_extracted = extracted.get('business_hours', {})
        
        if bh_extracted and (bh_extracted.get('days') or bh_extracted.get('start_time')):
            # Onboarding provided new hours - use them
            v2_memo.business_hours = BusinessHours(
                days=bh_extracted.get('days', bh_v1.days if bh_v1 else []),
                start_time=bh_extracted.get('start_time', bh_v1.start_time if bh_v1 else ''),
                end_time=bh_extracted.get('end_time', bh_v1.end_time if bh_v1 else ''),
                timezone=bh_extracted.get('timezone', bh_v1.timezone if bh_v1 else '')
            )
        else:
            v2_memo.business_hours = bh_v1
        
        # Update emergency routing (onboarding overrides)
        er_v1 = v1_memo.emergency_routing_rules
        er_extracted = extracted.get('emergency_routing_rules', {})
        
        if er_extracted:
            v2_memo.emergency_routing_rules = EmergencyRouting(
                contact_order=er_extracted.get('contact_order', er_v1.contact_order if er_v1 else []),
                phone_numbers=er_extracted.get('phone_numbers', er_v1.phone_numbers if er_v1 else []),
                timeout_seconds=er_extracted.get('timeout_seconds', er_v1.timeout_seconds if er_v1 else 60),
                retry_attempts=er_extracted.get('retry_attempts', er_v1.retry_attempts if er_v1 else 1),
                fallback_action=er_extracted.get('fallback_action', er_v1.fallback_action if er_v1 else 'notify_dispatch')
            )
        else:
            v2_memo.emergency_routing_rules = er_v1
        
        # Update non-emergency routing
        ner_v1 = v1_memo.non_emergency_routing_rules
        ner_extracted = extracted.get('non_emergency_routing_rules')
        
        if ner_extracted:
            v2_memo.non_emergency_routing_rules = NonEmergencyRouting(
                handling_method=ner_extracted.get('handling_method', ner_v1.handling_method if ner_v1 else 'take_message'),
                response_time_commitment=ner_extracted.get('response_time_commitment', ner_v1.response_time_commitment if ner_v1 else 'within 24 hours')
            )
        else:
            v2_memo.non_emergency_routing_rules = ner_v1
        
        # Update transfer rules
        tr_v1 = v1_memo.call_transfer_rules
        tr_extracted = extracted.get('call_transfer_rules')
        
        if tr_extracted:
            v2_memo.call_transfer_rules = CallTransferRules(
                timeout_seconds=tr_extracted.get('timeout_seconds', tr_v1.timeout_seconds if tr_v1 else 60),
                retry_attempts=tr_extracted.get('retry_attempts', tr_v1.retry_attempts if tr_v1 else 1),
                failure_message=tr_extracted.get('failure_message', tr_v1.failure_message if tr_v1 else ''),
                fallback_contacts=tr_extracted.get('fallback_contacts', tr_v1.fallback_contacts if tr_v1 else [])
            )
        else:
            v2_memo.call_transfer_rules = tr_v1
        
        # Identify new questions after onboarding
        v2_memo.questions_or_unknowns = extracted.get('questions_or_unknowns', [])
        
        return v2_memo
    
    def _update_field(self, old_val: str, new_val: str) -> str:
        """Update field: onboarding value overrides demo value if provided"""
        if new_val and new_val.strip():
            return new_val
        return old_val
    
    def _merge_lists(self, old_list: List, new_list: List) -> List:
        """Merge lists: combine and remove duplicates"""
        combined = list(set(old_list + new_list))
        return combined
    
    def _merge_constraints(self, old_constraints: List, new_constraints: List) -> List:
        """Merge integration constraints"""
        # Convert to dict by system for deduplication
        constraints_map = {}
        
        for c in old_constraints:
            if isinstance(c, dict):
                key = f"{c.get('system', '')}:{c.get('rule', '')}"
                constraints_map[key] = IntegrationConstraint(**c)
            else:
                key = f"{c.system}:{c.rule}"
                constraints_map[key] = c
        
        for c in new_constraints:
            if isinstance(c, dict):
                key = f"{c.get('system', '')}:{c.get('rule', '')}"
                constraints_map[key] = IntegrationConstraint(**c)
            else:
                key = f"{c.system}:{c.rule}"
                constraints_map[key] = c
        
        return list(constraints_map.values())
    
    def _generate_changelog(self, v1_memo: AccountMemo, v2_memo: AccountMemo) -> VersionDiff:
        """Generate detailed changelog between v1 and v2"""
        changes = []
        resolved_questions = []
        
        # Compare company name
        if v1_memo.company_name != v2_memo.company_name and v2_memo.company_name:
            changes.append(ChangeLogEntry(
                field="company_name",
                old_value=v1_memo.company_name,
                new_value=v2_memo.company_name,
                reason="Confirmed during onboarding"
            ))
        
        # Compare business hours
        v1_bh = v1_memo.business_hours
        v2_bh = v2_memo.business_hours
        
        if v1_bh and v2_bh:
            if v1_bh.days != v2_bh.days:
                changes.append(ChangeLogEntry(
                    field="business_hours.days",
                    old_value=v1_bh.days,
                    new_value=v2_bh.days,
                    reason="Updated to exact schedule"
                ))
            
            if v1_bh.start_time != v2_bh.start_time or v1_bh.end_time != v2_bh.end_time:
                changes.append(ChangeLogEntry(
                    field="business_hours.time",
                    old_value=f"{v1_bh.start_time}-{v1_bh.end_time}",
                    new_value=f"{v2_bh.start_time}-{v2_bh.end_time}",
                    reason="Confirmed exact hours"
                ))
            
            if v1_bh.timezone != v2_bh.timezone and v2_bh.timezone:
                changes.append(ChangeLogEntry(
                    field="business_hours.timezone",
                    old_value=v1_bh.timezone,
                    new_value=v2_bh.timezone,
                    reason="Timezone confirmed"
                ))
        
        # Compare emergency routing
        v1_er = v1_memo.emergency_routing_rules
        v2_er = v2_memo.emergency_routing_rules
        
        if v1_er and v2_er:
            if v1_er.phone_numbers != v2_er.phone_numbers and v2_er.phone_numbers:
                changes.append(ChangeLogEntry(
                    field="emergency_routing.phone_numbers",
                    old_value=v1_er.phone_numbers,
                    new_value=v2_er.phone_numbers,
                    reason="Emergency contacts confirmed"
                ))
            
            if v1_er.timeout_seconds != v2_er.timeout_seconds:
                changes.append(ChangeLogEntry(
                    field="emergency_routing.timeout",
                    old_value=v1_er.timeout_seconds,
                    new_value=v2_er.timeout_seconds,
                    reason="Transfer timeout specified"
                ))
        
        # Compare services
        if set(v1_memo.services_supported) != set(v2_memo.services_supported):
            changes.append(ChangeLogEntry(
                field="services_supported",
                old_value=v1_memo.services_supported,
                new_value=v2_memo.services_supported,
                reason="Service list updated"
            ))
        
        # Compare emergency definitions
        if set(v1_memo.emergency_definition) != set(v2_memo.emergency_definition):
            changes.append(ChangeLogEntry(
                field="emergency_definition",
                old_value=v1_memo.emergency_definition,
                new_value=v2_memo.emergency_definition,
                reason="Emergency criteria clarified"
            ))
        
        # Track resolved questions
        v1_questions = set(v1_memo.questions_or_unknowns)
        v2_questions = set(v2_memo.questions_or_unknowns)
        
        # Questions that were in v1 but not in v2 = resolved
        resolved = v1_questions - v2_questions
        resolved_questions = list(resolved)
        
        # New questions in v2
        new_questions = list(v2_questions - v1_questions)
        
        return VersionDiff(
            account_id=v1_memo.account_id,
            version_from="v1",
            version_to="v2",
            changes=changes,
            new_questions=new_questions,
            resolved_questions=resolved_questions
        )
    
    def _build_agent_spec_v2(self, v2_memo: AccountMemo) -> RetellAgentSpec:
        """Build v2 RetellAgentSpec from v2 AccountMemo"""
        
        # Generate updated system prompt
        system_prompt = self.prompt_generator.generate_system_prompt(
            v2_memo.to_dict()
        )
        
        # Get business hours
        bh = v2_memo.business_hours
        timezone = bh.timezone if bh else ""
        start_time = bh.start_time if bh else ""
        end_time = bh.end_time if bh else ""
        
        # Get emergency contacts
        er = v2_memo.emergency_routing_rules
        emergency_contacts = er.phone_numbers if er else []
        
        # Get transfer rules
        tr = v2_memo.call_transfer_rules
        timeout = tr.timeout_seconds if tr else 60
        failure_msg = tr.failure_message if tr else ""
        
        return RetellAgentSpec(
            agent_name=f"Clara - {v2_memo.company_name}",
            voice_style="professional_friendly",
            system_prompt=system_prompt,
            timezone=timezone,
            business_hours_start=start_time,
            business_hours_end=end_time,
            office_address=v2_memo.office_address,
            emergency_contacts=emergency_contacts,
            transfer_timeout_seconds=timeout,
            transfer_failure_message=failure_msg,
            fallback_protocol="Take complete message, notify dispatch, assure callback",
            version="v2",
            account_id=v2_memo.account_id
        )
    
    def batch_process(self, transcripts_dir: str) -> list:
        """Process multiple onboarding transcripts"""
        results = []
        transcript_path = Path(transcripts_dir)
        
        if not transcript_path.exists():
            print(f"Directory not found: {transcripts_dir}")
            return results
        
        for file_path in transcript_path.glob("*.txt"):
            account_id = file_path.stem
            
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    transcript = f.read()
                
                result = self.process(transcript, account_id)
                results.append(result)
                print(f"✓ Updated to v2: {account_id}")
                
            except Exception as e:
                print(f"✗ Failed: {account_id} - {str(e)}")
                results.append({
                    'account_id': account_id,
                    'error': str(e),
                    'success': False
                })
        
        return results
