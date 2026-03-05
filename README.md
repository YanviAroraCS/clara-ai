# Clara AI - Onboarding Automation Pipeline

Zero-cost automation system that converts demo calls and onboarding calls into Retell AI voice agent configurations.

## System Overview

```
Demo Call Transcript → [Pipeline A] → Account Memo v1 → Retell Agent Spec v1
                                                            ↓
Onboarding Transcript → [Pipeline B] → Account Memo v2 → Retell Agent Spec v2
                                                            ↓
                                        + Changelog (v1 → v2)
```

## Architecture

### Data Models
- **AccountMemo**: Structured configuration extracted from calls
- **RetellAgentSpec**: Production-ready agent configuration
- **ChangeLogEntry**: Individual field change tracking
- **VersionDiff**: Complete v1 → v2 change documentation

### Pipelines
1. **Pipeline A** (`demo_to_v1.py`): Demo transcript → v1 preliminary configuration
2. **Pipeline B** (`onboarding_to_v2.py`): Onboarding transcript + v1 → v2 confirmed configuration

### Storage
- Local JSON files in `data/outputs/`
- Versioned per account: `accounts/{account_id}/v1/`, `v2/`
- Changelogs: `changelogs/{account_id}_changelog.json`

## Installation

```bash
# Clone repository
cd clara-ai

# Create data directories
mkdir -p data/demo_calls data/onboarding_calls data/outputs

# No external dependencies required (uses only Python standard library)
# Python 3.7+ required
```

## Usage

### 1. Process Demo Calls (v1)

Single transcript:
```bash
python main.py demo data/demo_calls/acme_fire.txt
```

Batch process all demos:
```bash
python main.py demo data/demo_calls/
```

### 2. Process Onboarding Calls (v2)

Single transcript:
```bash
python main.py onboard data/onboarding_calls/acme_fire.txt
```

Batch process all onboarding:
```bash
python main.py onboard data/onboarding_calls/
```

### 3. List All Accounts

```bash
python main.py list
```

## Output Structure

```
data/outputs/
├── accounts/
│   ├── acme_fire/
│   │   ├── v1/
│   │   │   ├── account_memo.json
│   │   │   └── retell_agent_spec.json
│   │   └── v2/
│   │       ├── account_memo.json
│   │       └── retell_agent_spec.json
│   └── ...
└── changelogs/
    ├── acme_fire_changelog.json
    ├── acme_fire_changelog.md
    └── ...
```

## Account Memo Fields

| Field | Description | v1 Source | v2 Update |
|-------|-------------|-----------|-----------|
| `company_name` | Business name | Demo | Confirmed |
| `business_hours` | Days, times, timezone | Demo estimate | Exact confirmed |
| `office_address` | Physical address | If mentioned | Confirmed |
| `services_supported` | Service types | Demo mention | Final list |
| `emergency_definition` | What triggers emergency | Partial | Complete |
| `emergency_routing_rules` | Contact order, numbers | Partial | Exact |
| `non_emergency_routing_rules` | Handling method | Default | Specified |
| `call_transfer_rules` | Timeout, retry, fallback | Default | Exact |
| `integration_constraints` | System rules | If mentioned | Confirmed |
| `questions_or_unknowns` | Missing info | Flagged | Resolved |

## Retell Agent Spec

Generated system prompt includes:
- **Business hours flow**: Greeting → purpose → collect info → route → fallback → close
- **After-hours flow**: Greeting → emergency check → immediate transfer or message → close
- **Transfer protocols**: Timeout handling, retry logic, fallback actions
- **Emergency protocols**: Definition criteria, contact order, dispatch notification
- **Integration rules**: System constraints (e.g., "never create sprinkler jobs")

## Zero-Cost Design

| Component | Approach |
|-----------|----------|
| Extraction | Rule-based pattern matching (no LLM calls) |
| Storage | Local JSON files (no database) |
| Processing | Pure Python (no external APIs) |
| Transcription | Accepts text transcripts (no STT costs) |
| Versioning | Git-trackable JSON files |

## Changelog Format

### JSON
```json
{
  "account_id": "acme_fire",
  "version_from": "v1",
  "version_to": "v2",
  "changes": [
    {
      "field": "business_hours.time",
      "old_value": "8:00-17:00",
      "new_value": "7:00-18:00",
      "reason": "Confirmed exact hours",
      "timestamp": "2026-03-05T13:45:00"
    }
  ],
  "new_questions": [],
  "resolved_questions": ["Business hours needs confirmation"]
}
```

### Markdown
Auto-generated for human readability with:
- All field changes with old/new values
- Reasons for changes
- Resolved questions (✓)
- New questions (?)

## Testing

Sample transcript format (plain text):
```
Sales Rep: Welcome to our demo...
Client: We handle fire alarms and sprinklers...
Sales Rep: What are your hours?
Client: Monday through Friday, 8 to 5...
```

## Prompt Hygiene Checklist

Generated prompts ensure:
- ✓ No technical jargon to callers
- ✓ Minimal question collection
- ✓ Clear emergency vs non-emergency paths
- ✓ Complete transfer and fallback protocols
- ✓ Proper greeting and closing sequences
- ✓ Integration constraints enforced

## Extending

### Add n8n Integration
Export workflow to n8n:
1. HTTP node calls `main.py demo` webhook
2. File trigger watches for new transcripts
3. JSON output feeds to Retell API (or manual import)

### Add Transcription
Integrate Whisper (local) or use provided transcripts:
```python
from utils.transcriber import WhisperTranscriber

transcriber = WhisperTranscriber()
transcript = transcriber.transcribe("recording.mp3")
```

### Add Task Tracking
Integrate with Asana/ClickUp via webhooks in storage manager.

## Evaluation Checklist

| Criteria | Implementation |
|----------|----------------|
| Runs end-to-end | ✓ `main.py demo` + `main.py onboard` |
| Clean retries | ✓ Exception handling in batch processing |
| No hallucination | ✓ Rule-based extraction only |
| Prompt hygiene | ✓ Structured flows, no jargon |
| Versioning | ✓ v1/v2 directories + changelogs |
| Documentation | ✓ This README + code comments |
| Reproducible | ✓ Git-trackable JSON outputs |

## Known Limitations

1. **Extraction accuracy**: Rule-based system may miss nuanced specifications
2. **No fuzzy matching**: Exact patterns required
3. **English only**: Pattern matching optimized for English transcripts

## Production Improvements

With budget/resources:
1. Add local LLM (Llama 3 via Ollama) for better extraction
2. SQLite backend for larger scale
3. n8n workflow automation
4. Real Retell API integration
5. Web UI for review and approval
6. Confidence scoring for extractions

## License

Internal use only - Clara AI Assignment
