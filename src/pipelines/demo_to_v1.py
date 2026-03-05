"""
Clara AI - Pipeline A: Demo Call to v1 Agent
Converts demo call transcripts to preliminary agent configuration
"""

import json
from typing import Dict, Optional
from pathlib import Path

from src.models import AccountMemo, RetellAgentSpec, BusinessHours, EmergencyRouting
from src.utils.extractor import InformationExtractor
from src.utils.prompt_generator import PromptGenerator
from src.storage.storage_manager import StorageManager


class DemoToV1Pipeline:
    """Pipeline to generate v1 agent from demo call transcript"""
    
    def __init__(self, storage_path: str = "data/outputs"):
        self.extractor = InformationExtractor()
        self.prompt_generator = PromptGenerator()
        self.storage = StorageManager(storage_path)
    
    def process(self, transcript: str, account_id: str) -> Dict:
        """
        Process demo call transcript and generate v1 artifacts
        
        Args:
            transcript: Demo call transcript text
            account_id: Unique account identifier
            
        Returns:
            Dict with paths to generated files and summary
        """
        print(f"Processing demo call for account: {account_id}")
        
        # Step 1: Extract information from transcript
        extracted = self.extractor.extract_from_transcript(transcript, call_type="demo")
        
        # Step 2: Build Account Memo v1
        account_memo = self._build_account_memo_v1(extracted, account_id)
        
        # Step 3: Generate Retell Agent Spec v1
        agent_spec = self._build_agent_spec_v1(account_memo)
        
        # Step 4: Save to storage
        memo_path = self.storage.save_account_memo(
            account_memo.to_dict(), 
            account_id, 
            version="v1"
        )
        spec_path = self.storage.save_agent_spec(
            agent_spec.to_dict(), 
            account_id, 
            version="v1"
        )
        
        return {
            'account_id': account_id,
            'version': 'v1',
            'account_memo_path': memo_path,
            'agent_spec_path': spec_path,
            'questions_or_unknowns': account_memo.questions_or_unknowns,
            'extracted_fields': list(extracted.keys()),
            'success': True
        }
    
    def _build_account_memo_v1(self, extracted: Dict, account_id: str) -> AccountMemo:
        """Build AccountMemo object from extracted data"""
        
        # Business hours
        bh_data = extracted.get('business_hours', {}) or {}
        business_hours = BusinessHours(
            days=bh_data.get('days', []),
            start_time=bh_data.get('start_time', ''),
            end_time=bh_data.get('end_time', ''),
            timezone=bh_data.get('timezone', '')
        ) if bh_data else None
        
        # Emergency routing
        er_data = extracted.get('emergency_routing_rules', {}) or {}
        emergency_routing = EmergencyRouting(
            contact_order=er_data.get('contact_order', ['on-call technician']),
            phone_numbers=er_data.get('phone_numbers', []),
            timeout_seconds=er_data.get('timeout_seconds', 60),
            retry_attempts=er_data.get('retry_attempts', 1),
            fallback_action=er_data.get('fallback_action', 'notify_dispatch')
        ) if er_data else None
        
        return AccountMemo(
            account_id=account_id,
            company_name=extracted.get('company_name', ''),
            version='v1',
            business_hours=business_hours,
            office_address=extracted.get('office_address', ''),
            services_supported=extracted.get('services_supported', []),
            emergency_definition=extracted.get('emergency_definition', []),
            emergency_routing_rules=emergency_routing,
            non_emergency_routing_rules=extracted.get('non_emergency_routing_rules'),
            call_transfer_rules=extracted.get('call_transfer_rules'),
            integration_constraints=extracted.get('integration_constraints', []),
            questions_or_unknowns=extracted.get('questions_or_unknowns', []),
            notes=f"Preliminary configuration from demo call. Requires onboarding confirmation.",
            source="demo_call"
        )
    
    def _build_agent_spec_v1(self, account_memo: AccountMemo) -> RetellAgentSpec:
        """Build RetellAgentSpec from AccountMemo"""
        
        # Generate system prompt
        system_prompt = self.prompt_generator.generate_system_prompt(
            account_memo.to_dict()
        )
        
        # Get business hours details
        bh = account_memo.business_hours
        timezone = bh.timezone if bh else ""
        start_time = bh.start_time if bh else ""
        end_time = bh.end_time if bh else ""
        
        # Get emergency contacts
        er = account_memo.emergency_routing_rules
        emergency_contacts = er.phone_numbers if er else []
        
        # Get transfer rules
        tr = account_memo.call_transfer_rules
        if isinstance(tr, dict):
            timeout = tr.get('timeout_seconds', 60)
            failure_msg = tr.get('failure_message', '')
        else:
            timeout = tr.timeout_seconds if tr else 60
            failure_msg = tr.failure_message if tr else ''
        
        return RetellAgentSpec(
            agent_name=f"Clara - {account_memo.company_name}",
            voice_style="professional_friendly",
            system_prompt=system_prompt,
            timezone=timezone,
            business_hours_start=start_time,
            business_hours_end=end_time,
            office_address=account_memo.office_address,
            emergency_contacts=emergency_contacts,
            transfer_timeout_seconds=timeout,
            transfer_failure_message=failure_msg,
            fallback_protocol="Take complete message, notify dispatch, assure callback",
            version="v1",
            account_id=account_memo.account_id
        )
    
    def batch_process(self, transcripts_dir: str) -> list:
        """
        Process multiple demo transcripts from directory
        
        Args:
            transcripts_dir: Path to directory containing transcript files
            
        Returns:
            List of processing results
        """
        results = []
        transcript_path = Path(transcripts_dir)
        
        if not transcript_path.exists():
            print(f"Directory not found: {transcripts_dir}")
            return results
        
        for file_path in transcript_path.glob("*.txt"):
            account_id = file_path.stem  # filename without extension
            
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    transcript = f.read()
                
                result = self.process(transcript, account_id)
                results.append(result)
                print(f"✓ Processed: {account_id}")
                
            except Exception as e:
                print(f"✗ Failed: {account_id} - {str(e)}")
                results.append({
                    'account_id': account_id,
                    'error': str(e),
                    'success': False
                })
        
        return results
