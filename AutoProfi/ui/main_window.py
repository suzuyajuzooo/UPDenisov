import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import date
from db.database import check_connection, fetch_all, fetch_one, execute
from services import data_service as ds
from services.report_service import export_report

BG = '#f4f6fa'
NAV = '#172235'
BLUE = '#3978e8'
TEXT = '#1e293b'
MUTED = '#8490a3'
WHITE = '#ffffff'

SECTIONS = {
    'orders': 'Заказ-наряды', 'clients': 'Клиенты', 'cars': 'Автомобили',
    'employees': 'Сотрудники', 'services': 'Услуги', 'payments': 'Платежи'
}

class AutoProfiApp:
    def __init__(self, root):
        self.root = root
        root.title('АвтоПрофи — учёт автосервиса')
        root.geometry('1250x760')
        root.minsize(1000, 620)
        root.configure(bg=BG)
        self.current = 'orders'
        self.tree = None
        self.search_var = tk.StringVar()
        self._style()
        self._layout()
        self.navigate('orders')
        try:
            info = check_connection()
            self.db_label.config(text=f"● База данных: {info['database']}", fg='#63c49a')
        except Exception as exc:
            self.db_label.config(text='● Нет подключения к БД', fg='#ff8b8b')
            messagebox.showerror('Подключение к PostgreSQL', f'Не удалось подключиться к базе auto_service.\n\n{exc}\n\nПроверьте файл .env и работу PostgreSQL.')

    def _style(self):
        style = ttk.Style()
        style.theme_use('clam')
        style.configure('Treeview', background=WHITE, fieldbackground=WHITE, foreground=TEXT,
                        rowheight=29, borderwidth=0, font=('Segoe UI', 9))
        style.configure('Treeview.Heading', background='#e9edf3', foreground=TEXT,
                        font=('Segoe UI', 9, 'bold'), relief='flat')
        style.map('Treeview', background=[('selected', '#dce8fb')], foreground=[('selected', TEXT)])
        style.configure('TCombobox', padding=4)

    def _layout(self):
        self.sidebar = tk.Frame(self.root, bg=NAV, width=220)
        self.sidebar.pack(side='left', fill='y')
        self.sidebar.pack_propagate(False)
        tk.Label(self.sidebar, text='АвтоПрофи', bg=NAV, fg='white',
                 font=('Segoe UI', 17, 'bold')).pack(anchor='w', padx=20, pady=(25, 2))
        tk.Label(self.sidebar, text='УЧЁТ АВТОСЕРВИСА', bg=NAV, fg='#91a0b5',
                 font=('Segoe UI', 8, 'bold')).pack(anchor='w', padx=21, pady=(0, 30))
        self.nav_buttons = {}
        for key, label in [('orders','Заказ-наряды'), ('clients','Клиенты'), ('cars','Автомобили'),
                           ('employees','Сотрудники'), ('services','Услуги'), ('payments','Платежи'),
                           ('reports','Отчёты')]:
            btn = tk.Button(self.sidebar, text=label, anchor='w', padx=20, pady=10,
                            bg=NAV, fg='#c2cede', activebackground='#2c4770', activeforeground='white',
                            relief='flat', bd=0, font=('Segoe UI', 10),
                            command=lambda k=key: self.navigate(k))
            btn.pack(fill='x', padx=9, pady=1)
            self.nav_buttons[key] = btn
        self.db_label = tk.Label(self.sidebar, text='● Проверка БД...', bg=NAV, fg='#91a0b5',
                                 font=('Segoe UI', 8), wraplength=185, justify='left')
        self.db_label.pack(side='bottom', anchor='w', padx=18, pady=18)

        self.main = tk.Frame(self.root, bg=BG)
        self.main.pack(side='left', fill='both', expand=True)
        top = tk.Frame(self.main, bg=WHITE, height=58)
        top.pack(fill='x')
        top.pack_propagate(False)
        self.breadcrumb = tk.Label(top, text='АвтоПрофи  /  Заказ-наряды', bg=WHITE,
                                   fg='#65738a', font=('Segoe UI', 10))
        self.breadcrumb.pack(side='left', padx=25)
        tk.Label(top, text=date.today().strftime('%d.%m.%Y'), bg=WHITE, fg=MUTED,
                 font=('Segoe UI', 9)).pack(side='right', padx=25)
        self.content = tk.Frame(self.main, bg=BG)
        self.content.pack(fill='both', expand=True, padx=25, pady=22)

    def clear(self):
        for child in self.content.winfo_children():
            child.destroy()

    def navigate(self, key):
        self.current = key
        for name, button in self.nav_buttons.items():
            button.configure(bg='#2c4770' if name == key else NAV,
                             fg='white' if name == key else '#c2cede')
        label = 'Отчёты' if key == 'reports' else SECTIONS.get(key, '')
        self.breadcrumb.config(text=f'АвтоПрофи  /  {label}')
        if key == 'reports':
            self.show_reports()
        else:
            self.show_table(key)

    def show_table(self, kind):
        self.clear()
        title = SECTIONS[kind]
        head = tk.Frame(self.content, bg=BG)
        head.pack(fill='x', pady=(0, 13))
        tk.Label(head, text=title, bg=BG, fg=TEXT, font=('Segoe UI', 20, 'bold')).pack(side='left')
        add_text = '+ Новый заказ' if kind == 'orders' else ('+ Добавить платёж' if kind == 'payments' else '+ Добавить')
        tk.Button(head, text=add_text, bg=BLUE, fg='white', activebackground='#2868d5',
                  relief='flat', padx=14, pady=8, font=('Segoe UI', 9, 'bold'),
                  command=self.add_record).pack(side='right')

        panel = tk.Frame(self.content, bg=WHITE, highlightbackground='#dce2eb', highlightthickness=1)
        panel.pack(fill='both', expand=True)
        searchbar = tk.Frame(panel, bg=WHITE)
        searchbar.pack(fill='x', padx=12, pady=12)
        self.search_var = tk.StringVar()
        entry = tk.Entry(searchbar, textvariable=self.search_var, font=('Segoe UI', 10),
                         relief='solid', bd=1)
        entry.pack(side='left', fill='x', expand=True, ipady=5)
        entry.bind('<Return>', lambda _e: self.refresh())
        tk.Button(searchbar, text='Поиск', command=self.refresh, relief='groove', padx=14).pack(side='left', padx=6)
        tk.Button(searchbar, text='Обновить', command=lambda: (self.search_var.set(''), self.refresh()),
                  relief='groove', padx=12).pack(side='left')

        columns, captions = self.columns_for(kind)
        self.tree = ttk.Treeview(panel, columns=columns, show='headings', selectmode='browse')
        scrollbar = ttk.Scrollbar(panel, orient='vertical', command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        for col, caption in zip(columns, captions):
            self.tree.heading(col, text=caption)
            self.tree.column(col, width=130, minwidth=65, anchor='w')
        self.tree.pack(side='left', fill='both', expand=True, padx=(10, 0), pady=(0, 10))
        scrollbar.pack(side='right', fill='y', padx=(0, 10), pady=(0, 10))
        self.tree.bind('<Double-1>', lambda _e: self.edit_record())

        footer = tk.Frame(panel, bg=WHITE)
        footer.pack(fill='x', padx=12, pady=(0, 12))
        if kind != 'payments':
            tk.Button(footer, text='Добавить', command=self.add_record, relief='groove', padx=12).pack(side='left')
            tk.Button(footer, text='Редактировать', command=self.edit_record, relief='groove', padx=12).pack(side='left', padx=7)
            tk.Button(footer, text='Удалить', command=self.delete_record, relief='groove', padx=12).pack(side='left')
        else:
            tk.Button(footer, text='Добавить платёж', command=self.add_record, relief='groove', padx=12).pack(side='left')
            tk.Button(footer, text='Удалить платёж', command=self.delete_record, relief='groove', padx=12).pack(side='left', padx=7)
        self.refresh()

    def columns_for(self, kind):
        return {
          'orders': (('id','client','car','employee','created','amount','status'), ('№','Клиент','Автомобиль','Сотрудник','Дата','Сумма','Статус')),
          'clients': (('id','full_name','phone','email','address'), ('ID','ФИО','Телефон','E-mail','Адрес')),
          'cars': (('id','client_name','brand','model','year','plate','vin'), ('ID','Владелец','Марка','Модель','Год','Госномер','VIN')),
          'employees': (('id','full_name','position_name','phone','email','active'), ('ID','ФИО','Должность','Телефон','E-mail','Активен')),
          'services': (('id','name','category_name','price','minutes','active'), ('ID','Услуга','Категория','Цена','Минуты','Активна')),
          'payments': (('id','order_id','client_name','amount','date','method','comment'), ('ID','Заказ','Клиент','Сумма','Дата','Способ','Комментарий')),
        }[kind]

    def refresh(self):
        if not self.tree:
            return
        self.tree.delete(*self.tree.get_children())
        try:
            rows = ds.list_records(self.current, self.search_var.get())
            for row in rows:
                if self.current == 'orders':
                    vals = (row.get('id'), row.get('client_name'), f"{row.get('brand') or ''} {row.get('model') or ''}".strip(), row.get('employee_name'), self.fmt(row.get('created_at')), row.get('total_amount'), self.status_label(row.get('status_name')))
                    rid = row.get('id')
                elif self.current == 'clients':
                    vals = tuple(row.get(k) for k in ('id','full_name','phone','email','address')); rid=row['id']
                elif self.current == 'cars':
                    vals = (row.get('id'),row.get('client_name'),row.get('brand'),row.get('model'),row.get('production_year'),row.get('license_plate'),row.get('vin')); rid=row['id']
                elif self.current == 'employees':
                    vals = (row.get('id'),row.get('full_name'),row.get('position_name'),row.get('phone'),row.get('email'),'Да' if row.get('is_active') else 'Нет'); rid=row['id']
                elif self.current == 'services':
                    vals = (row.get('id'),row.get('name'),row.get('category_name'),row.get('price'),row.get('estimated_minutes'),'Да' if row.get('is_active') else 'Нет'); rid=row['id']
                else:
                    vals = (row.get('id'),row.get('work_order_id'),row.get('client_name'),row.get('amount'),self.fmt(row.get('payment_date')),row.get('payment_method'),row.get('comment')); rid=row['id']
                self.tree.insert('', 'end', iid=str(rid), values=tuple('' if v is None else v for v in vals))
        except Exception as exc:
            messagebox.showerror('Ошибка загрузки данных', str(exc), parent=self.root)

    @staticmethod
    def fmt(value):
        return value.strftime('%d.%m.%Y %H:%M') if hasattr(value, 'strftime') and 'datetime' in type(value).__name__ else (value.strftime('%d.%m.%Y') if hasattr(value, 'strftime') else value or '')

    @staticmethod
    def status_label(name):
        text = (name or '').strip().lower()
        if text in ('new','новый','новая'): return 'Новый'
        if text in ('in progress','in_progress','в работе','выполняется'): return 'В работе'
        if text in ('completed','готов','готово','завершён','завершен'): return 'Готов'
        return name or ''

    def selected_id(self):
        sel = self.tree.selection() if self.tree else ()
        if not sel:
            messagebox.showwarning('Выбор записи', 'Сначала выберите запись в таблице.', parent=self.root)
            return None
        return int(sel[0])

    def add_record(self):
        kind = self.current
        if kind == 'orders': self.order_dialog(); return
        if kind == 'payments': self.payment_dialog(); return
        self.record_dialog(kind)

    def record_dialog(self, kind, record_id=None):
        cfg = ds.TABLES[kind]
        old = None
        if record_id:
            old = fetch_one(f"SELECT * FROM {cfg['table']} WHERE id=%s", (record_id,))
        win = tk.Toplevel(self.root); win.title(('Редактирование' if old else 'Добавление')+' — '+SECTIONS[kind]); win.configure(bg='#e8e7e2'); win.resizable(False, False); win.transient(self.root); win.grab_set()
        fields = cfg['columns']; vars_ = {}; look = ds.lookups()
        
        combos = {
            'client_id': [
             (x['id'], f"{x['full_name']} (ID {x['id']})")
                for x in look['clients']
            ],
            'position_code': [
                (x['code'], x['name'])
                for x in look['positions']
            ],
            'category_id': [
                (x['id'], x['name'])
                for x in look['categories']
            ]
        }

        row=0
        for field, caption in zip(fields, cfg['labels']):
            tk.Label(win,text=caption,bg='#e8e7e2',fg=TEXT,font=('Segoe UI',9)).grid(row=row,column=0,sticky='w',padx=14,pady=6)
            if field in combos:
                opts=combos[field]; var=tk.StringVar(); cb=ttk.Combobox(win,textvariable=var,state='readonly',width=34,values=[x[1] for x in opts]); cb.grid(row=row,column=1,padx=14,pady=5,sticky='ew');
                current=old.get(field) if old else None
                for i,(val,label) in enumerate(opts):
                    if str(val)==str(current): cb.current(i)
                vars_[field]=(var,opts,'combo')
            elif field in ('description','address'):
                ent=tk.Entry(win,width=38); ent.grid(row=row,column=1,padx=14,pady=5,sticky='ew'); ent.insert(0,str(old.get(field) or '') if old else ''); vars_[field]=ent
            elif field == 'is_active':
                var=tk.BooleanVar(value=bool(old.get(field)) if old else True); tk.Checkbutton(win,text='Да',variable=var,bg='#e8e7e2').grid(row=row,column=1,sticky='w',padx=14); vars_[field]=var
            else:
                ent=tk.Entry(win,width=38); ent.grid(row=row,column=1,padx=14,pady=5,sticky='ew'); ent.insert(0,str(old.get(field) or '') if old else ''); vars_[field]=ent
            row+=1
        def save():
            data={}
            try:
                for field, control in vars_.items():
                    if isinstance(control, tuple):
                        var, opts, _ = control; idx=next((i for i,x in enumerate(opts) if x[1]==var.get()),-1)
                        if idx<0: raise ValueError(f'Выберите значение: {field}')
                        data[field]=opts[idx][0]
                    elif isinstance(control, tk.BooleanVar): data[field]=control.get()
                    else: data[field]=control.get().strip() or None
                if not data.get(fields[0]): raise ValueError('Заполните обязательные поля.')
                ds.save_record(kind,data,record_id)
                win.destroy(); self.refresh()
            except Exception as exc: messagebox.showerror('Ошибка сохранения',str(exc),parent=win)
        buttons=tk.Frame(win,bg='#e8e7e2'); buttons.grid(row=row,column=0,columnspan=2,pady=14)
        tk.Button(buttons,text='Сохранить',command=save,width=13).pack(side='left',padx=5); tk.Button(buttons,text='Отмена',command=win.destroy,width=12).pack(side='left',padx=5)
        win.bind('<Return>',lambda _e:save()); win.wait_window()

    def edit_record(self):
        rid=self.selected_id()
        if rid is None:return
        if self.current=='orders': self.order_dialog(rid)
        elif self.current in ds.TABLES: self.record_dialog(self.current,rid)

    def delete_record(self):
        rid=self.selected_id()
        if rid is None:return
        if not messagebox.askyesno('Подтверждение','Удалить выбранную запись?',parent=self.root):return
        try:
            ds.delete_record(self.current,rid)
            self.refresh()
        except Exception as exc:
            messagebox.showerror('Ошибка удаления', str(exc), parent=self.root)

    def order_dialog(self, order_id=None):
        look=ds.lookups(); old=ds.order_details(order_id) if order_id else None
        win=tk.Toplevel(self.root); win.title('Редактирование заказ-наряда' if old else 'Новый заказ-наряд'); win.configure(bg='#e8e7e2'); win.geometry('590x610'); win.resizable(False,False); win.transient(self.root); win.grab_set()
        fields={}
        def combo(label,key,options,initial=None):
            row=tk.Frame(win,bg='#e8e7e2'); row.pack(fill='x',padx=16,pady=5); tk.Label(row,text=label,width=17,anchor='w',bg='#e8e7e2').pack(side='left'); var=tk.StringVar(); cb=ttk.Combobox(row,textvariable=var,state='readonly',values=[x[1] for x in options],width=42); cb.pack(side='left',fill='x',expand=True); fields[key]=(var,options)
            for i,(v,t) in enumerate(options):
                if str(v)==str(initial): cb.current(i); break
        def textfield(label,key,value=''):
            row=tk.Frame(win,bg='#e8e7e2'); row.pack(fill='x',padx=16,pady=5); tk.Label(row,text=label,width=17,anchor='w',bg='#e8e7e2').pack(side='left'); ent=tk.Entry(row,width=45); ent.pack(side='left',fill='x',expand=True); ent.insert(0,str(value or '')); fields[key]=ent
        clients=[(x['id'],x['full_name']) for x in look['clients']]
        cars=[(x['id'],f"{x['brand']} {x['model']} — {x.get('license_plate') or ''}") for x in look['cars']]
        employees=[(x['id'],x['full_name']) for x in look['employees']]
        raw_status=look['statuses']; statuses=[]
        for x in raw_status:
            label=self.status_label(x['name'])
            if label in ('Новый','В работе','Готов') and label not in [z[1] for z in statuses]: statuses.append((x['code'],label))
        for wanted in ('Новый','В работе','Готов'):
            if wanted not in [x[1] for x in statuses]:
                fallback={'Новый':'NEW','В работе':'IN_PROGRESS','Готов':'COMPLETED'}[wanted]; statuses.append((fallback,wanted))
        combo('Клиент','client_id',clients,old.get('client_id') if old else None)
        combo('Автомобиль','car_id',cars,old.get('car_id') if old else None)
        combo('Сотрудник','employee_id',employees,old.get('employee_id') if old else None)
        combo('Статус','status_code',statuses,old.get('status_code') if old else statuses[0][0])
        textfield('Плановая дата','planned_date',old.get('planned_date') if old else '')
        tk.Label(win,text='Описание проблемы',bg='#e8e7e2').pack(anchor='w',padx=18,pady=(8,2)); problem=tk.Text(win,height=4,width=65); problem.pack(padx=18,fill='x'); problem.insert('1.0',old.get('problem_description') or '' if old else ''); fields['problem_description']=problem
        tk.Label(win,text='Диагностика',bg='#e8e7e2').pack(anchor='w',padx=18,pady=(7,2)); diagnosis=tk.Text(win,height=3,width=65); diagnosis.pack(padx=18,fill='x'); diagnosis.insert('1.0',old.get('diagnosis') or '' if old else ''); fields['diagnosis']=diagnosis
        
        def save():
            try:
                data = {}

                # Получаем значения только из выпадающих списков
                for key, control in fields.items():
                    if isinstance(control, tuple):
                        var, opts = control

                        idx = next(
                            (i for i, x in enumerate(opts) if x[1] == var.get()),
                            -1
                        )

                        if idx < 0:
                            raise ValueError('Заполните все списки заказ-наряда.')

                        data[key] = opts[idx][0]

                # Получаем значения из обычных полей
                data['planned_date'] = fields['planned_date'].get().strip() or None
                data['problem_description'] = problem.get('1.0', 'end').strip()
                data['diagnosis'] = diagnosis.get('1.0', 'end').strip() or None
                data['recommendations'] = None
                data['items'] = []

                ds.save_order(data, order_id)

                win.destroy()
                self.refresh()

            except Exception as exc:
                messagebox.showerror(
                    'Ошибка сохранения',
                    str(exc),
                    parent=win
                )
            pass

        foot = tk.Frame(win, bg='#e8e7e2')
        foot.pack(pady=12)

        tk.Button(
            foot,
            text='Сохранить',
            width=14,
            command=save
        ).pack(side='left', padx=5)

        tk.Button(
            foot,
            text='Отмена',
            width=12,
            command=win.destroy
        ).pack(side='left', padx=5)

        win.wait_window()

    def payment_dialog(self):
        look=ds.lookups(); win=tk.Toplevel(self.root); win.title('Добавить платёж'); win.configure(bg='#e8e7e2'); win.resizable(False,False); win.transient(self.root); win.grab_set()
        order_opts=[]
        for r in ds.list_records('orders'):
            order_opts.append((r.get('id'),f"Заказ №{r.get('id')} — {r.get('client_name')}"))
        vars_={}
        for label,key,options in [('Заказ','work_order_id',order_opts),('Способ оплаты','payment_method',[(x,x) for x in ['Наличные','Карта','Перевод']])]:
            row=tk.Frame(win,bg='#e8e7e2');row.pack(fill='x',padx=14,pady=6);tk.Label(row,text=label,width=17,anchor='w',bg='#e8e7e2').pack(side='left');var=tk.StringVar();cb=ttk.Combobox(row,textvariable=var,state='readonly',values=[x[1] for x in options],width=34);cb.pack(side='left');
            if options:cb.current(0)
            vars_[key]=(var,options)
        row=tk.Frame(win,bg='#e8e7e2');row.pack(fill='x',padx=14,pady=6);tk.Label(row,text='Сумма',width=17,anchor='w',bg='#e8e7e2').pack(side='left');amount=tk.Entry(row,width=37);amount.pack(side='left')
        row=tk.Frame(win,bg='#e8e7e2');row.pack(fill='x',padx=14,pady=6);tk.Label(row,text='Комментарий',width=17,anchor='w',bg='#e8e7e2').pack(side='left');comment=tk.Entry(row,width=37);comment.pack(side='left')
        def save():
            try:
                data={}
                for k,(v,opts) in vars_.items():
                    idx=next((i for i,x in enumerate(opts) if x[1]==v.get()),-1)
                    if idx<0:raise ValueError('Выберите заказ и способ оплаты.')
                    data[k]=opts[idx][0]
                data['amount']=float(amount.get().replace(',','.'));data['comment']=comment.get().strip() or None
                ds.add_payment(data);win.destroy();self.refresh()
            except Exception as exc:messagebox.showerror('Ошибка',str(exc),parent=win)
        foot=tk.Frame(win,bg='#e8e7e2');foot.pack(pady=12);tk.Button(foot,text='Сохранить',command=save).pack(side='left',padx=5);tk.Button(foot,text='Отмена',command=win.destroy).pack(side='left',padx=5)
        win.wait_window()

    def show_reports(self):
        self.clear();tk.Label(self.content,text='Отчёты',bg=BG,fg=TEXT,font=('Segoe UI',20,'bold')).pack(anchor='w',pady=(0,15))
        panel=tk.Frame(self.content,bg=WHITE,highlightbackground='#dce2eb',highlightthickness=1);panel.pack(fill='x')
        tk.Label(panel,text='Формирование отчёта по заказ-нарядам',bg=WHITE,fg=TEXT,font=('Segoe UI',11,'bold')).pack(anchor='w',padx=18,pady=(18,10))
        row=tk.Frame(panel,bg=WHITE);row.pack(anchor='w',padx=18,pady=(0,18))
        for fmt,label in [('xlsx','Excel'),('docx','Word'),('pdf','PDF')]:tk.Button(row,text=label,command=lambda f=fmt:self.export(f),padx=16).pack(side='left',padx=(0,8))

    def export(self,fmt):
        path=filedialog.asksaveasfilename(defaultextension='.'+fmt,filetypes=[(fmt.upper(), '*.'+fmt)],initialfile='АвтоПрофи_отчёт.'+fmt)
        if not path:return
        try:export_report(path,fmt);messagebox.showinfo('Готово','Отчёт сохранён:\n'+path)
        except Exception as exc:messagebox.showerror('Ошибка отчёта',str(exc))
