"""
Test script for depreciation calculation with accident date.

This script tests the updated date_utils module to ensure:
1. Accident date is correctly used for vehicle age calculation
2. Fallback to current date works when accident date is missing
3. Various date formats are properly parsed
4. Correct depreciation rates are applied based on vehicle age
"""

import sys
from datetime import datetime

# Add src to path
sys.path.insert(0, 'src')

from excel.assessment.date_utils import (
    calculate_vehicle_age_in_months,
    parse_date_string,
    calculate_months_between
)
from excel.assessment.depreciation_calculator import DepreciationCalculator


def test_parse_date_string():
    """Test date parsing with various formats."""
    print("\n" + "="*60)
    print("TEST 1: Date String Parsing")
    print("="*60)

    test_cases = [
        ("2020-01-15", "YYYY-MM-DD format"),
        ("15-01-2020", "DD-MM-YYYY format"),
        ("15/01/2020", "DD/MM/YYYY format"),
        ("2020/01/15", "YYYY/MM/DD format"),
        ("15.01.2020", "DD.MM.YYYY format"),
        ("NA", "NA value"),
        ("", "Empty string"),
        ("invalid-date", "Invalid format"),
    ]

    for date_str, description in test_cases:
        result = parse_date_string(date_str)
        print(f"  {description}: '{date_str}' -> {result}")


def test_calculate_months_between():
    """Test month calculation between two dates."""
    print("\n" + "="*60)
    print("TEST 2: Months Between Dates")
    print("="*60)

    test_cases = [
        (datetime(2020, 1, 1), datetime(2020, 12, 31), "Same year"),
        (datetime(2020, 1, 15), datetime(2022, 1, 15), "Exactly 2 years"),
        (datetime(2020, 1, 20), datetime(2022, 1, 10), "2 years, day adjustment"),
        (datetime(2020, 6, 1), datetime(2021, 6, 1), "Exactly 1 year"),
    ]

    for start, end, description in test_cases:
        months = calculate_months_between(start, end)
        print(f"  {description}: {start.date()} to {end.date()} = {months} months")


def test_vehicle_age_with_accident_date():
    """Test vehicle age calculation using accident date."""
    print("\n" + "="*60)
    print("TEST 3: Vehicle Age with Accident Date")
    print("="*60)

    test_cases = [
        # (registration, accident, expected_months, description)
        ("2020-01-15", "2020-07-20", 6, "6 months old at accident"),
        ("2020-01-15", "2021-01-20", 12, "1 year old at accident"),
        ("2018-03-10", "2020-05-15", 26, "2+ years old at accident"),
        ("2015-06-01", "2020-08-01", 62, "5+ years old at accident"),
        ("2010-01-01", "2020-01-01", 120, "10 years old at accident"),
    ]

    for reg_date, acc_date, expected, description in test_cases:
        age = calculate_vehicle_age_in_months(reg_date, acc_date)
        status = "[PASS]" if age == expected else "[FAIL]"
        print(f"  {status} {description}")
        print(f"     Registration: {reg_date}, Accident: {acc_date}")
        print(f"     Expected: {expected} months, Got: {age} months")


def test_vehicle_age_without_accident_date():
    """Test vehicle age fallback to current date."""
    print("\n" + "="*60)
    print("TEST 4: Vehicle Age without Accident Date (Fallback)")
    print("="*60)

    # Use a recent registration date to test fallback to current date
    reg_date = "2024-01-15"
    age_no_accident = calculate_vehicle_age_in_months(reg_date, None)
    age_na_accident = calculate_vehicle_age_in_months(reg_date, "NA")

    print(f"  Registration: {reg_date}")
    print(f"  No accident date: {age_no_accident} months (uses current date)")
    print(f"  Accident date = 'NA': {age_na_accident} months (uses current date)")


def test_depreciation_rates_with_age():
    """Test that correct depreciation rates are applied for different ages."""
    print("\n" + "="*60)
    print("TEST 5: Depreciation Rates Based on Vehicle Age")
    print("="*60)

    test_cases = [
        # (registration, accident, expected_age, expected_metal_dep, description)
        ("2024-08-01", "2025-01-15", 5, 0, "0-6 months: 0% depreciation"),
        ("2024-05-01", "2025-01-15", 8, 5, "6-12 months: 5% depreciation"),
        ("2023-03-01", "2025-01-15", 22, 10, "12-24 months: 10% depreciation"),
        ("2022-05-01", "2025-01-15", 32, 15, "24-36 months: 15% depreciation"),
        ("2021-03-01", "2025-01-15", 46, 25, "36-48 months: 25% depreciation"),
        ("2020-03-01", "2025-01-15", 58, 35, "48-60 months: 35% depreciation"),
        ("2018-01-01", "2025-01-15", 84, 40, "60-120 months: 40% depreciation"),
        ("2010-01-01", "2025-01-15", 180, 50, "120+ months: 50% depreciation"),
    ]

    for reg_date, acc_date, expected_age, expected_dep, description in test_cases:
        age = calculate_vehicle_age_in_months(reg_date, acc_date)
        dep_rate = DepreciationCalculator.get_depreciation_rate("metal", age)

        age_match = age == expected_age
        dep_match = dep_rate == expected_dep
        status = "[PASS]" if (age_match and dep_match) else "[FAIL]"

        print(f"  {status} {description}")
        print(f"     Registration: {reg_date}, Accident: {acc_date}")
        print(f"     Age: {age} months (expected: {expected_age}), Depreciation: {dep_rate}% (expected: {expected_dep}%)")


def test_static_material_depreciation():
    """Test static depreciation rates for non-metal materials."""
    print("\n" + "="*60)
    print("TEST 6: Static Material Depreciation Rates")
    print("="*60)

    materials = [
        ("rubber", 50),
        ("paint", 12),
        ("glass", 0),
        ("other", 0),
    ]

    for material, expected_rate in materials:
        rate = DepreciationCalculator.get_depreciation_rate(material)
        status = "[PASS]" if rate == expected_rate else "[FAIL]"
        print(f"  {status} {material.capitalize()}: {rate}% (expected: {expected_rate}%)")


def test_edge_cases():
    """Test edge cases and error handling."""
    print("\n" + "="*60)
    print("TEST 7: Edge Cases and Error Handling")
    print("="*60)

    # Registration date after accident date
    age = calculate_vehicle_age_in_months("2025-01-01", "2024-01-01")
    print(f"  Registration after accident: {age} months (should be 0)")

    # Invalid registration date
    age = calculate_vehicle_age_in_months("invalid", "2024-01-01")
    print(f"  Invalid registration date: {age} (should be None)")

    # NA registration date
    age = calculate_vehicle_age_in_months("NA", "2024-01-01")
    print(f"  NA registration date: {age} (should be None)")

    # Empty strings
    age = calculate_vehicle_age_in_months("", "2024-01-01")
    print(f"  Empty registration date: {age} (should be None)")


def main():
    """Run all tests."""
    print("\n" + "="*60)
    print("DEPRECIATION CALCULATION - DATE TESTING")
    print("="*60)

    test_parse_date_string()
    test_calculate_months_between()
    test_vehicle_age_with_accident_date()
    test_vehicle_age_without_accident_date()
    test_depreciation_rates_with_age()
    test_static_material_depreciation()
    test_edge_cases()

    print("\n" + "="*60)
    print("ALL TESTS COMPLETED")
    print("="*60)
    print("\nReview the results above to verify correct behavior.")
    print("Look for [PASS] marks to confirm expected behavior.")


if __name__ == "__main__":
    main()
