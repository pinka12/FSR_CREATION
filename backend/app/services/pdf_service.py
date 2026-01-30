import os
from typing import Dict, List


def generate_pdf_from_images(grouped_images: Dict[str, List[str]], output_path: str) -> str:
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.pdfgen import canvas
        from reportlab.lib.units import cm
    except Exception as exc:
        raise RuntimeError("reportlab is required for PDF generation") from exc

    page_width, page_height = A4
    c = canvas.Canvas(output_path, pagesize=A4)

    margin = 1.5 * cm
    grid_gap = 0.5 * cm
    cell_width = (page_width - (2 * margin) - grid_gap) / 2
    cell_height = (page_height - (2 * margin) - grid_gap - (2 * cm)) / 2

    for category, images in grouped_images.items():
        if not images:
            continue

        # Title
        c.setFont("Helvetica-Bold", 14)
        c.drawString(margin, page_height - margin, category)

        # 2x2 grid per page
        row = 0
        col = 0
        y_start = page_height - margin - (1.2 * cm)

        for idx, img_path in enumerate(images):
            x = margin + col * (cell_width + grid_gap)
            y = y_start - row * (cell_height + grid_gap) - cell_height

            try:
                c.drawImage(img_path, x, y, width=cell_width, height=cell_height, preserveAspectRatio=True, anchor='c')
            except Exception:
                pass

            col += 1
            if col > 1:
                col = 0
                row += 1

            if row > 1 and (idx + 1) < len(images):
                c.showPage()
                c.setFont("Helvetica-Bold", 14)
                c.drawString(margin, page_height - margin, category)
                row = 0
                col = 0

        c.showPage()

    c.save()
    return output_path