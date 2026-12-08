import base64
import csv
import math
import statistics
import struct
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import xml.etree.ElementTree as ET
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / 'data_vrs'


def analyze(path):
    record = ET.parse(path).find('./Records/Record_0')
    if record is None: raise ValueError('Запись Record_0 не найдена')
    frequency = float(record.findtext('Frequency'))
    raw = base64.b64decode(record.findtext('QRSTicks'), validate=False)
    if not math.isfinite(frequency) or frequency <= 0 or len(raw) < 24 or len(raw) % 4:
        raise ValueError('Неверная частота или размер меток QRS')
    positions = struct.unpack('<' + 'I' * (len(raw)//4), raw)
    if any(b <= a for a,b in zip(positions,positions[1:])): raise ValueError('Метки QRS должны возрастать')
    times = [v/frequency for v in positions[1:]]
    rr = [(b-a)*1000/frequency for a,b in zip(positions,positions[1:])]
    flags=[]
    for i, value in enumerate(rr):
        neighbors=[rr[j] for j in range(max(0,i-5),min(len(rr),i+6)) if j != i and 300 <= rr[j] <= 2000]
        flags.append(value < 300 or value > 2000 or (len(neighbors)>=4 and abs(value-statistics.median(neighbors)) > .2*statistics.median(neighbors)))
    corrected=rr.copy()
    i=0
    while i<len(rr):
        if not flags[i]: i+=1; continue
        start=i
        while i<len(rr) and flags[i]: i+=1
        left=start-1; right=i
        for j in range(start,i):
            corrected[j]=None if left<0 or right>=len(rr) else rr[left]+(times[j]-times[left])/(times[right]-times[left])*(rr[right]-rr[left])
    return times,rr,flags,corrected

class App:
    def __init__(self,root):
        self.root=root; self.data=None; self.offset=0
        root.title('Поиск артефактов ВСР'); root.geometry('1100x720'); root.configure(bg='#f1f5f9')
        header=tk.Frame(root,bg='#0f172a',padx=24,pady=18); header.pack(fill='x')
        tk.Label(header,text='⌁  Поиск артефактов ВСР',font=('Segoe UI',20,'bold'),bg='#0f172a',fg='white').pack(anchor='w')
        self.metrics=tk.Label(header,text='',font=('Segoe UI',12),bg='#0f172a',fg='#bae6fd'); self.metrics.pack(anchor='w',pady=8)
        body=tk.Frame(root,bg='#f1f5f9',padx=18,pady=18); body.pack(fill='both',expand=True)
        side=tk.Frame(body,bg='white',padx=18,pady=18,width=230); side.pack(side='left',fill='y',padx=(0,16)); side.pack_propagate(False)
        tk.Label(side,text='Запись ВСР',font=('Segoe UI',14,'bold'),bg='white').pack(anchor='w')
        tk.Label(side,text='Записи data_vrs',bg='white',fg='#64748b').pack(anchor='w',pady=(12,4))
        self.records=ttk.Combobox(side,state='readonly',values=[p.name for p in sorted(DATA.glob('*.xml'))]); self.records.pack(fill='x'); self.records.bind('<<ComboboxSelected>>',self.choose)
        ttk.Button(side,text='Открыть XML',command=self.open).pack(fill='x',pady=12)
        ttk.Button(side,text='Сохранить CSV',command=self.export).pack(fill='x')
        tk.Label(side,text='RR-интервалы вычисляются по меткам QRS. Проверьте подозрительные участки по исходной ЭКГ.',wraplength=180,justify='left',bg='white',fg='#64748b').pack(anchor='w',pady=18)
        main=tk.Frame(body,bg='white',padx=18,pady=18); main.pack(side='left',fill='both',expand=True)
        self.name=tk.Label(main,text='',font=('Segoe UI',15,'bold'),bg='white'); self.name.pack(anchor='w')
        tk.Label(main,text='Серый — исходный RR · синий — исправленный · красный — подозрительная точка',bg='white',fg='#64748b').pack(anchor='w',pady=8)
        bar=tk.Frame(main,bg='white'); bar.pack(fill='x')
        ttk.Button(bar,text='◀ Назад',command=lambda:self.move(-1)).pack(side='left'); self.counter=tk.Label(bar,bg='white'); self.counter.pack(side='left',padx=12); ttk.Button(bar,text='Вперёд ▶',command=lambda:self.move(1)).pack(side='left')
        self.canvas=tk.Canvas(main,bg='white',highlightbackground='#e2e8f0',highlightthickness=1,height=260); self.canvas.pack(fill='both',expand=True,pady=12); self.canvas.bind('<Configure>',lambda e:self.draw())
        self.table=ttk.Treeview(main,columns=('time','rr','corrected','flag'),show='headings',height=6)
        for key,title in [('time','Время, с'),('rr','Исходный RR, мс'),('corrected','Исправленный RR, мс'),('flag','Подозрительная точка')]: self.table.heading(key,text=title); self.table.column(key,width=100)
        self.table.pack(fill='x'); self.table.bind('<<TreeviewSelect>>',self.select)
        tk.Label(main,text='Исследовательский алгоритм: не предназначен для диагностики.',bg='white',fg='#64748b').pack(anchor='w',pady=8)
        if self.records['values']: self.records.current(0); self.choose()
    def choose(self,event=None): self.load(DATA/self.records.get())
    def open(self):
        p=filedialog.askopenfilename(filetypes=[('XML','*.xml')])
        if p: self.load(p)
    def load(self,path):
        try: d=analyze(path)
        except (OSError,ValueError,TypeError,ET.ParseError,struct.error) as e: messagebox.showerror('Ошибка',str(e)); return
        self.data=d; self.offset=0; t,rr,flags,c=d; self.name.config(text=Path(path).name)
        self.metrics.config(text=f'RR-интервалов: {len(rr)}     Подозрительных: {sum(flags)}     Без исправления: {sum(v is None for v in c)}')
        self.table.delete(*self.table.get_children())
        for i in range(len(t)):
            self.table.insert('', 'end',iid=str(i),values=(f'{t[i]:.3f}',f'{rr[i]:.1f}',f'{c[i]:.1f}' if c[i] is not None else '—','Да' if flags[i] else ''))
        self.draw()
    def select(self,event):
        selected=self.table.selection()
        if selected:
            i=int(selected[0]); self.offset=max(0,min(i,len(self.data[0])-80)); self.draw()
    def move(self,n):
        if self.data: self.offset=max(0,min(max(0,len(self.data[0])-80),self.offset+n*80)); self.draw()
    def draw(self):
        if not self.data: return
        t,rr,flags,c=self.data; start=self.offset; end=min(len(t),start+80); self.counter.config(text=f'Интервалы {start+1}–{end} / {len(t)}'); canvas=self.canvas; canvas.delete('all')
        w=max(canvas.winfo_width(),100); h=max(canvas.winfo_height(),100); a=t[start]; z=t[end-1]; z=z if z>a else a+1
        values=rr[start:end]+[x for x in c[start:end] if x is not None]; lo=min(values); hi=max(values); pad=(hi-lo)*.15 or 1; lo-=pad; hi+=pad
        X=lambda u:50+(u-a)/(z-a)*(w-65); Y=lambda v:h-25-(v-lo)/(hi-lo)*(h-45)
        for j in range(6):
            y=10+j*(h-35)/5; canvas.create_line(50,y,w-15,y,fill='#e2e8f0'); canvas.create_text(4,y,text=f'{hi-j*(hi-lo)/5:.0f}',anchor='w',fill='#64748b')
        for j in range(start+1,end):
            canvas.create_line(X(t[j-1]),Y(rr[j-1]),X(t[j]),Y(rr[j]),fill='#94a3b8')
            if c[j-1] is not None and c[j] is not None: canvas.create_line(X(t[j-1]),Y(c[j-1]),X(t[j]),Y(c[j]),fill='#0284c7',width=2)
        for j in range(start,end):
            if flags[j]:
                x,y=X(t[j]),Y(rr[j]); canvas.create_oval(x-4,y-4,x+4,y+4,fill='#dc2626',outline='#dc2626')
        canvas.create_text(50,h-8,text=f'{a:.1f} с',anchor='w',fill='#64748b'); canvas.create_text(w-15,h-8,text=f'{z:.1f} с',anchor='e',fill='#64748b')
    def export(self):
        if not self.data: return
        path=filedialog.asksaveasfilename(defaultextension='.csv',filetypes=[('CSV','*.csv')])
        if not path: return
        try:
            with open(path,'w',encoding='utf-8',newline='') as f:
                writer=csv.writer(f); writer.writerow(['time_s','original_rr_ms','corrected_rr_ms','artifact'])
                t,rr,flags,c=self.data
                writer.writerows((f'{t[i]:.6f}',f'{rr[i]:.6f}',f'{c[i]:.6f}' if c[i] is not None else '',int(flags[i])) for i in range(len(t)))
        except OSError as e: messagebox.showerror('Ошибка',str(e))

if __name__=='__main__':
    root=tk.Tk(); App(root); root.mainloop()
