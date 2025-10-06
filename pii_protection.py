import logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
from presidio_analyzer import AnalyzerEngine
from presidio_anonymizer import AnonymizerEngine
from presidio_anonymizer.entities import OperatorConfig
from typing import Dict, List, Any, Tuple
import uuid
import re

class PIIProtector:
    def __init__(self, entities: List[str]):
        self.analyzer = AnalyzerEngine()
        self.anonymizer = AnonymizerEngine()
        self.entities = entities
        self.mapping_store = {}
    
    def mask_pii(self, text: str) -> Tuple[str, Dict[str, str]]:
        """Mask PII in text and return mapping for reversal"""
        try:
            # Analyze text for PII
            results = self.analyzer.analyze(
                text=text,
                entities=self.entities,
                language='en'
            )
            
            # Create anonymization config with custom placeholders
            operators = {}
            local_mapping = {}
            
            for result in results:
                entity_type = result.entity_type
                original_value = text[result.start:result.end]
                
                # Generate unique placeholder
                placeholder = f"<{entity_type}_{uuid.uuid4().hex[:8]}>"
                
                # Store mapping
                local_mapping[placeholder] = original_value
                self.mapping_store[placeholder] = original_value
                
                # Configure operator
                operators[entity_type] = OperatorConfig(
                    "replace", 
                    {"new_value": placeholder}
                )
            
            # Anonymize text
            anonymized_result = self.anonymizer.anonymize(
                text=text,
                analyzer_results=results,
                operators=operators
            )
            
            return anonymized_result.text, local_mapping
            
        except Exception as e:
            logger.error(f"PII masking failed: {e}")
            return text, {}
    
    def unmask_pii(self, masked_text: str, mapping: Dict[str, str]) -> str:
        """Restore original PII values"""
        try:
            unmasked_text = masked_text
            for placeholder, original_value in mapping.items():
                unmasked_text = unmasked_text.replace(placeholder, original_value)
            return unmasked_text
        except Exception as e:
            logger.error(f"PII unmasking failed: {e}")
            return masked_text
    
    def is_safe_to_unmask(self, field_name: str, blocked_fields: List[str]) -> bool:
        """Check if field is safe to unmask in response"""
        return field_name.lower() not in [f.lower() for f in blocked_fields]
