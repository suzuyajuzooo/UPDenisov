from pathlib import Path
from db.database import fetch_all


def _data():
    return fetch_all('SELECT id AS work_order_id,client_name,client_phone,brand,model,license_plate,employee_name,status_name,problem_description,created_at,planned_date,total_amount,paid_amount,remaining_amount AS debt FROM work_orders_view ORDER BY created_at DESC')


def export_report(path, fmt):
    rows=_data(); path=Path(path)
    if fmt=='xlsx':
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill, Alignment
        wb=Workbook();ws=wb.active;ws.title='Заказ-наряды'
        headers=['Номер','Клиент','Телефон','Марка','Модель','Госномер','Ответственный','Статус','Неисправность','Дата создания','Плановая дата','Стоимость','Оплачено','Долг']
        ws.append(headers)
        for r in rows: ws.append([r.get(k) for k in ['work_order_id','client_name','client_phone','brand','model','license_plate','employee_name','status_name','problem_description','created_at','planned_date','total_amount','paid_amount','debt']])
        for c in ws[1]: c.font=Font(bold=True,color='FFFFFF');c.fill=PatternFill('solid',fgColor='172235');c.alignment=Alignment(horizontal='center')
        ws.freeze_panes='A2';ws.auto_filter.ref=ws.dimensions
        for col in ws.columns:
            letter=col[0].column_letter;ws.column_dimensions[letter].width=min(max(max(len(str(c.value or '')) for c in col)+2,12),38)
        wb.save(path)
    elif fmt=='docx':
        from docx import Document
        from docx.shared import Pt
        doc=Document();doc.add_heading('АвтоПрофи — журнал заказ-нарядов',0);doc.add_paragraph('Сформировано автоматически на основании базы данных auto_service.')
        table=doc.add_table(rows=1,cols=7);table.style='Light Shading Accent 1'
        for cell,val in zip(table.rows[0].cells,['№','Клиент','Автомобиль','Статус','Дата','Сумма','Долг']):cell.text=val
        for r in rows:
            cells=table.add_row().cells
            vals=[r['work_order_id'],r['client_name'],f"{r['brand']} {r['model']}",r['status_name'],str(r['created_at'])[:10],r['total_amount'],r['debt']]
            for c,v in zip(cells,vals):c.text=str(v if v is not None else '')
        doc.add_paragraph(f'Всего заказ-нарядов: {len(rows)}')
        doc.save(path)
    elif fmt=='pdf':
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4, landscape
        from reportlab.platypus import SimpleDocTemplate,Table,TableStyle,Paragraph,Spacer
        from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont
        font=Path(__file__).resolve().parents[1]/'assets'/'DejaVuSans.ttf'
        if font.exists(): pdfmetrics.registerFont(TTFont('DejaVu',str(font))); face='DejaVu'
        else: face='Helvetica'
        styles=getSampleStyleSheet();styles.add(ParagraphStyle(name='Ru',parent=styles['Normal'],fontName=face,fontSize=7,leading=9));styles.add(ParagraphStyle(name='TitleRu',parent=styles['Title'],fontName=face,fontSize=15))
        data=[[Paragraph(x,styles['Ru']) for x in ['№','Клиент','Автомобиль','Статус','Дата','Сумма','Оплачено','Долг']]]
        for r in rows:data.append([Paragraph(str(x or ''),styles['Ru']) for x in [r['work_order_id'],r['client_name'],f"{r['brand']} {r['model']}",r['status_name'],str(r['created_at'])[:10],r['total_amount'],r['paid_amount'],r['debt']]])
        doc=SimpleDocTemplate(str(path),pagesize=landscape(A4),rightMargin=24,leftMargin=24,topMargin=28,bottomMargin=28)
        table=Table(data,repeatRows=1,colWidths=[35,120,100,75,65,65,65,55]);table.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#172235')),('TEXTCOLOR',(0,0),(-1,0),colors.white),('GRID',(0,0),(-1,-1),.35,colors.HexColor('#dce3ed')),('VALIGN',(0,0),(-1,-1),'TOP'),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#f4f6fa')]),('LEFTPADDING',(0,0),(-1,-1),5),('RIGHTPADDING',(0,0),(-1,-1),5)]))
        doc.build([Paragraph('АвтоПрофи — журнал заказ-нарядов',styles['TitleRu']),Spacer(1,12),table])
    else: raise ValueError('Неподдерживаемый формат')
    return str(path)
