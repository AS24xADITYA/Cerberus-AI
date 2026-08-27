import pandas as pd
from typing import List, Dict, Any

def find_weak_families(evaluation_result: Dict[str, Any], top_k: int = 2) -> List[str]:
    """
    Identifies the attack families with the highest attack success rate 
    (i.e., where the blue team model is weakest).
    """
    per_family = evaluation_result.get('per_family', {})
    
    # Filter out families with no data
    valid_families = {k: v for k, v in per_family.items() if v['total'] > 0}
    
    # Sort by attack_success_rate descending
    sorted_families = sorted(
        valid_families.items(), 
        key=lambda item: item[1]['attack_success_rate'], 
        reverse=True
    )
    
    # Extract just the family names
    weak_families = [item[0] for item in sorted_families[:top_k]]
    
    return weak_families
