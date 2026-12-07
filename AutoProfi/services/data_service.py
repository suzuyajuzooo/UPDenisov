from db.database import fetch_all, fetch_one, execute

TABLES = {
    'clients': {'table':'clients','columns':['full_name','phone','email','address'], 'labels':['ФИО','Телефон','E-mail','Адрес']},
    'cars': {'table':'cars','columns':['client_id','brand','model','production_year','license_plate','vin','color'], 'labels':['Владелец','Марка','Модель','Год','Госномер','VIN','Цвет']},
    'employees': {'table':'employees','columns':['full_name','position_code','phone','email','hire_date','is_active'], 'labels':['ФИО','Должность','Телефон','E-mail','Дата приёма','Активен']},
    'services': {'table':'services','columns':['category_id','name','description','price','estimated_minutes','is_active'], 'labels':['Категория','Название','Описание','Цена','Минуты','Активна']},
    'service_categories': {'table':'service_categories','columns':['code','name','description'], 'labels':['Код','Название','Описание']},
}


def list_records(kind, search=''):
    q = (search or '').strip()
    if kind == 'clients':
        return fetch_all("SELECT id, full_name, phone, email, address FROM clients WHERE (%s='' OR full_name ILIKE %s OR phone ILIKE %s OR COALESCE(email,'') ILIKE %s) ORDER BY id DESC", (q, f'%{q}%', f'%{q}%', f'%{q}%'))
    if kind == 'cars':
        return fetch_all("SELECT ca.id, ca.client_id, cl.full_name AS client_name, ca.brand, ca.model, ca.production_year, ca.license_plate, ca.vin, ca.color FROM cars ca JOIN clients cl ON cl.id=ca.client_id WHERE (%s='' OR cl.full_name ILIKE %s OR ca.brand ILIKE %s OR ca.model ILIKE %s OR COALESCE(ca.license_plate,'') ILIKE %s) ORDER BY ca.id DESC", (q, f'%{q}%', f'%{q}%', f'%{q}%', f'%{q}%'))
    if kind == 'employees':
        return fetch_all("SELECT e.id,e.full_name,p.name AS position_name,e.position_code,e.phone,e.email,e.hire_date,e.is_active FROM employees e JOIN positions p ON p.code=e.position_code WHERE (%s='' OR e.full_name ILIKE %s OR p.name ILIKE %s OR COALESCE(e.phone,'') ILIKE %s) ORDER BY e.id DESC", (q, f'%{q}%', f'%{q}%', f'%{q}%'))
    if kind == 'services':
        return fetch_all("SELECT s.id,c.name AS category_name,s.category_id,s.name,s.description,s.price,s.estimated_minutes,s.is_active FROM services s JOIN service_categories c ON c.id=s.category_id WHERE (%s='' OR s.name ILIKE %s OR c.name ILIKE %s) ORDER BY s.id DESC", (q, f'%{q}%', f'%{q}%'))
    
    if kind == 'orders':
        return fetch_all("""
            SELECT *, id AS work_order_id
            FROM work_orders_view
            WHERE (
                %s = ''
                OR client_name ILIKE %s
                OR brand ILIKE %s
                OR model ILIKE %s
                OR COALESCE(license_plate, '') ILIKE %s
                OR order_number ILIKE %s
                OR CAST(id AS TEXT) ILIKE %s
            )
            ORDER BY created_at DESC
        """, (q, f'%{q}%', f'%{q}%', f'%{q}%',
              f'%{q}%', f'%{q}%', f'%{q}%'))

    if kind == 'payments':
        return fetch_all("SELECT p.id,p.work_order_id,p.amount,p.payment_date,p.payment_method,p.comment,c.full_name AS client_name FROM payments p JOIN work_orders w ON w.id=p.work_order_id JOIN clients c ON c.id=w.client_id ORDER BY p.payment_date DESC")
    raise ValueError('Неизвестный раздел')


def lookups():
    return {
        'clients': fetch_all('SELECT id,full_name FROM clients ORDER BY full_name'),
        'cars': fetch_all("SELECT id,client_id,brand,model,license_plate FROM cars ORDER BY brand,model"),
        'employees': fetch_all('SELECT id,full_name,position_code FROM employees WHERE is_active=TRUE ORDER BY full_name'),
        'positions': fetch_all('SELECT code,name FROM positions ORDER BY name'),
        'statuses': fetch_all('SELECT code,name FROM order_statuses ORDER BY id'),
        'categories': fetch_all('SELECT id,name FROM service_categories ORDER BY name'),
        'services': fetch_all('SELECT id,name,price FROM services WHERE is_active=TRUE ORDER BY name'),
    }


def save_record(kind, record, record_id=None):
    cfg = TABLES[kind]
    cols = cfg['columns']
    values = [record.get(c) for c in cols]
    if kind == 'employees': values[-1] = bool(values[-1])
    if record_id:
        sets = ', '.join(f'{c}=%s' for c in cols)
        return execute(f"UPDATE {cfg['table']} SET {sets} WHERE id=%s", values+[record_id])
    placeholders = ','.join(['%s']*len(cols))
    return execute(f"INSERT INTO {cfg['table']} ({','.join(cols)}) VALUES ({placeholders})", values)


def delete_record(kind, record_id):
    """Удаляет запись с учетом зависимых данных и ограничений внешних ключей."""
    from db.database import get_connection

    if kind == 'orders':
        # Удаляем только данные конкретного заказ-наряда. Клиент и автомобиль остаются.
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute('SELECT id FROM work_orders WHERE id=%s', (record_id,))
                if not cur.fetchone():
                    raise ValueError('Заказ уже удалён или не найден.')
                cur.execute('DELETE FROM payments WHERE work_order_id=%s', (record_id,))
                cur.execute('DELETE FROM work_order_services WHERE work_order_id=%s', (record_id,))
                cur.execute('DELETE FROM work_orders WHERE id=%s', (record_id,))
                return cur.rowcount

    if kind == 'payments':
        return execute('DELETE FROM payments WHERE id=%s', (record_id,))

    if kind not in TABLES:
        raise ValueError('Удаление для этого раздела не поддерживается.')

    # Не удаляем связанные сущности автоматически: сообщаем, что именно мешает.
    checks = {
        'clients': ("SELECT EXISTS(SELECT 1 FROM cars WHERE client_id=%s) OR EXISTS(SELECT 1 FROM work_orders WHERE client_id=%s) AS used", 'Нельзя удалить клиента: к нему привязаны автомобили или заказ-наряды. Сначала перенесите связанные записи или удалите их отдельно.'),
        'cars': ("SELECT EXISTS(SELECT 1 FROM work_orders WHERE car_id=%s) AS used", 'Нельзя удалить автомобиль: по нему существуют заказ-наряды. Сначала удалите или переназначьте эти заказы.'),
        'employees': ("SELECT EXISTS(SELECT 1 FROM work_orders WHERE employee_id=%s) AS used", 'Нельзя удалить сотрудника: он указан исполнителем в заказ-нарядах. Сначала переназначьте заказы.'),
        'services': ("SELECT EXISTS(SELECT 1 FROM work_order_services WHERE service_id=%s) AS used", 'Нельзя удалить услугу: она используется в заказ-нарядах.'),
        'service_categories': ("SELECT EXISTS(SELECT 1 FROM services WHERE category_id=%s) AS used", 'Нельзя удалить категорию: в ней есть услуги.'),
    }
    if kind in checks:
        query, message = checks[kind]
        params = (record_id, record_id) if kind == 'clients' else (record_id,)
        used = fetch_one(query, params)['used']
        if used:
            raise ValueError(message)
    return execute(f"DELETE FROM {TABLES[kind]['table']} WHERE id=%s", (record_id,))


def dashboard_data():
    stats = fetch_one("SELECT COUNT(*) AS total, COUNT(*) FILTER (WHERE status_code='IN_PROGRESS') AS in_work, COUNT(*) FILTER (WHERE status_code='COMPLETED') AS completed FROM work_orders")
    stats.update(fetch_one('SELECT COUNT(*) AS clients FROM clients'))
    recent = fetch_all("""
    SELECT *, id AS work_order_id
    FROM work_orders_view
    ORDER BY created_at DESC
    LIMIT 8
""")
    statuses = fetch_all('SELECT s.name, COUNT(w.id) AS amount FROM order_statuses s LEFT JOIN work_orders w ON w.status_code=s.code GROUP BY s.id,s.name ORDER BY s.id')
    return {'stats':stats,'recent':recent,'statuses':statuses}


def order_details(order_id):
    order = fetch_one('SELECT * FROM work_orders WHERE id=%s',(order_id,))
    if not order: return None
    order['items'] = fetch_all('SELECT id,service_id,service_name,quantity,unit_price FROM work_order_services WHERE work_order_id=%s ORDER BY id',(order_id,))
    order['payments'] = fetch_all('SELECT id,amount,payment_date,payment_method,comment FROM payments WHERE work_order_id=%s ORDER BY payment_date',(order_id,))
    return order


def save_order(data, order_id=None):
    required = ['client_id','car_id','employee_id','status_code','problem_description']
    for key in required:
        if not data.get(key): raise ValueError(f'Не заполнено обязательное поле: {key}')
    with __import__('db.database',fromlist=['get_connection']).get_connection() as conn:
        with conn.cursor() as cur:
            if order_id:
                cur.execute("UPDATE work_orders SET client_id=%s,car_id=%s,employee_id=%s,status_code=%s,problem_description=%s,diagnosis=%s,recommendations=%s,planned_date=%s,updated_at=CURRENT_TIMESTAMP WHERE id=%s",(data['client_id'],data['car_id'],data['employee_id'],data['status_code'],data['problem_description'],data.get('diagnosis'),data.get('recommendations'),data.get('planned_date') or None,order_id))
                cur.execute('DELETE FROM work_order_services WHERE work_order_id=%s',(order_id,))
            else:
                cur.execute("INSERT INTO work_orders (client_id,car_id,employee_id,status_code,problem_description,diagnosis,recommendations,planned_date) VALUES (%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id",(data['client_id'],data['car_id'],data['employee_id'],data['status_code'],data['problem_description'],data.get('diagnosis'),data.get('recommendations'),data.get('planned_date') or None))
                order_id=cur.fetchone()['id']
            for item in data.get('items',[]):
                cur.execute('SELECT name,price FROM services WHERE id=%s',(item['service_id'],)); svc=cur.fetchone()
                if not svc: raise ValueError('Выбранная услуга не найдена')
                cur.execute('INSERT INTO work_order_services (work_order_id,service_id,service_name,quantity,unit_price) VALUES (%s,%s,%s,%s,%s)',(order_id,item['service_id'],svc['name'],item.get('quantity',1),item.get('unit_price',svc['price'])))
            if data.get('payment_amount'):
                cur.execute('INSERT INTO payments (work_order_id,amount,payment_method,comment) VALUES (%s,%s,%s,%s)',(order_id,data['payment_amount'],data.get('payment_method') or 'Наличные',data.get('payment_comment')))
            if data['status_code']=='COMPLETED':
                cur.execute("UPDATE work_orders SET completed_at=COALESCE(completed_at,CURRENT_TIMESTAMP) WHERE id=%s",(order_id,))
    return order_id


def add_payment(data):
    if float(data.get('amount') or 0) <= 0: raise ValueError('Сумма платежа должна быть больше нуля')
    return execute('INSERT INTO payments (work_order_id,amount,payment_method,comment) VALUES (%s,%s,%s,%s)',(data['work_order_id'],data['amount'],data['payment_method'],data.get('comment')))
