import customtkinter as ctk
from settings import DEFAULTS, save
from localization import LANGUAGES
from tkinter import messagebox

class SettingsCenter:
    def __init__(self, app):
        self.app=app; self.draft=dict(app.config); self.active='Általános'
        self.bg=('#ffffff','#101b2d'); self.rowbg=('#edf2f9','#18263a'); self.border=('#cbd5e1','#2b405e'); self.muted=('#475569','#aabbd2')
        h=ctk.CTkFrame(app.panel,fg_color='transparent'); h.pack(fill='x',padx=12,pady=12)
        ctk.CTkLabel(h,text='',image=app.assets.icon('settings',38),width=62,height=62,fg_color=('#dce6fa','#20365d'),corner_radius=16).pack(side='left',padx=(0,12))
        t=ctk.CTkFrame(h,fg_color='transparent'); t.pack(side='left',fill='x',expand=True)
        app.localized(self.label(t,'Beállítások',26,True),'text','Beállítások').pack(anchor='w'); subtitle=app.localized(self.label(t,'Megjelenés, működés, letöltés és rendszerbeállítások',12),'text','Megjelenés, működés, letöltés és rendszerbeállítások');subtitle.configure(wraplength=250,justify='left');subtitle.pack(anchor='w')
        ctk.CTkLabel(h,text='★ FREE EDITION',fg_color=('#dce6fa','#233650'),corner_radius=16,width=125,height=34).pack(side='right')
        body=ctk.CTkFrame(app.panel,fg_color='transparent'); body.pack(fill='both',expand=True,padx=12,pady=(0,12))
        nav=ctk.CTkFrame(body,fg_color=self.bg,border_width=1,border_color=self.border,corner_radius=16); nav.pack(side='top',fill='x',pady=(0,5)); self.buttons={}; self.static=[]
        for name,icon in [('Általános','⌂'),('Adatvédelem','◇'),('Névjegy','ⓘ')]:
            b=ctk.CTkButton(nav,text=icon+'   '+app.tr(name),anchor='center',width=100,height=36,fg_color='transparent',text_color=('#172033','#e2e8f0'),command=lambda n=name:self.show(n)); b.pack(side='left',fill='x',expand=True,padx=4,pady=5); self.buttons[name]=b; self.static.append((b,icon+"   ",name))
        self.panel=ctk.CTkFrame(body,fg_color=self.bg,border_width=1,border_color=self.border,corner_radius=16); self.panel.pack(side='top',fill='both',expand=True)
        self.content=ctk.CTkFrame(self.panel,fg_color='transparent'); self.content.pack(fill='both',expand=True,padx=10,pady=8)
        footer=ctk.CTkFrame(self.panel,fg_color=self.rowbg); footer.pack(fill='x',padx=10,pady=10)
        self.footer_reset=ctk.CTkButton(footer,text='↶ '+app.tr('Alapértelmezett értékek'),fg_color='#334761',command=self.reset); footer.grid_columnconfigure((0,1),weight=1); self.footer_reset.grid(row=1,column=0,columnspan=2,sticky='ew',padx=5,pady=(0,8)); self.static.append((self.footer_reset,'↶ ','Alapértelmezett értékek'))
        self.footer_save=ctk.CTkButton(footer,text='✓ '+app.tr('Beállítások mentése'),fg_color='#315bc4',command=self.apply); self.footer_save.grid(row=0,column=1,sticky='ew',padx=5,pady=8); self.static.append((self.footer_save,'✓ ','Beállítások mentése'))
        self.footer_cancel=ctk.CTkButton(footer,text='× '+app.tr('Mégse'),fg_color='#334761',width=75,command=self.cancel); self.footer_cancel.grid(row=0,column=0,sticky='ew',padx=5,pady=8); self.static.append((self.footer_cancel,'× ','Mégse'))
        self.show(self.active)
    def label(self,parent,text,size=13,bold=False):
        return ctk.CTkLabel(parent,text=self.app.tr(text),font=('Arial',size,'bold' if bold else 'normal'),text_color=('#172033','#e7efff') if bold else self.muted,anchor='w',justify='left')
    def row(self,title,desc,icon):
        r=ctk.CTkFrame(self.content,fg_color=self.rowbg,border_width=1,border_color=self.border,corner_radius=10); r.pack(fill='x',pady=4)
        ctk.CTkLabel(r,text=icon,font=('Arial',24),text_color='#759bfa',width=42).pack(side='left',padx=6)
        t=ctk.CTkFrame(r,fg_color='transparent'); t.pack(side='left',fill='x',expand=True,pady=6)
        title_label=self.label(t,title,14,True);title_label.configure(wraplength=260);title_label.pack(anchor='w');desc_label=self.label(t,desc,11);desc_label.configure(wraplength=260);desc_label.pack(anchor='w');return r
    def option(self,title,desc,icon,key,values,display=None):
        r=self.row(title,desc,icon); mapping=display or {str(v):v for v in values}; m=ctk.CTkOptionMenu(r,values=list(mapping),width=120,fg_color='#17466e',button_color='#123653',command=lambda v:self.draft.update({key:mapping[v]})); m.set(next(k for k,v in mapping.items() if v==self.draft[key])); m.pack(side='right',padx=10)
    def switch(self,title,desc,key):
        r=self.row(title,desc,'◇'); s=ctk.CTkSwitch(r,text='',width=40,command=lambda:self.draft.update({key:bool(s.get())})); s.pack(side='right',padx=10); s.select() if self.draft[key] else s.deselect()
    def show(self,name):
        self.active=name
        for widget,prefix,key in self.static: widget.configure(text=prefix+self.app.tr(key))
        for k,b in self.buttons.items(): b.configure(fg_color=('#c7d9fa','#2d51ae') if k==name else 'transparent')
        for w in self.content.winfo_children(): w.destroy()
        self.label(self.content,'Általános beállítások' if name=='Általános' else name,22,True).pack(anchor='w',pady=(4,8))
        if name=='Általános': self.option('Nyelv','A felület nyelvének kiválasztása','◎','language',[],{v:k for k,v in LANGUAGES.items()})
        if name=='Általános':
            r=self.row('Megjelenés','Az alkalmazás színvilága','◉'); mapping={self.app.tr('Világos'):'Light',self.app.tr('Sötét'):'Dark',self.app.tr('Rendszer'):'System'}; s=ctk.CTkSegmentedButton(r,values=list(mapping),command=lambda v:self.draft.update(theme=mapping[v]),selected_color='#315bc4'); s.set(next(k for k,v in mapping.items() if v==self.draft['theme'])); s.pack(side='right',padx=8)
        if name=='Általános':
            self.option('FFmpeg szálak','Konvertálás párhuzamos feldolgozása','▣','threads',range(1,5)); self.option('Letöltési töredékek','Párhuzamos letöltési töredékek','▤','fragments',range(1,5))
        if name=='Általános':
            r=self.row('Alapértelmezett mentési mappa','A letöltött és konvertált fájlok helye','▱'); ctk.CTkButton(r,text=self.app.tr('Mappa módosítása'),width=120,command=self.pick).pack(side='right',padx=8); self.label(self.content,self.draft['folder'],11).pack(anchor='w',padx=12)
        if name=='Általános':
            self.label(self.content,'További beállítások',15,True).pack(anchor='w',pady=(8,2)); self.switch('Automatikus lejátszás','Kiválasztott fájl azonnali lejátszása','autoplay'); self.switch('Értesítések','Feldolgozás befejezésének jelzése','notifications'); self.switch('Mini lejátszó indítása','Mini lejátszó megnyitása indításkor','mini_start'); self.switch('Utolsó munkamenet visszaállítása','Utolsó kiválasztott zeneszám betöltése','restore_session'); self.switch('Automatikus frissítéskeresés','Napi ellenőrzés a hivatalos GitHub-kiadásokhoz.','auto_update')
        if name=='Adatvédelem': self.label(self.content,'Az online zenefelismerés hangadatot küldhet. A konvertálóban külön engedélyezhető.',13).pack(anchor='w')
        if name=='Névjegy': self.label(self.content,'SaturnNix Audio Studio 4.1.3 • Free Edition',16,True).pack(anchor='w'); self.label(self.content,self.app.tr('Fejlesztő')+': Szaturnusz').pack(anchor='w')
    def pick(self):
        from modern_picker import choose
        p=choose(self.app,directory=True)
        if p: self.draft['folder']=p; self.show(self.active)
    def reset(self): self.draft=dict(DEFAULTS); self.show(self.active)
    def cancel(self): self.draft=dict(self.app.config); self.show(self.active)
    def apply(self):
        a=self.app; a.config.update({k:v for k,v in self.draft.items() if k in ('language','theme','threads','fragments','folder','autoplay','notifications','mini_start','restore_session','auto_update')}); a.folder=a.config['folder']; save(a.config_path,a.config); a.set_theme(a.config['theme']); a.set_language(LANGUAGES[a.config['language']]); [w.configure(text=a.folder) for w in a.folder_labels if w.winfo_exists()]; self.show(self.active)
        if a.config['auto_update']: a.after(100,a.maybe_check_updates)
        else: a.update_notice.pack_forget()
