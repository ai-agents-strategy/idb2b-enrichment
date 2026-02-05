from typing import Dict, Any, List, Optional
from dataclasses import dataclass
from enum import Enum

class ScoringCriteria(str, Enum):
    EMAIL_VALIDITY = "email_validity"
    COMPANY_SIZE = "company_size"
    INDUSTRY = "industry"
    TITLE_SENIORITY = "title_seniority"
    DELIVERABILITY = "deliverability"
    COMPANY_REVENUE = "company_revenue"
    TECHNOLOGY_STACK = "technology_stack"

@dataclass
class ScoringRule:
    """
    Individual scoring rule
    """
    criteria: ScoringCriteria
    weight: float
    conditions: Dict[str, Any]
    points: float

    def evaluate(self, data: Dict[str, Any]) -> float:
        """Evaluate rule against lead data"""
        if not self._meets_conditions(data):
            return 0.0
        return self.points * self.weight

    def _meets_conditions(self, data: Dict[str, Any]) -> bool:
        """Check if data meets rule conditions"""
        for field, condition in self.conditions.items():
            value = data.get(field)

            if isinstance(condition, dict):
                if "in" in condition:
                    if value not in condition["in"]:
                        return False
                elif "gte" in condition:
                    if not value or value < condition["gte"]:
                        return False
                elif "lte" in condition:
                    if not value or value > condition["lte"]:
                        return False
                elif "equals" in condition:
                    if value != condition["equals"]:
                        return False
            else:
                if value != condition:
                    return False

        return True

class LeadScorer:
    """
    Lead scoring engine with configurable rules
    """

    def __init__(self):
        self.rules = self._get_default_rules()

    def _get_default_rules(self) -> List[ScoringRule]:
        """Get default scoring rules"""
        return [
            # Email validity
            ScoringRule(
                criteria=ScoringCriteria.EMAIL_VALIDITY,
                weight=1.0,
                conditions={"email_valid": True},
                points=0.3
            ),

            # Company size
            ScoringRule(
                criteria=ScoringCriteria.COMPANY_SIZE,
                weight=1.0,
                conditions={"company_size": {"in": ["1000-5000", "5000+"]}},
                points=0.25
            ),
            ScoringRule(
                criteria=ScoringCriteria.COMPANY_SIZE,
                weight=1.0,
                conditions={"company_size": {"in": ["100-1000"]}},
                points=0.15
            ),

            # Industry
            ScoringRule(
                criteria=ScoringCriteria.INDUSTRY,
                weight=1.0,
                conditions={"industry": {"in": ["Technology", "Software", "SaaS"]}},
                points=0.2
            ),
            ScoringRule(
                criteria=ScoringCriteria.INDUSTRY,
                weight=1.0,
                conditions={"industry": {"in": ["Finance", "Healthcare"]}},
                points=0.15
            ),

            # Title seniority
            ScoringRule(
                criteria=ScoringCriteria.TITLE_SENIORITY,
                weight=1.0,
                conditions={"title_level": {"in": ["C-Level", "VP", "Director"]}},
                points=0.25
            ),
            ScoringRule(
                criteria=ScoringCriteria.TITLE_SENIORITY,
                weight=1.0,
                conditions={"title_level": {"in": ["Manager", "Senior"]}},
                points=0.15
            ),

            # Email deliverability
            ScoringRule(
                criteria=ScoringCriteria.DELIVERABILITY,
                weight=1.0,
                conditions={"deliverability_score": {"gte": 0.8}},
                points=0.1
            ),
            ScoringRule(
                criteria=ScoringCriteria.DELIVERABILITY,
                weight=1.0,
                conditions={"deliverability_score": {"gte": 0.6}},
                points=0.05
            ),
        ]

    def calculate_score(self, enriched_data: Dict[str, Any]) -> float:
        """Calculate lead score"""
        total_score = 0.0

        # Preprocess data to extract derived fields
        processed_data = self._preprocess_data(enriched_data)

        # Apply all rules
        for rule in self.rules:
            rule_score = rule.evaluate(processed_data)
            total_score += rule_score

        # Ensure score is between 0 and 1
        return min(max(total_score, 0.0), 1.0)

    def _preprocess_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Preprocess data to extract derived fields"""
        processed = data.copy()

        # Extract title level
        title = data.get("title", "").lower()
        if any(keyword in title for keyword in ["ceo", "cto", "cmo", "cfo", "chief"]):
            processed["title_level"] = "C-Level"
        elif any(keyword in title for keyword in ["vp", "vice president"]):
            processed["title_level"] = "VP"
        elif "director" in title:
            processed["title_level"] = "Director"
        elif "manager" in title:
            processed["title_level"] = "Manager"
        elif "senior" in title:
            processed["title_level"] = "Senior"
        else:
            processed["title_level"] = "Individual Contributor"

        return processed

    def get_score_breakdown(self, enriched_data: Dict[str, Any]) -> Dict[str, float]:
        """Get detailed score breakdown"""
        breakdown = {}
        processed_data = self._preprocess_data(enriched_data)

        for rule in self.rules:
            rule_score = rule.evaluate(processed_data)
            criterion_key = f"{rule.criteria.value}_{rule.points}"
            breakdown[criterion_key] = rule_score

        return breakdown

    def add_rule(self, rule: ScoringRule):
        """Add custom scoring rule"""
        self.rules.append(rule)

    def remove_rule(self, criteria: ScoringCriteria, points: float):
        """Remove scoring rule"""
        self.rules = [
            rule for rule in self.rules
            if not (rule.criteria == criteria and rule.points == points)
        ]