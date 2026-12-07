from openpyxl import load_workbook
from db.database import get_connection


def import_services_xlsx(path):
    wb=load_workbook(path,data_only=True,read_only=True); ws=wb.active
    rows=ws.iter_rows(values_only=True)
    headers=[str(x).strip().lower() if x is not None else '' for x in next(rows)]
    required={'category_id','name','price'}
    if not required.issubset(set(headers)):
        raise ValueError('В первой строке должны быть столбцы: category_id, name, price')
    idx={h:i for i,h in enumerate(headers)}; count=0
    with get_connection() as conn:
        with conn.cursor() as cur:
            for row in rows:
                if not row or not any(v is not None for v in row): continue
                category_id=int(row[idx['category_id']]); name=str(row[idx['name']]).strip(); price=float(row[idx['price']])
                if not name or price<0: raise ValueError('Название услуги обязательно, цена не может быть отрицательной')
                description=str(row[idx['description']]).strip() if 'description' in idx and row[idx['description']] is not None else None
                minutes=int(row[idx['estimated_minutes']]) if 'estimated_minutes' in idx and row[idx['estimated_minutes']] is not None else None
                cur.execute('INSERT INTO services(category_id,name,description,price,estimated_minutes,is_active) VALUES(%s,%s,%s,%s,%s,TRUE)',(category_id,name,description,price,minutes));count+=1
    return count
