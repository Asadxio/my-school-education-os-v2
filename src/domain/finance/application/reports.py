from io import BytesIO
from typing import List, Dict, Any, Optional
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

def generate_invoice_pdf(invoice) -> BytesIO:
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, rightMargin=36, leftMargin=36, topMargin=36, bottomMargin=36)
    story = []
    
    styles = getSampleStyleSheet()
    
    # Custom styles
    title_style = ParagraphStyle(
        'InvoiceTitle',
        parent=styles['Heading1'],
        fontSize=24,
        leading=28,
        textColor=colors.HexColor('#4F46E5') # Indigo
    )
    normal_style = styles['Normal']
    
    # Header Section
    story.append(Paragraph("INVOICE", title_style))
    story.append(Spacer(1, 12))
    
    # Invoice Metadata and Debtor info side-by-side
    meta_data = [
        [Paragraph(f"<b>Invoice #:</b> {invoice.invoice_number}", normal_style), 
         Paragraph(f"<b>Debtor:</b> {invoice.debtor_id} ({invoice.debtor_type})", normal_style)],
        [Paragraph(f"<b>Date:</b> {invoice.invoice_date}", normal_style), 
         Paragraph(f"<b>Due Date:</b> {invoice.due_date}", normal_style)],
        [Paragraph(f"<b>Status:</b> {invoice.status.value}", normal_style), ""]
    ]
    meta_table = Table(meta_data, colWidths=[270, 270])
    meta_table.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(meta_table)
    story.append(Spacer(1, 20))
    
    # Line Items Table
    table_data = [["Description", "Qty", "Unit Price", "Total"]]
    for item in invoice.line_items:
        table_data.append([
            item.description,
            str(item.quantity),
            f"${float(item.unit_amount):.2f}",
            f"${float(item.line_total):.2f}"
        ])
        
    line_table = Table(table_data, colWidths=[280, 50, 100, 110])
    line_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#F3F4F6')),
        ('TEXTCOLOR', (0,0), (-1,0), colors.HexColor('#1F2937')),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('FONTSIZE', (0,0), (-1,0), 10),
        ('ALIGN', (1,0), (-1,-1), 'RIGHT'),
        ('ALIGN', (0,0), (0,-1), 'LEFT'),
        ('BOTTOMPADDING', (0,0), (-1,-1), 8),
        ('TOPPADDING', (0,0), (-1,-1), 8),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#E5E7EB')),
    ]))
    story.append(line_table)
    story.append(Spacer(1, 20))
    
    # Totals Table
    totals_data = [
        ["Subtotal:", f"${float(invoice.subtotal or 0):.2f}"],
        ["Discount:", f"${float(invoice.discount_amount or 0):.2f}"],
        ["Tax:", f"${float(invoice.tax_amount or 0):.2f}"],
        ["Total Amount:", f"${float(invoice.total_amount or 0):.2f}"],
        ["Amount Paid:", f"${float(invoice.amount_paid or 0):.2f}"],
        ["Amount Outstanding:", f"${float(invoice.amount_outstanding or 0):.2f}"]
    ]
    totals_table = Table(totals_data, colWidths=[430, 110])
    totals_table.setStyle(TableStyle([
        ('ALIGN', (0,0), (-1,-1), 'RIGHT'),
        ('FONTNAME', (0,-3), (0,-1), 'Helvetica-Bold'),
        ('FONTNAME', (1,-3), (1,-1), 'Helvetica-Bold'),
        ('FONTSIZE', (0,0), (-1,-1), 10),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ('TOPPADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(totals_table)
    
    if invoice.notes:
        story.append(Spacer(1, 20))
        story.append(Paragraph("<b>Notes:</b>", normal_style))
        story.append(Paragraph(invoice.notes, normal_style))
        
    doc.build(story)
    buffer.seek(0)
    return buffer


from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side

def generate_ar_summary_excel(invoices) -> BytesIO:
    wb = Workbook()
    ws = wb.active
    ws.title = "AR Summary"
    
    header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="4F46E5", end_color="4F46E5", fill_type="solid")
    center_align = Alignment(horizontal="center", vertical="center")
    right_align = Alignment(horizontal="right", vertical="center")
    left_align = Alignment(horizontal="left", vertical="center")
    
    thin_side = Side(border_style="thin", color="D1D5DB")
    grid_border = Border(left=thin_side, right=thin_side, top=thin_side, bottom=thin_side)
    
    headers = [
        "Invoice Number", "Debtor ID", "Debtor Type", "Invoice Date", 
        "Due Date", "Status", "Subtotal", "Discount", "Tax", 
        "Total Amount", "Amount Paid", "Amount Outstanding"
    ]
    
    ws.append(headers)
    
    for col_idx in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=col_idx)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = center_align
        cell.border = grid_border
        
    for i in invoices:
        row_data = [
            i.invoice_number,
            i.debtor_id,
            i.debtor_type,
            i.invoice_date.strftime("%Y-%m-%d") if i.invoice_date else "",
            i.due_date.strftime("%Y-%m-%d") if i.due_date else "",
            i.status.value if hasattr(i.status, "value") else str(i.status),
            float(i.subtotal or 0),
            float(i.discount_amount or 0),
            float(i.tax_amount or 0),
            float(i.total_amount or 0),
            float(i.amount_paid or 0),
            float(i.amount_outstanding or 0)
        ]
        ws.append(row_data)
        
    for row_idx in range(2, ws.max_row + 1):
        for col_idx in range(1, len(headers) + 1):
            cell = ws.cell(row=row_idx, column=col_idx)
            cell.border = grid_border
            if col_idx in (4, 5, 6):
                cell.alignment = center_align
            elif col_idx >= 7:
                cell.alignment = right_align
                cell.number_format = "$#,##0.00"
            else:
                cell.alignment = left_align
                
    # Add Totals row
    tot_row_idx = ws.max_row + 1
    ws.cell(row=tot_row_idx, column=1, value="Total").font = Font(name="Calibri", size=11, bold=True)
    ws.cell(row=tot_row_idx, column=1).alignment = left_align
    ws.cell(row=tot_row_idx, column=1).border = grid_border
    
    for col_idx in range(2, 7):
        cell = ws.cell(row=tot_row_idx, column=col_idx, value="")
        cell.border = grid_border
        
    col_letters = ["G", "H", "I", "J", "K", "L"]
    for i, col_let in enumerate(col_letters, start=7):
        formula = f"=SUM({col_let}2:{col_let}{tot_row_idx-1})"
        cell = ws.cell(row=tot_row_idx, column=i, value=formula)
        cell.font = Font(name="Calibri", size=11, bold=True)
        cell.alignment = right_align
        cell.number_format = "$#,##0.00"
        cell.border = grid_border
        
    for col in ws.columns:
        max_len = 0
        col_letter = col[0].column_letter
        for cell in col:
            val_str = str(cell.value or "")
            if len(val_str) > max_len:
                max_len = len(val_str)
        ws.column_dimensions[col_letter].width = max(max_len + 3, 12)
        
    buffer = BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer
