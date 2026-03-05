"""
Clara AI - Information Extractor
Zero-cost rule-based extraction from call transcripts
No LLM calls - uses pattern matching and keyword extraction
"""

import re
from typing import Dict, List, Any, Optional


class InformationExtractor:
    """Extracts structured data from call transcripts using rule-based parsing"""
    
    def __init__(self):
        # Define extraction patterns
        self.patterns = {
            'company_name': [
                r'(?:company|business|firm)\s+(?:is|called)\s+([^,.\n]+)',
                r'this\s+is\s+([^,.\n]+)\s+(?:fire|sprinkler|hvac|electrical)',
            ],
            'business_hours': {
                'days': [
                    r'(monday|tuesday|wednesday|thursday|friday|saturday|sunday)\s+through\s+(monday|tuesday|wednesday|thursday|friday|saturday|sunday)',
                    r'(monday|tuesday|wednesday|thursday|friday|saturday|sunday)\s+to\s+(monday|tuesday|wednesday|thursday|friday|saturday|sunday)',
                    r'(?:open|hours)\s+(?:are?\s+)?(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday)[^,.]*',
                ],
                'time_range': [
                    r'(\d{1,2}:\d{2})\s*(?:am|pm)?\s*(?:to|until|through)\s*(\d{1,2}:\d{2})\s*(?:am|pm)?',
                    r'(\d{1,2})\s*(?:am|pm)\s*(?:to|until)\s*(\d{1,2})\s*(?:am|pm)',
                ],
                'timezone': [
                    r'(eastern|central|mountain|pacific)\s+(?:standard|daylight)?\s*time',
                    r'\b(EST|CST|MST|PST|EDT|CDT|MDT|PDT)\b',
                ]
            },
            'emergency_keywords': [
                'sprinkler leak', 'fire alarm', 'alarm triggered', 'water flowing',
                'extinguisher discharge', 'emergency', 'urgent', 'leak', 'flooding',
                'fire', 'alarm sounding', 'system down', 'critical'
            ],
            'services': {
                'fire_protection': ['fire protection', 'fire alarm', 'fire extinguisher'],
                'sprinkler': ['sprinkler', 'sprinkler system', 'fire suppression'],
                'hvac': ['hvac', 'heating', 'cooling', 'air conditioning', 'ventilation'],
                'electrical': ['electrical', 'electrician', 'wiring'],
                'alarm': ['alarm', 'monitoring', 'security'],
            },
            'address': [
                r'(?:located|address|office)\s+(?:is|at)\s+([^,.\n]+(?:street|st|avenue|ave|road|rd|drive|dr|boulevard|blvd|lane|ln)[^,.\n]*)',
                r'\d+\s+[^,.\n]*(?:street|st|avenue|ave|road|rd|drive|dr)',
            ],
            'phone': [
                r'(\d{3}[-.]?\d{3}[-.]?\d{4})',
                r'\(\d{3}\)\s*\d{3}[-.]?\d{4}',
            ]
        }
    
    def extract_from_transcript(self, transcript: str, call_type: str = "demo") -> Dict[str, Any]:
        """
        Extract structured information from transcript
        
        Args:
            transcript: Raw call transcript text
            call_type: "demo" or "onboarding"
        
        Returns:
            Dict with extracted fields
        """
        result = {
            'company_name': self._extract_company_name(transcript),
            'business_hours': self._extract_business_hours(transcript),
            'office_address': self._extract_address(transcript),
            'services_supported': self._extract_services(transcript),
            'emergency_definition': self._extract_emergency_definitions(transcript),
            'emergency_routing_rules': self._extract_emergency_routing(transcript),
            'non_emergency_routing_rules': self._extract_non_emergency_routing(transcript),
            'call_transfer_rules': self._extract_transfer_rules(transcript),
            'integration_constraints': self._extract_integration_constraints(transcript),
            'questions_or_unknowns': [],
            'notes': f"Extracted from {call_type} call transcript"
        }
        
        # Identify missing required fields
        result['questions_or_unknowns'] = self._identify_missing_fields(result, call_type)
        
        return result
    
    def _extract_company_name(self, text: str) -> str:
        """Extract company name"""
        for pattern in self.patterns['company_name']:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(1).strip()
        
        # Fallback: look for company introduction
        match = re.search(r'(?:this is|we are|i am with)\s+([^,.\n]{3,50}?)(?:\s+(?:fire|sprinkler|hvac|company|services))', text, re.IGNORECASE)
        if match:
            return match.group(1).strip()
        
        return ""
    
    def _extract_business_hours(self, text: str) -> Optional[Dict]:
        """Extract business hours"""
        days = []
        start_time = ""
        end_time = ""
        timezone = ""
        
        # Extract days
        day_patterns = [
            r'(monday|tuesday|wednesday|thursday|friday|saturday|sunday)\s+(?:through|to|thru)\s+(monday|tuesday|wednesday|thursday|friday|saturday|sunday)',
            r'(monday|tuesday|wednesday|thursday|friday|saturday|sunday)\s+(-|–)\s+(monday|tuesday|wednesday|thursday|friday|saturday|sunday)',
        ]
        
        for pattern in day_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                start_day = match.group(1).lower()
                end_day = match.group(3).lower() if len(match.groups()) > 2 else match.group(2).lower()
                days = self._expand_day_range(start_day, end_day)
                break
        
        # If specific days mentioned
        if not days:
            day_keywords = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday']
            found_days = [d for d in day_keywords if re.search(rf'\b{d}\b', text, re.IGNORECASE)]
            if found_days:
                days = found_days
        
        # Extract time range
        time_match = re.search(r'(\d{1,2}):?(\d{2})?\s*(am|pm)?\s*(?:to|until|through|-)\s*(\d{1,2}):?(\d{2})?\s*(am|pm)?', text, re.IGNORECASE)
        if time_match:
            start_hour = time_match.group(1)
            start_min = time_match.group(2) or "00"
            start_period = time_match.group(3) or ""
            end_hour = time_match.group(4)
            end_min = time_match.group(5) or "00"
            end_period = time_match.group(6) or ""
            
            start_time = f"{start_hour}:{start_min} {start_period}".strip()
            end_time = f"{end_hour}:{end_min} {end_period}".strip()
        
        # Extract timezone
        tz_match = re.search(r'\b(EST|CST|MST|PST|EDT|CDT|MDT|PDT)\b', text, re.IGNORECASE)
        if tz_match:
            timezone = tz_match.group(1).upper()
        else:
            tz_match = re.search(r'(eastern|central|mountain|pacific)\s+(?:standard|daylight)?\s*time', text, re.IGNORECASE)
            if tz_match:
                timezone = tz_match.group(1).title()
        
        if days or start_time or timezone:
            return {
                'days': days,
                'start_time': start_time,
                'end_time': end_time,
                'timezone': timezone
            }
        
        return None
    
    def _expand_day_range(self, start: str, end: str) -> List[str]:
        """Expand day range like monday-friday to full list"""
        day_order = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday']
        
        try:
            start_idx = day_order.index(start.lower())
            end_idx = day_order.index(end.lower())
            
            if start_idx <= end_idx:
                return day_order[start_idx:end_idx + 1]
            else:
                # Wrap around weekend
                return day_order[start_idx:] + day_order[:end_idx + 1]
        except ValueError:
            return [start, end]
    
    def _extract_address(self, text: str) -> str:
        """Extract office address"""
        for pattern in self.patterns['address']:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                try:
                    return match.group(1).strip()
                except IndexError:
                    # Pattern matched but no group - return full match
                    return match.group(0).strip()
        
        return ""
    
    def _extract_services(self, text: str) -> List[str]:
        """Extract services offered"""
        services = []
        
        for service_type, keywords in self.patterns['services'].items():
            for keyword in keywords:
                if re.search(rf'\b{keyword}\b', text, re.IGNORECASE):
                    services.append(service_type.replace('_', ' ').title())
                    break
        
        return list(set(services))  # Remove duplicates
    
    def _extract_emergency_definitions(self, text: str) -> List[str]:
        """Extract what constitutes an emergency"""
        emergencies = []
        
        # Direct emergency definitions
        emergency_patterns = [
            r'emergency\s+(?:is|means)\s+([^,.\n]+)',
            r'emergencies?\s+(?:include|are)\s+([^,.\n]+)',
            r'(sprinkler leak|fire alarm|alarm triggered|water flowing|extinguisher discharge)',
        ]
        
        for pattern in emergency_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in matches:
                if isinstance(match, tuple):
                    match = match[0]
                emergencies.append(match.strip())
        
        # Keyword scanning
        for keyword in self.patterns['emergency_keywords']:
            if re.search(rf'\b{keyword}\b', text, re.IGNORECASE):
                if keyword not in [e.lower() for e in emergencies]:
                    emergencies.append(keyword)
        
        return list(set(emergencies))
    
    def _extract_emergency_routing(self, text: str) -> Optional[Dict]:
        """Extract emergency routing rules"""
        # Look for phone numbers in context of emergency
        emergency_section = self._extract_section(text, ['emergency', 'after hours', 'urgent'])
        
        phone_numbers = []
        if emergency_section:
            phone_matches = re.findall(r'(\d{3}[-.]?\d{3}[-.]?\d{4})', emergency_section)
            phone_numbers = phone_matches
        
        # Look for timeout/retry patterns
        timeout = 60
        timeout_match = re.search(r'(\d+)\s*(?:second|sec)', text, re.IGNORECASE)
        if timeout_match:
            timeout = int(timeout_match.group(1))
        
        # Contact order
        contact_order = []
        if 'on-call' in text.lower() or 'on call' in text.lower():
            contact_order.append('on-call technician')
        if 'phone tree' in text.lower():
            contact_order.append('phone tree')
        if 'dispatch' in text.lower():
            contact_order.append('dispatch')
        
        return {
            'contact_order': contact_order if contact_order else ['on-call technician'],
            'phone_numbers': phone_numbers,
            'timeout_seconds': timeout,
            'retry_attempts': 1,
            'fallback_action': 'notify_dispatch'
        } if phone_numbers or contact_order else None
    
    def _extract_non_emergency_routing(self, text: str) -> Optional[Dict]:
        """Extract non-emergency routing rules"""
        handling = "take_message"
        
        if re.search(r'schedule\s+(?:call|appointment|callback)', text, re.IGNORECASE):
            handling = "schedule_callback"
        elif re.search(r'take\s+(?:a\s+)?message', text, re.IGNORECASE):
            handling = "take_message"
        
        return {
            'handling_method': handling,
            'response_time_commitment': 'within 24 hours'
        }
    
    def _extract_transfer_rules(self, text: str) -> Optional[Dict]:
        """Extract call transfer rules"""
        timeout = 60
        retry = 1
        
        timeout_match = re.search(r'(\d+)\s*(?:second|sec).*?(?:timeout|transfer)', text, re.IGNORECASE)
        if timeout_match:
            timeout = int(timeout_match.group(1))
        
        retry_match = re.search(r'(\d+)\s*(?:retry|attempt|time)', text, re.IGNORECASE)
        if retry_match:
            retry = int(retry_match.group(1))
        
        # Look for fallback contacts
        fallback = []
        if 'dispatch' in text.lower():
            fallback.append('dispatch')
        if 'supervisor' in text.lower():
            fallback.append('supervisor')
        
        return {
            'timeout_seconds': timeout,
            'retry_attempts': retry,
            'failure_message': 'I apologize, but I am unable to connect you at this moment.',
            'fallback_contacts': fallback if fallback else ['dispatch']
        }
    
    def _extract_integration_constraints(self, text: str) -> List[Dict]:
        """Extract system integration constraints"""
        constraints = []
        
        # Look for ServiceTrade or similar system constraints
        constraint_patterns = [
            r'(?:never|do not|don\'t)\s+(?:create|make)\s+([^,.\n]+)\s+(?:in|within)\s+([^,.\n]+)',
            r'([^,.\n]+)\s+(?:must not|should not|cannot)\s+be\s+([^,.\n]+)',
        ]
        
        for pattern in constraint_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in matches:
                if isinstance(match, tuple):
                    rule = f"{match[0]} in {match[1]}"
                    constraints.append({
                        'system': match[1].strip(),
                        'rule': rule.strip(),
                        'action_if_violated': 'escalate_to_dispatch'
                    })
        
        return constraints
    
    def _extract_section(self, text: str, keywords: List[str]) -> str:
        """Extract a section of text containing specific keywords"""
        sentences = re.split(r'[.!?]+', text)
        relevant = []
        
        for sentence in sentences:
            for keyword in keywords:
                if keyword.lower() in sentence.lower():
                    relevant.append(sentence)
                    break
        
        return '. '.join(relevant)
    
    def _identify_missing_fields(self, result: Dict, call_type: str) -> List[str]:
        """Identify required fields that are missing"""
        missing = []
        
        # Demo call: more lenient
        if call_type == "demo":
            if not result.get('company_name'):
                missing.append("Company name needs confirmation during onboarding")
            if not result.get('business_hours'):
                missing.append("Business hours need to be confirmed during onboarding")
            if not result.get('emergency_routing_rules', {}).get('phone_numbers'):
                missing.append("Emergency contact numbers needed for after-hours routing")
        
        # Onboarding call: more strict
        else:
            if not result.get('business_hours'):
                missing.append("Business hours not specified - critical for routing")
            if not result.get('emergency_definition'):
                missing.append("Emergency definition needed for proper call handling")
        
        return missing
