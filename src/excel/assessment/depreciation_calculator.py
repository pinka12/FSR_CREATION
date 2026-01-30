"""
Material-based depreciation calculator for spare parts assessment.
"""
import logging


logger = logging.getLogger("insurance_claim_processor")


class DepreciationCalculator:
    """Calculate depreciation rate based on material type and vehicle age."""
    
    # Depreciation rates by material type (as percentage)
    MATERIAL_DEP_RATES = {
        "rubber": 50,      # 50% depreciation for rubber parts
        "paint": 12,       # 12% depreciation for paint
        "glass": 0,       # 0% depreciation for glass
        "metal": None,     # Age-based calculation (see _get_metal_depreciation)
        "other": 0         # No depreciation for other materials
    }
    
    @classmethod
    def get_depreciation_rate(cls, part_material: str, vehicle_age: int = 0) -> float:
        """
        Get depreciation rate for a given material type.
        
        Args:
            part_material: Material type (rubber, paint, glass, metal, other)
            vehicle_age: Vehicle age in months (used for metal depreciation)
            
        Returns:
            Depreciation rate as percentage (0-100)
        """
        if not part_material:
            logger.debug("No material specified, using 0% depreciation")
            return 0
        
        material = part_material.lower().strip()
        
        # Special handling for metal based on vehicle age
        if material == "metal":
            rate = cls._get_metal_depreciation(vehicle_age)
            logger.debug(f"Metal depreciation for {vehicle_age} month vehicle: {rate}%")
            return rate
        
        # Get rate from mapping, default to 0 if not found
        rate = cls.MATERIAL_DEP_RATES.get(material, 0)
        if rate is None:
            rate = 0
        
        logger.debug(f"Depreciation for {material}: {rate}%")
        return rate
    
    @classmethod
    def _get_metal_depreciation(cls, vehicle_age: int) -> float:
        """
        Calculate metal depreciation based on vehicle age.
        
        Age-based depreciation rates for metal parts:
        - 0-6 months: 0%
        - 6-12 months: 5%
        - 12-24 months: 10%
        - 24-36 months: 15% 
        - 36-48 months: 25%
        - 48-60 months: 35%
        - 60-120 months: 40%
        - 120+ months: 50%
        
        Args:
            vehicle_age: Vehicle age in months
            
        Returns:
            Depreciation rate as percentage
        """
        if vehicle_age < 6:
            return 0
        elif vehicle_age < 12:
            return 5
        elif vehicle_age < 24:
            return 10
        elif vehicle_age < 36:
            return 15
        elif vehicle_age < 48:
            return 25
        elif vehicle_age < 60:
            return 35
        elif vehicle_age < 120:
            return 40
        else:
            return 50
