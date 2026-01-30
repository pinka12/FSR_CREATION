"""
Date utility functions for vehicle age calculations.
"""
from datetime import datetime
from typing import Optional
import logging


logger = logging.getLogger("insurance_claim_processor")


def parse_date_string(date_str: str) -> Optional[datetime]:
    """
    Parse date string in various formats.

    Supported formats:
    - YYYY-MM-DD
    - DD-MM-YYYY
    - DD/MM/YYYY
    - YYYY/MM/DD

    Args:
        date_str: Date string to parse

    Returns:
        datetime object or None if parsing fails
    """
    if not date_str or date_str.upper() == "NA":
        return None

    date_formats = [
        "%Y-%m-%d",      # YYYY-MM-DD
        "%d-%m-%Y",      # DD-MM-YYYY
        "%d/%m/%Y",      # DD/MM/YYYY
        "%Y/%m/%d",      # YYYY/MM/DD
        "%d.%m.%Y",      # DD.MM.YYYY
    ]

    for date_format in date_formats:
        try:
            return datetime.strptime(date_str.strip(), date_format)
        except ValueError:
            continue

    logger.warning(f"Could not parse date string: '{date_str}'")
    return None


def calculate_months_between(start_date: datetime, end_date: datetime) -> int:
    """
    Calculate the number of months between two dates.

    Args:
        start_date: Starting date
        end_date: Ending date

    Returns:
        Number of months between dates (non-negative)
    """
    months_diff = (end_date.year - start_date.year) * 12 + (end_date.month - start_date.month)

    # Adjust if end day is before start day in the month
    if end_date.day < start_date.day:
        months_diff -= 1

    # Ensure non-negative
    return max(0, months_diff)


def calculate_vehicle_age_in_months(
    registration_date_str: str,
    accident_date_str: Optional[str] = None
) -> Optional[int]:
    """
    Calculate vehicle age in months from registration date to accident date.

    If accident date is not provided or invalid, falls back to current date.
    This ensures accurate depreciation calculation based on vehicle age at time of accident.

    Args:
        registration_date_str: Registration date in format "YYYY-MM-DD", "DD-MM-YYYY", etc.
        accident_date_str: Accident date (optional). If None, uses current date as fallback.

    Returns:
        Age in months, or None if registration date is invalid/NA
    """
    if not registration_date_str or registration_date_str.upper() == "NA":
        logger.debug(f"Registration date is NA or empty: {registration_date_str}")
        return None

    # Parse registration date
    reg_date = parse_date_string(registration_date_str)
    if not reg_date:
        logger.warning(f"Invalid registration date format: '{registration_date_str}'")
        return None

    # Parse accident date or use current date as fallback
    reference_date = None
    if accident_date_str and accident_date_str.upper() != "NA":
        reference_date = parse_date_string(accident_date_str)
        if reference_date:
            logger.info(f"Using accident date as reference: {accident_date_str}")
        else:
            logger.warning(f"Invalid accident date '{accident_date_str}', falling back to current date")

    # Fallback to current date if accident date not available
    if not reference_date:
        reference_date = datetime.now()
        logger.info(f"No valid accident date provided, using current date as reference")

    # Validate that registration date is not after reference date
    if reg_date > reference_date:
        logger.warning(
            f"Registration date ({registration_date_str}) is after reference date "
            f"({reference_date.strftime('%Y-%m-%d')}). Setting age to 0."
        )
        return 0

    # Calculate age in months
    months_diff = calculate_months_between(reg_date, reference_date)

    logger.info(
        f"Vehicle age calculation: Registration={registration_date_str}, "
        f"Reference={reference_date.strftime('%Y-%m-%d')}, Age={months_diff} months"
    )

    return months_diff
