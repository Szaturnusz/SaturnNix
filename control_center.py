"""Low-frequency, on-demand diagnostics dashboard."""
import collections, json, pathlib, platform, threading, queue, time, tkinter as tk
from tkinter import filedialog, messagebox
import customtkinter as ctk
import psutil
from diagnostics import report

class ControlCenter:
    def __init__(self, app):
        self.app=app; self.parent=app.panel; self.samples=collections.deque(maxlen=60); self.results=queue.Queue(); self.busy=False; self.last=0; self.details=[]; self.rows=[]
        self.bg=('#ffffff','#1b2434'); self.inner=('#eef2f8','#222e40'); self.muted=('#475569','#91a2bc')
        header=ctk.CTkFrame(self.parent,fg_color='transparent'); header.pack(fill='x',padx=16,pady=16)
        ctk.CTkLabel(header,text='',image=app.assets.icon('diagnostics',36)).pack(side='left',padx=(0,12))
        titles=ctk.CTkFrame(header,fg_color='transparent'); titles.pack(side='left',fill='x',expand=True)
        self.label(titles,'Rendszerdiagnosztika',26,True).pack(anchor='w'); ctk.CTkLabel(titles,text='SaturnNix System Control Center',text_color=self.muted).pack(anchor='w')
        self.status=ctk.CTkLabel(header,text='…',text_color='#43c8a0'); self.status.pack(side='right')
        grid=ctk.CTkFrame(self.parent,fg_color='transparent'); grid.pack(fill='x',padx=16); grid.grid_columnconfigure((0,1),weight=1)
        self.metrics=[]
        for i,(name,icon,color) in enumerate([('Processzor','▣','#789afa'),('Memória','▤','#a58bfa'),('Tárhely','▱','#43c8b3'),('Hőmérséklet','♨','#f2ad65')]):
            card=ctk.CTkFrame(grid,fg_color=self.bg,corner_radius=14); card.grid(row=i//2,column=i%2,sticky='nsew',padx=4,pady=4)
            self.label(card,name,14,True).pack(anchor='w',padx=14,pady=(10,0)); value=ctk.CTkLabel(card,text='—',font=('Arial',26,'bold'),text_color=color); value.pack(anchor='w',padx=14)
            bar=ctk.CTkProgressBar(card,progress_color=color,height=5); bar.pack(fill='x',padx=14,pady=6); bar.set(0)
            sub=ctk.CTkLabel(card,text=icon,text_color=self.muted); sub.pack(anchor='w',padx=14,pady=(0,8)); self.metrics.append((value,bar,sub))
        card=self.card('Élő rendszerterhelés'); self.graph=tk.Canvas(card,height=145,highlightthickness=0); self.graph.pack(fill='x',padx=12,pady=8)
        ctk.CTkLabel(card,text='60 s                                      CPU  /  RAM                                      LIVE',text_color=self.muted).pack(pady=(0,8))
        card=self.card('Rendszerinformációk')
        try: osname=platform.freedesktop_os_release().get('PRETTY_NAME',platform.system())
        except (OSError,AttributeError): osname=platform.system()
        for key,value in [('Operációs rendszer',osname),('Architektúra',platform.machine()),('Alkalmazás','SaturnNix Audio Studio'),('Verzió','4.1.3'),('Kiadás','Free Edition'),('Fejlesztő','Szaturnusz')]:
            row=ctk.CTkFrame(card,fg_color='transparent'); row.pack(fill='x',padx=14,pady=3); self.label(row,key).pack(side='left'); ctk.CTkLabel(row,text=value).pack(side='right')
        card=self.card('Motorok és függőségek'); filters=ctk.CTkFrame(card,fg_color='transparent'); filters.pack(fill='x',padx=12)
        for key,kind in [('Összes','all'),('Hangmotorok','audio'),('Könyvtárak','lib')]: self.button(filters,key,lambda k=kind:self.filter(k)).pack(side='left',expand=True,fill='x',padx=3)
        self.dep=ctk.CTkFrame(card,fg_color='transparent'); self.dep.pack(fill='x',padx=12,pady=8); self.kind='all'
        card=self.card('Karbantartási központ')
        for title,desc,button,action in [('Teljes rendszerellenőrzés','Motorok és függőségek ellenőrzése','Indítás',self.scan),('yt-dlp frissítése','Letöltőmotor karbantartása','Frissítés',self.update),('Alkalmazásfrissítés','Új GitHub-kiadások keresése','Ellenőrzés',self.release),('Diagnosztikai jelentés','Rendszerinformációk exportálása','Exportálás',self.export)]:
            row=ctk.CTkFrame(card,fg_color=self.inner,corner_radius=9); row.pack(fill='x',padx=12,pady=4); text=ctk.CTkFrame(row,fg_color='transparent'); text.pack(side='left',fill='x',expand=True,padx=10,pady=6); self.label(text,title,14,True).pack(anchor='w'); self.label(text,desc,11).pack(anchor='w'); self.button(row,button,action).pack(side='right',padx=8)
        card=self.card('Rendszernapló'); self.log=ctk.CTkTextbox(card,height=110,fg_color=('#e8edf5','#0d121c')); self.log.pack(fill='x',padx=12,pady=8); self.log.configure(state='disabled'); self.scan()
    def label(self,parent,key,size=13,bold=False):
        return self.app.localized(ctk.CTkLabel(parent,text=self.app.tr(key),font=('Arial',size,'bold' if bold else 'normal')),'text',key)
    def button(self,parent,key,action):
        return self.app.localized(ctk.CTkButton(parent,text=self.app.tr(key),command=action,fg_color='#3659a7',width=100),'text',key)
    def card(self,title):
        card=ctk.CTkFrame(self.parent,fg_color=self.bg,corner_radius=14); card.pack(fill='x',padx=16,pady=7); self.label(card,title,16,True).pack(anchor='w',padx=14,pady=10); return card
    def run(self,kind,fn):
        if self.busy:return
        self.busy=True
        def work():
            try:self.results.put((kind,fn()))
            except Exception as exc:self.results.put(('log',str(exc)))
        threading.Thread(target=work,daemon=True).start()
    def scan(self):self.run('scan',report);self.app.start_dependency_check()
    def update(self):
        if messagebox.askyesno('yt-dlp',self.app.tr('A yt-dlp frissítése a PyPI csomagtárból? A módosítás újraindítás után érvényes.')):
            from update_engine import update
            self.run('log',lambda: (update(lambda m:None),'Újraindítás szükséges')[1])
    def release(self):
        from release_check import check
        self.run('log',lambda:check() or 'Nincs újabb kiadás')
    def export(self):
        path=filedialog.asksaveasfilename(parent=self.app,defaultextension='.txt',filetypes=[(self.app.tr('Szöveg'),'*.txt'),('JSON','*.json')]);
        if path:
            try:pathlib.Path(path).write_text(json.dumps({'components':self.details,'samples':list(self.samples)},indent=2) if path.endswith('.json') else '\n'.join(self.details),encoding='utf-8')
            except OSError as exc:self.append(str(exc))
    def append(self,text):
        self.log.configure(state='normal'); self.log.insert('end',self.app.tr(str(text))+'\n'); self.log.see('end'); self.log.configure(state='disabled')
    def filter(self,kind):
        self.kind=kind
        for w in self.dep.winfo_children():w.destroy()
        for line in self.details:
            name,_,version=line.partition(':'); audio=name.lower() in ('ffmpeg','ffprobe','python-vlc','yt-dlp','shazamio')
            if name=='OS' or (kind!='all' and audio!=(kind=='audio')):continue
            row=ctk.CTkFrame(self.dep,fg_color=self.inner,corner_radius=8); row.pack(fill='x',pady=3); ctk.CTkLabel(row,text=name+'  ·  '+version.strip(),wraplength=430,justify='left').pack(side='left',padx=10,pady=7); ok=version.strip() not in ('missing','failed'); ctk.CTkLabel(row,text='✓' if ok else '!',text_color='#43c8a0' if ok else '#ef8354').pack(side='right',padx=10)
    def tick(self,cpu,ram):
        while not self.results.empty():
            kind,data=self.results.get_nowait(); self.busy=False
            if kind=='scan':
                self.details=data.splitlines(); self.filter(self.kind); self.status.configure(text='✓' if not any(x.endswith((': missing',': failed')) for x in self.details) else '!'); self.append(data)
            else:self.append(data)
        now=time.monotonic()
        if now-self.last<1:return
        if now-self.last>3:self.samples.clear()
        self.last=now; self.samples.append((cpu,ram)); mem=psutil.virtual_memory(); disk=psutil.disk_usage(str(pathlib.Path.home())); temp=None
        try:
            sensors=psutil.sensors_temperatures(); readings=[x.current for group in sensors.values() for x in group if x.current is not None]; temp=max(readings,default=None)
        except (AttributeError,OSError):pass
        for (value,bar,sub),(v,p,s) in zip(self.metrics,[(f'{cpu:.1f}%',cpu,platform.processor() or platform.machine()),(f'{ram:.1f}%',ram,f'{mem.used/2**30:.1f} / {mem.total/2**30:.1f} GB'),(f'{disk.percent:.1f}%',disk.percent,f'{disk.free/2**30:.1f} GB '+self.app.tr('Szabad')),(f'{temp:.1f} °C' if temp is not None else '—',temp or 0,self.app.tr('Érzékelő') if temp is not None else self.app.tr('Nem elérhető'))]):
            value.configure(text=v); bar.set(max(0,min(1,p/100))); sub.configure(text=s)
        c=self.graph; w=max(100,c.winfo_width()); h=145; dark=ctk.get_appearance_mode()=='Dark'; c.configure(bg='#1b2434' if dark else '#ffffff'); c.delete('all')
        for p in (0,25,50,75,100):
            y=10+(100-p)*1.25; c.create_line(32,y,w-8,y,fill='#344157' if dark else '#dce3ee',dash=(3,4)); c.create_text(15,y,text=f'{p}%',fill='#91a2bc',font=('Arial',8))
        for i,color in enumerate(('#789afa','#a58bfa')):
            points=[(32+(w-40)*j/59,10+(100-v[i])*1.25) for j,v in enumerate(self.samples)]
            if len(points)>1:c.create_line(*[n for pair in points for n in pair],fill=color,width=2)
