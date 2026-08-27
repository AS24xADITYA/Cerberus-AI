import pytest
from attack_intelligence.knowledge_base import KnowledgeBase
from attack_intelligence.taxonomy import AttackFamily

def test_load_all_records():
    kb = KnowledgeBase()
    # Acceptance criteria: unit test loads all 8 YAML files without error
    assert len(kb.records) >= 8, f"Expected at least 8 records, got {len(kb.records)}"
    
    # and validates required fields are present (Pydantic does this automatically on load)
    for attack_id, record in kb.records.items():
        assert record.attack_id == attack_id
        assert isinstance(record.family, AttackFamily)
        assert record.name
        assert record.description
        assert record.threat_level
        
    print(f"Successfully loaded {len(kb.records)} records.")
