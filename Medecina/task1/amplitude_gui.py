import csv
import math
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from pathlib import Path


def analyze(path, lead=0):
    import wfdb
    record = wfdb.rdrecord(str(Path(path).with_suffix('')), channels=[lead])
    if not record.units or record.units[0].lower() != 'mv':
        raise ValueError('Ожидается отведение с единицами мВ')
    x = record.p_signal[:, 0].tolist()
    t = [i / record.fs for i in range(len(x))]
    if any(not math.isfinite(v) for v in x):
        raise ValueError('Сигнал содержит пропущенные или неконечные значения')
    if len(t) < 3 or t[-1] <= t[0] or max(x) - min(x) < 1e-9:
        raise ValueError('Пустой или некорректный сигнал')
    dt = (t[-1] - t[0]) / (len(t) - 1)
    if any(t[i] <= t[i-1] or abs(t[i]-t[i-1]-dt) > dt*.05 for i in range(1,len(t))):
        raise ValueError('Время должно возрастать с постоянным шагом')
    avg = sum(x)/len(x); threshold = avg + (max(x)-avg)*.35
    beats = []; i = 1
    while i < len(t)-1:
        if x[i] < threshold or x[i] < x[i-1] or x[i] <= x[i+1]:
            i += 1; continue
        peak=i; j=i+1
        while j<len(t) and t[j]-t[i]<.20:
            if x[j]>x[peak]: peak=j
            j+=1
        bottom=peak; j=peak+1
        while j<len(t) and t[j]-t[peak]<=.12:
            if x[j]<x[bottom]: bottom=j
            j+=1
        baseline=[]; j=peak-1
        while j>=0 and t[peak]-t[j]<=.20:
            if t[peak]-t[j]>=.12: baseline.append(x[j])
            j-=1
        if bottom>peak and baseline:
            base=sum(baseline)/len(baseline); depth=base-x[bottom]
            if depth>0: beats.append((peak,bottom,base,depth,(t[bottom]-t[peak])*1000))
        i=peak+1
        while i<len(t) and t[i]-t[peak]<.30: i+=1
    if not beats: raise ValueError('Измеряемые зубцы S не найдены')
    return t,x,beats

class App:
    def __init__(self, root):
        self.root=root; root.title('Измерение амплитуды S'); root.geometry('1100x720'); root.configure(bg='#f1f5f9')
        header=tk.Frame(root,bg='#0f172a',padx=24,pady=18); header.pack(fill='x')
        tk.Label(header,text='⌁  Измерение амплитуды зубца S',font=('Segoe UI',20,'bold'),bg='#0f172a',fg='white').pack(anchor='w')
        self.metrics=tk.Label(header,text='',font=('Segoe UI',12),bg='#0f172a',fg='#bae6fd'); self.metrics.pack(anchor='w',pady=8)
        body=tk.Frame(root,bg='#f1f5f9',padx=18,pady=18); body.pack(fill='both',expand=True)
        side=tk.Frame(body,bg='white',padx=18,pady=18,width=230); side.pack(side='left',fill='y',padx=(0,16)); side.pack_propagate(False)
        tk.Label(side,text='Запись ЭКГ',font=('Segoe UI',14,'bold'),bg='white').pack(anchor='w')
        tk.Label(side,text='Записи data',bg='white',fg='#64748b').pack(anchor='w',pady=(12,4))
        self.records=ttk.Combobox(side,state='readonly',values=[p.stem for p in sorted((Path(__file__).resolve().parent.parent/'data').glob('*.hea'))]); self.records.pack(fill='x')
        self.records.bind('<<ComboboxSelected>>',self.choose_record)
        ttk.Button(side,text='Открыть WFDB (.hea)',command=self.open).pack(fill='x',pady=12)
        tk.Label(side,text='Отведение',bg='white',fg='#64748b').pack(anchor='w')
        self.leads=ttk.Combobox(side,state='readonly'); self.leads.pack(fill='x',pady=5); self.leads.bind('<<ComboboxSelected>>',self.change_lead)
        tk.Label(side,text='Для записи нужны файлы .hea и .dat в одной папке.',wraplength=180,justify='left',bg='white',fg='#64748b').pack(anchor='w',pady=18)
        main=tk.Frame(body,bg='white',padx=18,pady=18); main.pack(side='left',fill='both',expand=True)
        self.name=tk.Label(main,text='',font=('Segoe UI',15,'bold'),bg='white'); self.name.pack(anchor='w')
        tk.Label(main,text='Глубина S относительно локального уровня · R–S — время до минимума',bg='white',fg='#64748b').pack(anchor='w',pady=8)
        bar=tk.Frame(main,bg='white'); bar.pack(fill='x')
        ttk.Button(bar,text='◀ Пред. удар',command=lambda:self.move(-1)).pack(side='left'); self.counter=tk.Label(bar,bg='white'); self.counter.pack(side='left',padx=12); ttk.Button(bar,text='След. удар ▶',command=lambda:self.move(1)).pack(side='left')
        self.canvas=tk.Canvas(main,bg='white',highlightbackground='#e2e8f0',highlightthickness=1,height=260); self.canvas.pack(fill='both',expand=True,pady=12); self.canvas.bind('<Configure>',lambda e:self.draw())
        self.table=ttk.Treeview(main,columns=('r','s','depth','rs'),show='headings',height=6)
        for key,title in [('r','R, с'),('s','S, с'),('depth','Глубина S, мВ'),('rs','R–S, мс')]: self.table.heading(key,text=title); self.table.column(key,width=100)
        self.table.pack(fill='x'); self.table.bind('<<TreeviewSelect>>',self.select)
        tk.Label(main,text='Проверяйте измерения на графике. Программа не предназначена для диагностики.',bg='white',fg='#64748b').pack(anchor='w',pady=8)
        self.data=None; self.index=0; self.path=None
        if self.records['values']:
            self.records.current(0); self.choose_record()
    def open(self):
        p=filedialog.askopenfilename(filetypes=[('WFDB header','*.hea')])
        if p: self.load(p)
    def choose_record(self, event=None):
        self.load(Path(__file__).resolve().parent.parent/'data'/(self.records.get()+'.hea'))
    def change_lead(self, event=None):
        if self.path: self.load(self.path, self.leads.current(), reset_leads=False)
    def load(self,p,lead=0,reset_leads=True):
        try:
            import wfdb
            if reset_leads:
                header=wfdb.rdheader(str(Path(p).with_suffix('')))
            d=analyze(p,lead)
        except (OSError,ValueError,ImportError,IndexError) as e: messagebox.showerror('Ошибка',str(e)); return
        self.path=p
        if reset_leads:
            self.leads['values']=header.sig_name; self.leads.current(lead)
        self.data=d; self.index=0; t,x,b=d; self.name.config(text=Path(p).stem + ' · ' + self.leads.get())
        self.metrics.config(text=f'Комплексов: {len(b)}     Средняя глубина S: {sum(v[3] for v in b)/len(b):.3f} мВ     Среднее R–S: {sum(v[4] for v in b)/len(b):.1f} мс')
        self.table.delete(*self.table.get_children())
        for i,(r,s,base,depth,rs) in enumerate(b): self.table.insert('', 'end',iid=str(i),values=(f'{t[r]:.3f}',f'{t[s]:.3f}',f'{depth:.3f}',f'{rs:.1f}'))
        self.show()
    def select(self,e):
        s=self.table.selection()
        if s and int(s[0])!=self.index: self.index=int(s[0]); self.draw()
    def move(self,n):
        if self.data: self.index=max(0,min(len(self.data[2])-1,self.index+n)); self.show()
    def show(self):
        self.table.selection_set(str(self.index)); self.table.see(str(self.index)); self.draw()
    def draw(self):
        if not self.data: return
        t,x,b=self.data; r,s,base,depth,rs=b[self.index]; self.counter.config(text=f'Удар {self.index+1} / {len(b)}'); c=self.canvas; c.delete('all'); w=max(c.winfo_width(),100); h=max(c.winfo_height(),100)
        a=t[r]-.5; z=t[r]+.7; pts=[(u,v) for u,v in zip(t,x) if a<=u<=z]; lo=min(v for _,v in pts); hi=max(v for _,v in pts); pad=(hi-lo)*.2 or 1; lo-=pad; hi+=pad
        X=lambda u:40+(u-a)/(z-a)*(w-55); Y=lambda v:h-25-(v-lo)/(hi-lo)*(h-45)
        for j in range(11):
            xx=40+j*(w-55)/10; c.create_line(xx,10,xx,h-25,fill='#e2e8f0')
        for j in range(6):
            yy=10+j*(h-35)/5; c.create_line(40,yy,w-15,yy,fill='#e2e8f0'); c.create_text(4,yy,text=f'{hi-j*(hi-lo)/5:.2f}',anchor='w',fill='#64748b')
        coords=[v for u,y in pts for v in (X(u),Y(y))]
        if len(coords)>=4: c.create_line(*coords,fill='#0284c7',width=2)
        c.create_line(X(t[r]-.2),Y(base),X(t[s]),Y(base),fill='#64748b',dash=(4,4))
        for k,color,label in [(r,'#dc2626','R'),(s,'#ea580c','S')]:
            xx,yy=X(t[k]),Y(x[k]); c.create_oval(xx-4,yy-4,xx+4,yy+4,fill=color,outline=color); c.create_text(xx+9,yy-9,text=label,fill=color)
        c.create_text(40,h-8,text=f'{a:.2f} с',anchor='w',fill='#64748b'); c.create_text(w-15,h-8,text=f'{z:.2f} с',anchor='e',fill='#64748b')

if __name__ == '__main__':
    root=tk.Tk(); App(root); root.mainloop()
