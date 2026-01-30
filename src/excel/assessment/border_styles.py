"""
Shared Excel styling constants for Assessment sheet.
"""
from openpyxl.styles import Border, Side, Font


# Define standard border style
thin_side = Side(style='thin', color='000000')
STANDARD_BORDER = Border(
    left=thin_side,
    right=thin_side,
    top=thin_side,
    bottom=thin_side
)

# Define standard fonts
BOLD_FONT = Font(bold=True)
NORMAL_FONT = Font(bold=False)
