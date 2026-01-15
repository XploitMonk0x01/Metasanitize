"""
Privacy analyzer for metadata risk assessment.
"""

from typing import List, Dict
from ..core.models import (
    MetadataRecord,
    MetadataField,
    PrivacyRisk,
    PrivacyRiskLevel,
    MetadataCategory,
    MetadataDiff,
)


class PrivacyAnalyzer:
    """
    Analyzes metadata for privacy risks and generates recommendations.
    """
    
    # Risk weights for different categories
    CATEGORY_WEIGHTS = {
        MetadataCategory.LOCATION: 1.0,      # Highest risk
        MetadataCategory.IDENTITY: 1.0,
        MetadataCategory.DEVICE: 0.85,
        MetadataCategory.THUMBNAIL: 0.80,
        MetadataCategory.SOFTWARE: 0.70,
        MetadataCategory.HISTORY: 0.75,
        MetadataCategory.TEMPORAL: 0.50,
        MetadataCategory.CONTENT: 0.40,
        MetadataCategory.TECHNICAL: 0.20,
        MetadataCategory.CUSTOM: 0.60,
    }
    
    def analyze(self, record: MetadataRecord) -> PrivacyRisk:
        """
        Perform comprehensive privacy risk analysis.
        
        Args:
            record: MetadataRecord to analyze
            
        Returns:
            PrivacyRisk assessment with score, level, and recommendations
        """
        risk = PrivacyRisk(score=0, level=PrivacyRiskLevel.NONE)
        
        if not record.fields:
            return risk
        
        # Calculate weighted risk score
        total_weighted_score = 0
        total_weight = 0
        
        for field in record.fields:
            weight = self.CATEGORY_WEIGHTS.get(field.category, 0.5)
            total_weighted_score += field.risk_score * weight
            total_weight += weight
        
        if total_weight > 0:
            risk.score = int(total_weighted_score / total_weight)
        
        # Determine risk level
        if risk.score >= 80:
            risk.level = PrivacyRiskLevel.CRITICAL
        elif risk.score >= 60:
            risk.level = PrivacyRiskLevel.HIGH
        elif risk.score >= 40:
            risk.level = PrivacyRiskLevel.MEDIUM
        elif risk.score >= 20:
            risk.level = PrivacyRiskLevel.LOW
        else:
            risk.level = PrivacyRiskLevel.NONE
        
        # Identify specific risks
        risk.critical_fields = [
            f.key for f in record.fields 
            if f.risk_level == PrivacyRiskLevel.CRITICAL
        ]
        
        risk.high_fields = [
            f.key for f in record.fields 
            if f.risk_level == PrivacyRiskLevel.HIGH
        ]
        
        # Check for specific privacy concerns
        location_fields = record.get_fields_by_category(MetadataCategory.LOCATION)
        if location_fields:
            risk.location_exposed = True
            risk.recommendations.append(
                "⚠️ Location data detected: Remove GPS coordinates before sharing"
            )
        
        identity_fields = record.get_fields_by_category(MetadataCategory.IDENTITY)
        if identity_fields:
            risk.identity_exposed = True
            risk.recommendations.append(
                "⚠️ Identity information detected: Remove author/creator names"
            )
        
        device_fields = record.get_fields_by_category(MetadataCategory.DEVICE)
        if device_fields:
            risk.device_fingerprint = True
            risk.recommendations.append(
                "⚠️ Device fingerprint detected: Remove camera/device model information"
            )
        
        if record.has_thumbnail:
            risk.recommendations.append(
                "⚠️ Embedded thumbnail detected: May contain original unedited image data"
            )
        
        # Check for PII
        pii_indicators = ['name', 'author', 'creator', 'owner', 'user', 'email', 'phone']
        for field in record.fields:
            if any(indicator in field.key.lower() for indicator in pii_indicators):
                risk.pii_detected = True
                break
        
        if risk.pii_detected:
            risk.recommendations.append(
                "⚠️ Personally Identifiable Information (PII) detected"
            )
        
        # General recommendations based on risk level
        if risk.level == PrivacyRiskLevel.CRITICAL:
            risk.recommendations.append(
                "🔴 CRITICAL: This file contains highly sensitive metadata. "
                "Clean before sharing to prevent privacy leaks."
            )
        elif risk.level == PrivacyRiskLevel.HIGH:
            risk.recommendations.append(
                "🟠 HIGH RISK: Consider cleaning metadata before public sharing."
            )
        elif risk.level == PrivacyRiskLevel.MEDIUM:
            risk.recommendations.append(
                "🟡 MODERATE RISK: Review and clean sensitive fields if needed."
            )
        else:
            risk.recommendations.append(
                "🟢 LOW RISK: Minimal privacy-sensitive metadata detected."
            )
        
        return risk
    
    def compare(self, before: MetadataRecord, after: MetadataRecord) -> MetadataDiff:
        """
        Generate a diff between two metadata records.
        
        Args:
            before: Original metadata record
            after: Modified metadata record
            
        Returns:
            MetadataDiff showing changes
        """
        diff = MetadataDiff(
            file_path=before.file_path,
            risk_reduction=before.overall_risk_score - after.overall_risk_score,
        )
        
        # Create field lookup maps
        before_map = {f.key: f for f in before.fields}
        after_map = {f.key: f for f in after.fields}
        
        # Find removed fields
        for key in before_map:
            if key not in after_map:
                diff.removed_fields.append(before_map[key])
        
        # Find added fields
        for key in after_map:
            if key not in before_map:
                diff.added_fields.append(after_map[key])
        
        # Find modified fields
        for key in before_map:
            if key in after_map:
                old_field = before_map[key]
                new_field = after_map[key]
                if old_field.value != new_field.value:
                    diff.modified_fields.append((old_field, new_field))
        
        return diff
    
    def generate_report(self, record: MetadataRecord, risk: PrivacyRisk) -> str:
        """
        Generate a human-readable privacy report.
        
        Args:
            record: MetadataRecord
            risk: PrivacyRisk assessment
            
        Returns:
            Formatted report string
        """
        lines = []
        lines.append("=" * 70)
        lines.append("PRIVACY ANALYSIS REPORT")
        lines.append("=" * 70)
        lines.append(f"\nFile: {record.file_path}")
        lines.append(f"Type: {record.file_type}")
        lines.append(f"Size: {record.file_size:,} bytes")
        lines.append(f"\nRisk Score: {risk.score}/100 [{risk.level.upper()}]")
        lines.append("\n" + "=" * 70)
        
        # Risk summary
        lines.append("\nRISK SUMMARY:")
        lines.append(f"  • Location Exposed: {'Yes ⚠️' if risk.location_exposed else 'No ✓'}")
        lines.append(f"  • Identity Exposed: {'Yes ⚠️' if risk.identity_exposed else 'No ✓'}")
        lines.append(f"  • Device Fingerprint: {'Yes ⚠️' if risk.device_fingerprint else 'No ✓'}")
        lines.append(f"  • PII Detected: {'Yes ⚠️' if risk.pii_detected else 'No ✓'}")
        lines.append(f"  • Thumbnails: {record.thumbnail_count}")
        
        # Critical fields
        if risk.critical_fields:
            lines.append(f"\nCRITICAL FIELDS ({len(risk.critical_fields)}):")
            for field in risk.critical_fields[:10]:  # Limit to 10
                lines.append(f"  • {field}")
            if len(risk.critical_fields) > 10:
                lines.append(f"  ... and {len(risk.critical_fields) - 10} more")
        
        # High risk fields
        if risk.high_fields:
            lines.append(f"\nHIGH-RISK FIELDS ({len(risk.high_fields)}):")
            for field in risk.high_fields[:10]:
                lines.append(f"  • {field}")
            if len(risk.high_fields) > 10:
                lines.append(f"  ... and {len(risk.high_fields) - 10} more")
        
        # Recommendations
        if risk.recommendations:
            lines.append("\nRECOMMENDATIONS:")
            for rec in risk.recommendations:
                lines.append(f"  {rec}")
        
        lines.append("\n" + "=" * 70)
        lines.append(f"Total Metadata Fields: {len(record.fields)}")
        lines.append(f"Sensitive Fields: {len(record.get_sensitive_fields())}")
        lines.append("=" * 70)
        
        return "\n".join(lines)
    
    def generate_diff_report(self, diff: MetadataDiff) -> str:
        """
        Generate a human-readable diff report.
        
        Args:
            diff: MetadataDiff to format
            
        Returns:
            Formatted diff report
        """
        lines = []
        lines.append("=" * 70)
        lines.append("METADATA CHANGE REPORT")
        lines.append("=" * 70)
        lines.append(f"\nFile: {diff.file_path}")
        lines.append(f"Risk Reduction: {diff.risk_reduction} points")
        
        if diff.removed_fields:
            lines.append(f"\nREMOVED FIELDS ({len(diff.removed_fields)}):")
            for field in diff.removed_fields:
                lines.append(f"  - {field.key}: {field.value}")
        
        if diff.modified_fields:
            lines.append(f"\nMODIFIED FIELDS ({len(diff.modified_fields)}):")
            for old, new in diff.modified_fields:
                lines.append(f"  ~ {old.key}:")
                lines.append(f"      Before: {old.value}")
                lines.append(f"      After:  {new.value}")
        
        if diff.added_fields:
            lines.append(f"\nADDED FIELDS ({len(diff.added_fields)}):")
            for field in diff.added_fields:
                lines.append(f"  + {field.key}: {field.value}")
        
        lines.append("\n" + "=" * 70)
        
        return "\n".join(lines)
