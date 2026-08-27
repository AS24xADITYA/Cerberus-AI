import os
import yaml
from pydantic import BaseModel
from typing import List, Dict, Optional, Any
from .taxonomy import AttackFamily

class AttackEvolutionEntry(BaseModel):
    timestamp: str
    detection_rate: float
    note: str

class AttackRecord(BaseModel):
    attack_id: str
    family: AttackFamily
    name: str
    description: str
    threat_level: str
    behavioral_characteristics: List[str]
    required_signals: List[str]
    why_rules_miss_it: str
    targeted_defensive_weakness: str
    detection_rate: float
    false_negative_rate: float
    variants_generated_count: int
    evolution_history: List[AttackEvolutionEntry] = []
    recommended_defensive_response: str

class KnowledgeBase:
    def __init__(self, data_dir: str = None):
        if data_dir is None:
            # Default to the 'attacks' directory relative to this file
            self.data_dir = os.path.join(os.path.dirname(__file__), 'attacks')
        else:
            self.data_dir = data_dir
        self.records: Dict[str, AttackRecord] = {}
        self.load_all()

    def load_all(self):
        """Loads all attack records from the YAML files."""
        self.records.clear()
        if not os.path.exists(self.data_dir):
            return
            
        for filename in os.listdir(self.data_dir):
            if filename.endswith(".yaml") or filename.endswith(".yml"):
                filepath = os.path.join(self.data_dir, filename)
                with open(filepath, 'r', encoding='utf-8') as f:
                    data = yaml.safe_load(f)
                    if data:
                        record = AttackRecord(**data)
                        self.records[record.attack_id] = record

    def get(self, attack_id: str) -> Optional[AttackRecord]:
        """Gets a single attack record by ID."""
        return self.records.get(attack_id)

    def update_stats(self, attack_id: str, detection_rate: float, false_negative_rate: float):
        """Updates the statistics of an attack record."""
        record = self.get(attack_id)
        if record:
            record.detection_rate = detection_rate
            record.false_negative_rate = false_negative_rate
            self._save(record)

    def append_evolution(self, attack_id: str, entry: Dict[str, Any]):
        """Appends an evolution entry to an attack record."""
        record = self.get(attack_id)
        if record:
            evo_entry = AttackEvolutionEntry(**entry)
            record.evolution_history.append(evo_entry)
            self._save(record)
            
    def increment_variants(self, attack_id: str, count: int):
        record = self.get(attack_id)
        if record:
            record.variants_generated_count += count
            self._save(record)

    def _save(self, record: AttackRecord):
        """Saves a record back to its YAML file."""
        # Find the filename
        filename = f"{record.family.value}.yaml"
        filepath = os.path.join(self.data_dir, filename)
        
        # We need to save it as a dictionary
        data = record.model_dump()
        
        with open(filepath, 'w', encoding='utf-8') as f:
            yaml.dump(data, f, sort_keys=False, default_flow_style=False)

# Global instance for easy access
_kb_instance = None

def get_kb(data_dir: str = None) -> KnowledgeBase:
    global _kb_instance
    if _kb_instance is None:
        _kb_instance = KnowledgeBase(data_dir)
    return _kb_instance
