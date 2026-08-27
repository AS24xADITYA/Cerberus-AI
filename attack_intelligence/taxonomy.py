from enum import Enum

class AttackFamily(str, Enum):
    """
    Canonical taxonomy of fraud attack families.
    """
    ACCOUNT_TAKEOVER = "account_takeover"
    SYNTHETIC_IDENTITY = "synthetic_identity"
    BEHAVIORAL_MIMICRY = "behavioral_mimicry"
    SOCIAL_ENGINEERING_ASSISTED = "social_engineering_assisted"
    VELOCITY_BURST = "velocity_burst"
    MULE_LAUNDERING = "mule_laundering"
    COORDINATED_MULTI_ACCOUNT = "coordinated_multi_account"
    ADVERSARIAL_EVASION = "adversarial_evasion"
    HYBRID = "hybrid"
