import customtkinter as ctk
import tkinter.filedialog as fd
import tkinter as tk
from tkinter import messagebox
import threading, queue, pathlib, sqlite3, time, os, sys, subprocess
import psutil
from player import Player
from studio_assets import Assets
from localization import LANGUAGES, translate
from settings import load, save
from engine import convert, download, FORMATS, supported_url, BITRATES, COMPRESSED, SAMPLE_RATES, BITRATES_BY_FORMAT
from job_queue import DurableQueue
from diagnostics_helpers import error_category, safe_error
class AdaptivePanel(ctk.CTkFrame):
    """One canvas per page; no global wheel bindings from CTkScrollableFrame."""
    def __init__(self, master, **kwargs):
        super().__init__(master, corner_radius=0, **kwargs)
        self.canvas=tk.Canvas(self, highlightthickness=0, bd=0, yscrollincrement=8,bg="#101522" if ctk.get_appearance_mode()=="Dark" else "#f4f6fb")
        self.canvas.pack(side='left',fill='both',expand=True)
        self.bar=ctk.CTkScrollbar(self,command=self.canvas.yview)
        self.content=ctk.CTkFrame(self.canvas,corner_radius=0,fg_color=('#f4f6fb','#101522'))
        self.window=self.canvas.create_window(0,0,anchor='nw',window=self.content)
        self.canvas.configure(yscrollcommand=self.bar.set)
        self.content.bind('<Configure>',self.sync,add='+')
        self.canvas.bind('<Configure>',self.sync,add='+')
        self.overflow=False
        self.sync()
    def sync(self,event=None):
        width=max(1,self.canvas.winfo_width())
        self.canvas.itemconfigure(self.window,width=width)
        height=self.content.winfo_reqheight()
        self.canvas.configure(scrollregion=(0,0,width,height),bg='#101522' if ctk.get_appearance_mode()=='Dark' else '#f4f6fb')
        self.overflow=height>self.canvas.winfo_height()+1
        if self.overflow:
            if not self.bar.winfo_manager(): self.bar.pack(side='right',fill='y',before=self.canvas)
        else:
            self.bar.pack_forget(); self.canvas.yview_moveto(0)

class LibraryPanel(AdaptivePanel):
    """Keep player chrome fixed when space allows; scroll the whole page on short windows."""
    def __init__(self, master, **kwargs):
        self.track_list=None
        super().__init__(master,**kwargs)
    def sync(self,event=None):
        super().sync(event)
        if self.track_list is not None:
            current=self.track_list.winfo_reqheight()
            chrome=max(0,self.content.winfo_reqheight()-current)
            target=max(180,min(500,self.canvas.winfo_height()-chrome-4))
            if abs(current-target)>3:self.track_list.configure(height=target)
            self.track_list.sync()

class App(ctk.CTk):
    def __init__(self,data_dir=None,test_mode=False):
        super().__init__(className="SaturnNix"); self.test_mode=bool(test_mode); self.panel_install_allowed=data_dir is None; self.panel_artwork=None; self.responsive_mode=None; self.player_art_size=220
        if self.test_mode:self.withdraw();self.overrideredirect(True);self.attributes('-alpha',0.0)
        self._set_app_icon(); self.assets=Assets(); self.track_rows={}; self.title('SaturnNix Audio Studio 4.1.3'); self.geometry('1180x800'); self.minsize(780,600); ctk.set_default_color_theme('blue'); self.localized_widgets=[]; self.draft={}; self.nav={}; self.eq_values=[0.0]*10; self.eq_preamp=0; self.eq_enabled=True; self.eq_safe=True; self.eq_pending=None; self.volume_value=100; self.current_page=None; self.logs=[]; self.pages={}; self.folder_labels=[]
        self.player=None; self.selected=None; self.playing_path=None; self.track_paths=[]; self.repeat_track=False; self.shuffle_tracks=False; self.metadata_cache={}; self.seek_drag=False; self.protocol('WM_DELETE_WINDOW',self.close_app); self.events=queue.Queue(); self.cancel=threading.Event(); self.shutdown=threading.Event(); self.queue_run=threading.Event(); self.progress_state=(0.0, "Készen áll"); self.estimate_state=None; self.media=None; self.mini=None; self.dependency_state=None; self.dependency_busy=False; self.active_job_progress={}; self.next_plan=None; self.next_probe=0; self.main_clock=None; self.selected_media={}; self.playing_media={}; self.folder=str(pathlib.Path.home()/'Downloads'/'YT_Music'); self.local=None
        data=pathlib.Path(data_dir) if data_dir is not None else pathlib.Path.home()/'.ytdownmp3'; data.mkdir(parents=True,exist_ok=True)
        try: self.jobs=DurableQueue(data/'jobs-v1.json')
        except (OSError,RuntimeError) as exc:
            messagebox.showwarning('SaturnNix Audio Studio',str(exc),parent=self); self.destroy(); raise SystemExit(0)
        self.config_path=data/'settings.json'; self.config=load(self.config_path); self.folder=self.config['folder']; self.volume_value=self.config['volume']; self.repeat_track=self.config['repeat_track']; self.shuffle_tracks=self.config['shuffle_tracks']; self.resume_target=(self.config['last_track'],self.config['last_position_ms']) if self.config['last_position_ms'] else None; self.pending_seek=None; self.last_checkpoint=time.monotonic(); self.queue_run.set() if not self.jobs.restored else self.queue_run.clear(); ctk.set_appearance_mode(self.config['theme']); self.db=sqlite3.connect(data/'history.db'); self.db.execute('CREATE TABLE IF NOT EXISTS history (created TEXT, path TEXT)'); self.db.commit()
        self.configure(fg_color=('#eef2f7','#101522')); self.grid_columnconfigure(1,weight=1); self.grid_rowconfigure(0,weight=1)
        side=ctk.CTkFrame(self,width=220,corner_radius=0,fg_color=('#e2e8f0','#171e2e')); side.grid(row=0,column=0,sticky='ns',padx=8,pady=8); self.sidebar=side
        from PIL import Image
        self.brand_icon=ctk.CTkImage(Image.open(pathlib.Path(__file__).with_name('app_icon.png')),size=(64,64))
        self.brand_art=ctk.CTkLabel(side,text='',image=self.brand_icon);self.brand_art.pack(pady=(18,0))
        ctk.CTkLabel(side,text='SaturnNix',font=('Arial',24,'bold')).pack(pady=(8,2)); ctk.CTkLabel(side,text='AUDIO STUDIO  /  4.1',text_color=('#475569','#94a3b8')).pack(pady=(0,24))
        for label,fn in [('Konvertáló',self.show_converter),('Médiakönyvtár',self.history),('Equalizer',self.equalizer),('Beállítások',self.settings_page),('Diagnosztika',self.diagnostics)]: self.nav[label]=self.localized(ctk.CTkButton(side,text=self.tr(label),image=self.assets.icon({'Konvertáló':'download','Médiakönyvtár':'library','Equalizer':'equalizer','Könyvtáreszközök':'tools','Beállítások':'settings','Diagnosztika':'diagnostics'}[label]),compound='left',font=('Arial',14),command=lambda f=fn,k=label:self.navigate(k,f),anchor='w',height=40,width=190,fg_color='transparent',text_color=('#172033','#e2e8f0'),hover_color=('#cbd5e1','#334155')), 'text', label); self.nav[label].pack(padx=12,pady=3)
        self.mini_button=self.localized(ctk.CTkButton(side,text=self.tr('Mini lejátszó'),image=self.assets.icon('play',18),compound='left',command=self.mini_player,width=190,height=34,fg_color='#4268c5'),'text','Mini lejátszó'); self.mini_button.pack(padx=12,pady=(8,2))
        self.dependency_notice=ctk.CTkButton(side,text=self.tr('Függőségek ellenőrzése'),command=self.show_dependencies,width=190,fg_color='#475569'); self.dependency_notice.pack(padx=12,pady=8)
        self.update_notice=ctk.CTkButton(side,text='',command=self.open_releases,width=190,fg_color='#4566c4'); self.available_update=None
        self.stats=ctk.CTkLabel(side,text=''); self.stats.pack(side='bottom',pady=20)
        self.page_host=ctk.CTkFrame(self,corner_radius=0,fg_color=('#f4f6fb','#101522')); self.page_host.grid(row=0,column=1,sticky='nsew',padx=12,pady=12); self.page_host.grid_rowconfigure(0,weight=1); self.page_host.grid_columnconfigure(0,weight=1); self.bind_all('<MouseWheel>',self.scroll_page); self.bind_all('<Button-4>',self.scroll_page); self.bind_all('<Button-5>',self.scroll_page); self.navigate('Konvertáló',self.show_converter); self.after(200,self.poll); self.worker=threading.Thread(target=self.work,daemon=True); self.worker.start(); self.after_idle(self.restore_settings_session); self.after_idle(self.show_queue_notice); self.bind_media_shortcuts(); self.after(100,self.playback_tick)
        if not self.test_mode:self.after_idle(self.start_media); self.after_idle(self.start_cinnamon_panel); self.after(1800,self.maybe_check_updates); self.after(800,self.start_dependency_check)
        self.bind('<Configure>',self.resize_layout,add='+');self.after_idle(self.resize_layout)
    def resize_layout(self,event=None):
        if event is not None and event.widget is not self:return
        if self.shutdown.is_set():return
        width=self.winfo_width();height=self.winfo_height()
        if width<100 or height<100:return
        compact_width=width<1000;compact_height=height<720
        mode=(compact_width,compact_height,'Médiakönyvtár' in self.pages)
        if mode==self.responsive_mode:return
        self.responsive_mode=mode
        nav_width=158 if compact_width else 190
        self.sidebar.configure(width=nav_width+24)
        self.brand_icon.configure(size=(48,48) if compact_height else (64,64))
        self.brand_art.pack_configure(pady=(8 if compact_height else 18,0))
        for button in self.nav.values():
            button.configure(width=nav_width,height=34 if compact_height else 40,font=('Arial',12 if compact_width else 14));button.pack_configure(padx=8 if compact_width else 12,pady=2 if compact_height else 3)
        for button in (self.dependency_notice,self.update_notice,self.mini_button):button.configure(width=nav_width,height=32)
        self.stats.pack_configure(pady=8 if compact_height else 20)
        if hasattr(self,'formats_frame'):
            columns=3 if compact_width else 4
            for i,button in enumerate(self.format_buttons.values()):button.grid_configure(row=i//columns,column=i%columns)
            for i in range(4):self.formats_frame.grid_columnconfigure(i,weight=1 if i<columns else 0,uniform='formats' if i<columns else '')
        if hasattr(self,'player_art_frame'):
            size=150 if compact_height else 220;self.player_art_size=size
            self.player_art_frame.configure(width=size,height=size);self.player_info.configure(height=190 if compact_height else 250)
            self.player_top.pack_configure(pady=5 if compact_height else 12)
            self.track_label.configure(font=('Arial',20 if compact_height else 24,'bold'),height=48 if compact_height else 62)
            self.artist_label.place_configure(y=75 if compact_height else 91)
            self.album_label.place_configure(y=97 if compact_height else 116)
            self.format_label.place_configure(y=120 if compact_height else 143)
            self.spectrum_canvas.place_configure(y=151 if compact_height else 180,height=33 if compact_height else 60)
            if getattr(self,'track_art',None):self.track_art.configure(size=(size,size))
            if self.current_page=='Médiakönyvtár':self.after_idle(self.viewport.sync)
    def start_dependency_check(self):
        if self.shutdown.is_set() or self.dependency_busy:return
        self.dependency_busy=True
        def worker():
            try:
                from diagnostics import preflight
                self.events.put(('dependencies',preflight()))
            except Exception:
                self.events.put(('dependencies',[]))
        threading.Thread(target=worker,daemon=True).start()
    def show_dependencies(self):
        if self.dependency_state is None:
            self.start_dependency_check();return
        from diagnostics import repair_hint
        rows=self.dependency_state
        lines=[('✓ ' if ok else '✗ ')+name+(f' ({self.tr("Opcionális")})' if not required else '') for name,ok,required in rows]
        hint=repair_hint(rows)
        if hint: lines.extend(['',self.tr('Javasolt javítás:'),hint])
        if any(not ok and required for _,ok,required in rows) and not hint:lines.extend(['',self.tr('Ellenőrizd a függőségeket a Diagnosztika alatt.')])
        messagebox.showinfo(self.tr('Függőségek ellenőrzése'),'\n'.join(lines) or self.tr('Ellenőrzés sikertelen'),parent=self)
        self.start_dependency_check()
    def maybe_check_updates(self):
        if self.test_mode or self.shutdown.is_set() or not self.config.get('auto_update'):return
        from release_check import check,check_due
        now=int(time.time())
        if not check_due(self.config.get('last_update_check',0),now):return
        self.config['last_update_check']=now
        try:save(self.config_path,self.config)
        except OSError:pass
        def worker():
            try: self.events.put(('release_auto',check()))
            except Exception: pass
        threading.Thread(target=worker,daemon=True).start()
    def open_releases(self):
        from release_check import RELEASES_PAGE
        import webbrowser
        webbrowser.open_new_tab(RELEASES_PAGE)
    def start_media(self):
        if not sys.platform.startswith('linux') or not os.environ.get('DBUS_SESSION_BUS_ADDRESS'):return
        try:
            from mpris_control import MediaBridge
            self.media=MediaBridge(self.events)
        except (ImportError,OSError,RuntimeError):self.media=None
    def start_cinnamon_panel(self):
        if not self.panel_install_allowed or self.shutdown.is_set():return
        if not sys.platform.startswith('linux') or 'cinnamon' not in os.environ.get('XDG_CURRENT_DESKTOP','').lower():return
        def worker():
            try:
                from panel_install import install_panel
                install_panel(self.config_path.parent/'cinnamon-panel-installed')
            except Exception:
                pass
        threading.Thread(target=worker,daemon=True).start()
    def bind_media_shortcuts(self):
        actions={'<Control-Shift-M>':('mini',None),'<Control-space>':('toggle',None),'<Control-Right>':('next',None),'<Control-Left>':('previous',None),'<Control-Up>':('volume_delta',5),'<Control-Down>':('volume_delta',-5),'<Control-m>':('mute',None),'<Control-Shift-S>':('stop',None),'<Control-Shift-Left>':('relative_seek',-5),'<Control-Shift-Right>':('relative_seek',5)}
        for key,(action,value) in actions.items():
            def handler(event,a=action,v=value):
                if event.widget.winfo_class() in ('Entry','TEntry','Text','Spinbox','TCombobox'):return None
                self.action(lambda:self.media_action(a,v));return 'break'
            try:self.bind_all(key,handler,add='+')
            except tk.TclError:pass
    def media_action(self,action,value):
        if action=='raise':self.restore_main();return
        if action=='mini':self.mini_player();return
        if action=='exit':self.exit_app();return
        p=self.player.player if self.player else None
        state=p.get_state() if p else None
        if action in ('toggle','play','pause'):
            if p and self.playing_path and state in (self.player.vlc.State.Playing,self.player.vlc.State.Paused):
                if action=='toggle' or (action=='play' and state==self.player.vlc.State.Paused) or (action=='pause' and state==self.player.vlc.State.Playing):self.player.pause()
            elif action!='pause':
                if self.selected:self.play_track(self.selected)
                elif self.track_paths:self.step_track(1)
        elif action=='next':self.step_track(1)
        elif action=='previous':self.step_track(-1)
        elif action=='stop':self.stop_track()
        elif action=='mute':self.toggle_mute()
        elif action=='volume':self.set_volume(value)
        elif action=='volume_delta':self.set_volume(self.volume_value+value)
        elif action in ('repeat','shuffle'):
            attr='repeat_track' if action=='repeat' else 'shuffle_tracks'
            setattr(self,attr,bool(value));self.config[attr]=bool(value)
        elif action in ('seek_us','relative_seek') and p and self.playing_path:
            length=p.get_length()
            if length>0:
                position=value/1000 if action=='seek_us' else p.get_time()+value*1000
                self.seek_track(max(0,min(1,position/length)))
    def update_media(self,seeked=None):
        if not self.media:return
        try:
            from tray_control import media_snapshot as snapshot
            path=self.playing_path or self.selected or ''
            meta=self.playing_media if self.playing_path else self.selected_media
            p=self.player.player if self.player and self.playing_path else None
            status='Stopped';position=0;length=0
            if p:
                state=p.get_state()
                if state==self.player.vlc.State.Playing:status='Playing'
                elif state==self.player.vlc.State.Paused:status='Paused'
                position=max(0,p.get_time());length=max(0,p.get_length())
            state=snapshot(path,str(meta.get('title','')),str(meta.get('artist','')),str(meta.get('album','')),status,position,length,self.volume_value,self.repeat_track,self.shuffle_tracks,bool(self.track_paths))
            if self.media:
                state['art_url']=meta.get('art_url','')
                self.media.update(state,seeked)
        except Exception:pass
    def show_queue_notice(self):
        if self.jobs.warning: messagebox.showwarning('SaturnNix Audio Studio',self.tr(self.jobs.warning),parent=self)
        if self.jobs.restored: self.log.insert('end',self.tr('A mentett várólista betöltve. Folytatás előtt ellenőrizd a feladatokat.')+'\n')
    def restore_settings_session(self):
        path=self.config.get('last_track','')
        if self.config['restore_session'] and path and pathlib.Path(path).is_file():
            self.navigate('Médiakönyvtár',self.history); self.select_track(path)
        if self.config['mini_start']:
            self.navigate('Médiakönyvtár',self.history); self.mini_player()
    def _set_app_icon(self):
        try:
            from PIL import Image, ImageTk
            self.app_icon = ImageTk.PhotoImage(Image.open(pathlib.Path(__file__).with_name("app_icon.png")), master=self)
            self.iconphoto(True, self.app_icon)
            self.after(350, lambda: self.iconphoto(True, self.app_icon))
        except Exception as exc:
            print("Application icon:", exc)
    def scroll_page(self,event):
        widget=self.winfo_containing(event.x_root,event.y_root)
        ancestors=[]
        while widget is not None:
            if isinstance(widget,tk.Text):return
            ancestors.append(widget);widget=getattr(widget,'master',None)
        view=self.viewport
        candidates=[view.track_list,view] if isinstance(view,LibraryPanel) else [view]
        delta=-1 if getattr(event,'num',0)==4 else 1 if getattr(event,'num',0)==5 else -1 if event.delta>0 else 1
        for viewport in candidates:
            if viewport is None or not viewport.overflow:continue
            if viewport.content not in ancestors and viewport.canvas not in ancestors:continue
            low,high=viewport.canvas.yview()
            if isinstance(view,LibraryPanel) and viewport is view.track_list and ((delta<0 and low<=0) or (delta>0 and high>=1)):continue
            viewport.canvas.yview_scroll(delta*2,'units');return 'break'
    def localized(self,widget,option,key):
        widget.configure(**{option:self.tr(key)})
        self.localized_widgets.append((widget,option,key))
        return widget
    def tr(self,key): return translate(self.config['language'],key)
    def set_language(self,name):
        self.config['language']=next(k for k,v in LANGUAGES.items() if v==name); save(self.config_path,self.config)
        for widget, option, key in self.localized_widgets:
            if widget.winfo_exists() and not (widget is getattr(self,'track_label',None) and getattr(self,'selected',None)): widget.configure(**{option:self.tr(key)})
        self.localized_widgets = [(w,o,k) for w,o,k in self.localized_widgets if w.winfo_exists()]
        if hasattr(self,'refresh_formats'): self.refresh_formats(); self.job_signature=None
        for page in self.pages.values(): page.sync()
        if hasattr(self,'progress_label'): self.progress_label.configure(text=self.progress_text(self.progress_state))
        if hasattr(self,'estimate_label'):self.estimate_label.configure(text=self.estimate_text(self.estimate_state))
        if self.dependency_state is not None:
            good=bool(self.dependency_state) and all(ok or not required for _,ok,required in self.dependency_state)
            self.dependency_notice.configure(text=self.tr('Függőségek rendben' if good else 'Függőségi hiba'))
        if self.available_update:self.update_notice.configure(text=self.tr('Új kiadás: {version}').format(version=self.available_update))
    def theme(self):
        self.config['theme']='Light' if ctk.get_appearance_mode()=='Dark' else 'Dark'; ctk.set_appearance_mode(self.config['theme']); save(self.config_path,self.config)
    def settings_page(self):
        from settings_center import SettingsCenter
        self.settings_center=SettingsCenter(self)
    def set_theme(self,value):
        self.config['theme']=value; ctk.set_appearance_mode(value); [page.sync() for page in self.pages.values()]; save(self.config_path,self.config)
    def diagnostics(self):
        from control_center import ControlCenter
        self.control_center=ControlCenter(self)
    def set_limit(self,key,value):
        self.config[key]=int(value); save(self.config_path,self.config)
    def clear(self):
        # Pages are built once; navigation does not destroy widgets.
        pass
    def navigate(self,key,fn):
        if key==self.current_page: return
        for k,button in self.nav.items(): button.configure(fg_color=('#bfdbfe','#334b83') if k==key else 'transparent')
        self.current_page=key
        if key not in self.pages:
            page=(LibraryPanel if key=='Médiakönyvtár' else AdaptivePanel)(self.page_host,fg_color=('#f4f6fb','#101522'))
            self.pages[key]=page
            self.viewport=page; self.panel=page.content
            fn()
            page.grid(row=0,column=0,sticky='nsew')
        self.viewport=self.pages[key]; self.panel=self.viewport.content
        self.viewport.tkraise()
        self.after_idle(self.viewport.sync)
        if key=='Equalizer': self.viewport.canvas.yview_moveto(0)
    def section(self,title,subtitle=''):
        self.localized(ctk.CTkLabel(self.panel,text=self.tr(title),font=('Arial',30,'bold')), 'text', title).pack(anchor='w',padx=16,pady=(18,2))
        if subtitle: self.localized(ctk.CTkLabel(self.panel,text=self.tr(subtitle),text_color=('#475569','#94a3b8'),wraplength=550,justify='left'), 'text', subtitle).pack(anchor='w',padx=16,pady=(0,12))
    def card(self):
        frame=ctk.CTkFrame(self.panel,corner_radius=16,fg_color=('#ffffff','#1d2638'),border_width=1,border_color=('#dce3ee','#303d53')); frame.pack(fill='x',padx=16,pady=8); return frame
    def clipboard_menu(self,entry):
        entry=getattr(entry,"_entry",entry)
        menu=tk.Menu(self,tearoff=False)
        for label,event in [('Kivágás','<<Cut>>'),('Másolás','<<Copy>>'),('Beillesztés','<<Paste>>')]:
            menu.add_command(label=self.tr(label),command=lambda e=event:entry.event_generate(e))
        def select_all():
            entry.select_range(0,'end'); entry.icursor('end')
        menu.add_command(label=self.tr('Összes kijelölése'),command=select_all)
        def popup(event):
            for i,key in enumerate(("Kivágás","Másolás","Beillesztés","Összes kijelölése")): menu.entryconfigure(i,label=self.tr(key))
            entry.focus_set()
            try: menu.tk_popup(event.x_root,event.y_root)
            finally: menu.grab_release()
            return 'break'
        entry.bind('<Button-3>',popup); entry.bind('<Control-a>',lambda e:(select_all(),'break')[1])
    def paste_url(self):
        try: value=self.clipboard_get()
        except tk.TclError: return
        self.url.delete(0,'end'); self.url.insert(0,value.strip()); self.url.focus_set()
    def show_converter(self):
        self.clear()
        header=ctk.CTkFrame(self.panel,fg_color='transparent'); header.pack(fill='x',padx=16,pady=14)
        ctk.CTkLabel(header,text='',image=self.assets.icon('equalizer',36),fg_color=('#dce6fa','#263b65'),corner_radius=10,width=56,height=56).pack(side='left',padx=(0,12))
        titles=ctk.CTkFrame(header,fg_color='transparent'); titles.pack(side='left',fill='x',expand=True)
        self.localized(ctk.CTkLabel(titles,text=self.tr('Hangkonvertáló'),font=('Arial',26,'bold')), 'text','Hangkonvertáló').pack(anchor='w')
        ctk.CTkLabel(titles,text='SaturnNix Audio Conversion Studio',text_color=('#475569','#94a3b8')).pack(anchor='w')
        self.localized(ctk.CTkLabel(header,text=self.tr('Készen áll'),fg_color=('#d9eee3','#214638'),corner_radius=8,width=100), 'text','Készen áll').pack(side='right')
        source=ctk.CTkFrame(self.panel,corner_radius=16,fg_color=('#ffffff','#1d2638'),border_width=1,border_color=('#dce3ee','#303d53')); source.pack(fill='x',padx=12,pady=6)
        self.localized(ctk.CTkLabel(source,text=self.tr('01  /  Hangforrás'),font=('Arial',14,'bold')), 'text', '01  /  Hangforrás').pack(anchor='w',padx=16,pady=(12,6))
        line=ctk.CTkFrame(source,fg_color='transparent'); line.pack(fill='x',padx=16,pady=6)
        self.url=self.localized(ctk.CTkEntry(line,placeholder_text=self.tr('YouTube URL vagy helyi fájl'),height=40), 'placeholder_text', 'YouTube URL vagy helyi fájl'); self.url.pack(side='left',fill='x',expand=True)
        self.clipboard_menu(self.url); self.url.bind('<Return>',lambda e:self.add())
        self.localized(ctk.CTkButton(line,text=self.tr('Beillesztés'),image=self.assets.icon('paste'),fg_color='#4566c4',corner_radius=12,width=125,height=40,command=self.paste_url), 'text', 'Beillesztés').pack(side='left',padx=(8,0))
        self.localized(ctk.CTkButton(source,text=self.tr('Helyi hangfájl kiválasztása'),image=self.assets.icon('folder',30),compound='top',height=88,border_width=1,border_color=('#aabbd2','#40506b'),command=self.pick,fg_color=('#e5ebf5','#202b3d'),text_color=('#24354e','#dce5f5')), 'text', 'Helyi hangfájl kiválasztása').pack(fill='x',padx=16,pady=(4,14))
        self.playlist=tk.BooleanVar(value=False)
        self.localized(ctk.CTkCheckBox(source,text=self.tr('Teljes lejátszási lista (max. 50)'),variable=self.playlist), 'text','Teljes lejátszási lista (max. 50)').pack(anchor='w',padx=16,pady=(0,12))
        options=ctk.CTkFrame(self.panel,corner_radius=16,fg_color=('#ffffff','#1d2638'),border_width=1,border_color=('#dce3ee','#303d53')); options.pack(fill='x',padx=12,pady=6)
        self.localized(ctk.CTkLabel(options,text=self.tr('02  /  Hangbeállítások'),font=('Arial',14,'bold')), 'text', '02  /  Hangbeállítások').grid(row=0,column=0,columnspan=2,sticky='w',padx=16,pady=12)
        options.grid_columnconfigure((0,1),weight=1)
        self.fmt=tk.StringVar(value='MP3')
        formats=ctk.CTkFrame(options,fg_color='transparent'); self.formats_frame=formats; formats.grid(row=1,column=0,columnspan=2,sticky='ew',padx=12,pady=6)
        formats.grid_columnconfigure((0,1,2,3),weight=1,uniform='formats')
        self.format_buttons={}
        descriptions={'MP3':'Univerzális','AAC':'Hatékony','M4A':'MPEG-4','WAV':'Tömörítetlen','FLAC':'Veszteségmentes','OGG':'Vorbis','OPUS':'Modern kodek'}
        for i,name in enumerate(("MP3","AAC","M4A","WAV","FLAC","OGG","OPUS")):
            button=ctk.CTkButton(formats,text=name+'\n'+self.tr(descriptions[name]),image=self.assets.icon("library",24),compound="top",height=82,width=80,corner_radius=10,command=lambda n=name:self.fmt.set(n),font=('Arial',13,'bold'))
            button.grid(row=i//4,column=i%4,sticky='ew',padx=4,pady=4); self.format_buttons[name]=button
        quality=ctk.CTkFrame(options,fg_color='transparent'); quality.grid(row=2,column=0,columnspan=2,sticky='ew',padx=16,pady=8)
        quality.grid_columnconfigure((0,1),weight=1)
        bitbox=ctk.CTkFrame(quality,fg_color='transparent'); bitbox.grid(row=0,column=0,sticky='ew',padx=(0,5))
        ratebox=ctk.CTkFrame(quality,fg_color='transparent'); ratebox.grid(row=0,column=1,sticky='ew',padx=(5,0))
        self.localized(ctk.CTkLabel(bitbox,text=self.tr('Bitráta')), 'text','Bitráta').pack(anchor='w')
        self.bitrate=ctk.CTkOptionMenu(bitbox,values=['Auto']+[str(v)+' kbps' for v in BITRATES]); self.bitrate.set('Auto'); self.bitrate.pack(fill='x')
        self.localized(ctk.CTkLabel(ratebox,text=self.tr('Mintavételi frekvencia')), 'text','Mintavételi frekvencia').pack(anchor='w')
        self.sample_rate=ctk.CTkOptionMenu(ratebox,values=['Auto']); self.sample_rate.set('Auto'); self.sample_rate.pack(fill='x')
        depthbox=ctk.CTkFrame(quality,fg_color='transparent');depthbox.grid(row=1,column=0,sticky='ew',padx=(0,5),pady=(7,0))
        channelbox=ctk.CTkFrame(quality,fg_color='transparent');channelbox.grid(row=1,column=1,sticky='ew',padx=(5,0),pady=(7,0))
        self.localized(ctk.CTkLabel(depthbox,text=self.tr('WAV bitmélység')),'text','WAV bitmélység').pack(anchor='w')
        self.wave_bits=ctk.CTkOptionMenu(depthbox,values=['16 bit','24 bit','32 bit']);self.wave_bits.set('16 bit');self.wave_bits.pack(fill='x')
        self.localized(ctk.CTkLabel(channelbox,text=self.tr('Hangcsatornák')),'text','Hangcsatornák').pack(anchor='w')
        self.channels=ctk.CTkOptionMenu(channelbox,values=['Auto','1 (Mono)','2 (Stereo)']);self.channels.set('Auto');self.channels.pack(fill='x')
        def refresh_formats(*_):
            fmt=self.fmt.get(); self.wave_bits.configure(state='normal' if fmt=='WAV' else 'disabled'); rates=['Auto']+[str(v)+' Hz' for v in SAMPLE_RATES[fmt]]
            self.sample_rate.configure(values=rates)
            if self.sample_rate.get() not in rates: self.sample_rate.set('Auto')
            bitrates=['Auto']+[str(v)+' kbps' for v in BITRATES_BY_FORMAT.get(fmt,())]
            self.bitrate.configure(values=bitrates,state='normal' if fmt in COMPRESSED else 'disabled')
            if self.bitrate.get() not in bitrates: self.bitrate.set('Auto')
            for name,button in self.format_buttons.items():
                active=name==self.fmt.get(); button.configure(text=name+'\n'+self.tr(descriptions[name]),fg_color='#4268c5' if active else ('#e5ebf5','#263247'),text_color='#ffffff' if active else ('#24354e','#dce5f5'),hover_color='#5275ca')
        self.refresh_formats=refresh_formats; self.fmt.trace_add('write',refresh_formats); refresh_formats()
        for i,(attr,label) in enumerate([('norm','Hangerő-normalizálás'),('trim','Csend levágása a szélekről'),('rec','Online zenefelismerés (hangadat küldése)'),('sponsor','SponsorBlock – szakaszok eltávolítása'),('artwork','Online borítókép')]):
            row=ctk.CTkFrame(options,fg_color=('#eef2f8','#202b3d'),corner_radius=10); row.grid(row=3+i,column=0,columnspan=2,sticky='ew',padx=16,pady=4)
            ctk.CTkLabel(row,text='',image=self.assets.icon(('equalizer','tools','diagnostics','settings','library')[i],24)).pack(side='left',padx=12)
            labels=ctk.CTkFrame(row,fg_color='transparent'); labels.pack(side='left',fill='x',expand=True,pady=6)
            self.localized(ctk.CTkLabel(labels,text=self.tr(label),font=('Arial',13,'bold'),anchor='w',wraplength=340,justify='left'), 'text',label).pack(anchor='w')
            detail=('Egyenletes hangerő','Üres szakaszok eltávolítása','Hangadat küldése az azonosításhoz','Nem zenei szakaszok eltávolítása','Albumborító automatikus keresése')[i]
            self.localized(ctk.CTkLabel(labels,text=self.tr(detail),text_color=('#475569','#94a3b8'),anchor='w',wraplength=340,justify='left'), 'text',detail).pack(anchor='w')
            w=ctk.CTkSwitch(row,text='',width=40,progress_color='#5479da'); setattr(self,attr,w); w.pack(side='right',padx=12)
        dest=ctk.CTkFrame(self.panel,corner_radius=16,fg_color=('#ffffff','#1d2638'),border_width=1,border_color=('#dce3ee','#303d53')); dest.pack(fill='x',padx=12,pady=6)
        self.localized(ctk.CTkLabel(dest,text=self.tr('03  /  Mentés és feldolgozás'),font=('Arial',14,'bold')), 'text', '03  /  Mentés és feldolgozás').pack(anchor='w',padx=16,pady=10)
        self.folder_label=ctk.CTkLabel(dest,text=self.folder,wraplength=460); self.folder_label.pack(anchor='w',padx=16); self.folder_labels.append(self.folder_label)
        self.localized(ctk.CTkButton(dest,text=self.tr('Célmappa'),command=self.pickfolder), 'text', 'Célmappa').pack(anchor='w',padx=16,pady=6)
        self.localized(ctk.CTkButton(dest,text=self.tr('Hozzáadás a várólistához'),command=self.add,height=48,corner_radius=14,fg_color='#4566c4',hover_color='#3458a8'), 'text', 'Hozzáadás a várólistához').pack(fill='x',padx=16,pady=8)
        queue_card=self.card()
        self.localized(ctk.CTkLabel(queue_card,text=self.tr('Várólista'),font=('Arial',16,'bold')), 'text','Várólista').pack(anchor='w',padx=16,pady=10)
        self.job_rows=ctk.CTkFrame(queue_card,fg_color='transparent'); self.job_rows.pack(fill='x',padx=12)
        self.job_signature=None
        actions=ctk.CTkFrame(queue_card,fg_color='transparent'); actions.pack(fill='x',padx=16,pady=6)
        self.localized(ctk.CTkButton(actions,text=self.tr('Megszakítás'),command=self.cancel_active,fg_color='#a83245'), 'text', 'Megszakítás').pack(side='left',padx=(0,8))
        self.localized(ctk.CTkButton(actions,text=self.tr('Várólista ürítése'),command=self.clear_pending,fg_color='#475569'), 'text', 'Várólista ürítése').pack(side='left')
        self.queue_toggle=ctk.CTkButton(queue_card,text=self.tr('Várólista szüneteltetése' if self.queue_run.is_set() else 'Várólista folytatása'),command=self.toggle_queue,height=36,fg_color='#4566c4'); self.queue_toggle.pack(fill='x',padx=16,pady=4)
        self.queue_label=ctk.CTkLabel(queue_card,text=''); self.queue_label.pack()
        self.progress_bar=ctk.CTkProgressBar(queue_card); self.progress_bar.pack(fill='x',padx=16,pady=6); self.progress_bar.set(self.progress_state[0])
        self.progress_label=ctk.CTkLabel(queue_card,text=self.tr(self.progress_state[1])); self.progress_label.pack(pady=(0,8))
        self.estimate_label=ctk.CTkLabel(queue_card,text='—',wraplength=460); self.estimate_label.pack(fill='x',padx=16,pady=(0,8))
        self.failed_box=ctk.CTkFrame(queue_card,fg_color='transparent'); self.failed_box.pack(fill='x',padx=12,pady=4); self.failed_signature=None
        log_card=self.card()
        self.localized(ctk.CTkLabel(log_card,text=self.tr('Feldolgozási napló'),font=('Arial',14,'bold')), 'text','Feldolgozási napló').pack(anchor='w',padx=16,pady=8)
        self.log=ctk.CTkTextbox(log_card,height=130,fg_color=('#eef2f8','#0d121c'),corner_radius=10); self.log.pack(fill='x',padx=12,pady=(0,12))
        if self.draft:
            self.url.insert(0,self.draft['url']); self.fmt.set(self.draft['fmt'])
            for key in ('norm','trim','rec','sponsor','artwork'):
                if self.draft[key]: getattr(self,key).select()
    def pick(self):
        from modern_picker import choose
        p=choose(self); self.local=p or None
        if p: self.url.delete(0,'end'); self.url.insert(0,p)
    def pickfolder(self):
        from modern_picker import choose
        self.folder=choose(self, directory=True) or self.folder; self.config['folder']=self.folder; save(self.config_path,self.config); [label.configure(text=self.folder) for label in self.folder_labels]
    @staticmethod
    def is_local(s):
        try: return not s.startswith(("https://", "http://")) and pathlib.Path(s).is_file()
        except (OSError, ValueError): return False
    def add(self):
        s=self.url.get().strip()
        if not s:
            messagebox.showwarning("SaturnNix Audio Studio",self.tr('Adj meg egy linket vagy válassz fájlt.')); return
        local=self.is_local(s)
        if not local:
            try: supported_url(s,bool(self.playlist.get()))
            except ValueError as exc:
                messagebox.showwarning('SaturnNix Audio Studio',self.tr(str(exc)),parent=self); return
        if self.jobs.full():
            messagebox.showwarning("SaturnNix Audio Studio", self.tr('A várólista megtelt (100 feladat).'))
            return
        def option(menu):
            value=menu.get()
            return None if value=='Auto' else int(value.split()[0])
        try:
            self.jobs.put_nowait((s,self.folder,self.fmt.get(),bool(self.norm.get()),local,bool(self.trim.get()),bool(self.rec.get()),dict(self.config,sponsor=bool(self.sponsor.get()),artwork=bool(self.artwork.get()),playlist=bool(self.playlist.get()),bitrate=option(self.bitrate),sample_rate=option(self.sample_rate),wave_bits=option(self.wave_bits) if self.fmt.get()=='WAV' else None,channels=option(self.channels))))
        except (OSError,ValueError,queue.Full) as exc:
            messagebox.showerror(self.tr('Hiba'),str(exc),parent=self); return
        self.local=None; self.url.delete(0,"end"); self.log.insert("end",self.tr("Várólistához adva: ")+s+"\n")
    def cancel_active(self):
        with self.jobs.mutex:
            if self.jobs.active is not None:self.cancel.set()
    def cancel_job(self,identifier):
        try:self.jobs.cancel_job(identifier,self.cancel)
        except OSError as exc:messagebox.showerror(self.tr('Hiba'),str(exc),parent=self)
    def toggle_queue(self):
        if hasattr(self,'worker') and not self.worker.is_alive():
            messagebox.showwarning('SaturnNix Audio Studio',self.tr('Újraindítás szükséges'),parent=self); return
        if self.queue_run.is_set(): self.queue_run.clear()
        else: self.queue_run.set()
        self.queue_toggle.configure(text=self.tr('Várólista szüneteltetése' if self.queue_run.is_set() else 'Várólista folytatása'))
    def clear_pending(self):
        from tkinter import messagebox
        if not messagebox.askyesno(self.tr('Várólista'),self.tr('Törlöd a várakozó feladatokat?')): return
        try: self.jobs.clear_pending()
        except OSError as exc: messagebox.showerror(self.tr('Hiba'),str(exc),parent=self)
    def retry_failed(self,identifier):
        try: self.jobs.retry_failed(identifier)
        except (OSError,ValueError,queue.Full) as exc: messagebox.showwarning(self.tr('Hiba'),str(exc) or self.tr('A várólista megtelt (100 feladat).'),parent=self)
    def dismiss_failed(self,identifier):
        try: self.jobs.dismiss_failed(identifier)
        except OSError as exc: messagebox.showwarning(self.tr('Hiba'),str(exc),parent=self)
    def work(self):
        while not self.shutdown.is_set():
            if not self.queue_run.wait(.5): continue
            self.cancel.clear()
            try: s,folder,fmt,norm,local,trim,rec,config=self.jobs.get(timeout=.3)
            except queue.Empty: continue
            except (OSError,ValueError,RuntimeError) as exc:
                self.queue_run.clear(); self.events.put(('log',str(exc))); continue
            if self.shutdown.is_set():
                self.cancel.set()
                try: self.jobs.finish(keep=True)
                except OSError as exc: self.events.put(('log',str(exc)))
                break
            if not self.queue_run.is_set():
                try: self.jobs.finish(keep=True)
                except OSError as exc: self.events.put(('log',str(exc))); break
                continue
            completed=False; failure=None
            try:
                self.events.put(('estimate',None))
                identifier=config['job_id']
                def progress(v):
                    self.events.put(('progress',v));self.events.put(('job_progress',(identifier,v)))
                progress((0.0,'Feldolgozás folyamatban'))
                log=lambda m:self.events.put(('log',str(m)))
                stats=lambda v:self.events.put(('estimate',v))
                result=[convert(s,folder,fmt,norm,self.cancel,log,trim,threads=config['threads'],progress=progress,bitrate=config.get('bitrate'),sample_rate=config.get('sample_rate'),stats=stats,wave_bits=config.get('wave_bits'),channels=config.get('channels'))] if local else download(s,folder,fmt,norm,self.cancel,log,trim,threads=config['threads'],fragments=config['fragments'],sponsor=config['sponsor'],artwork=config['artwork'],progress=progress,playlist=config.get('playlist',False),bitrate=config.get('bitrate'),sample_rate=config.get('sample_rate'),stats=stats,wave_bits=config.get('wave_bits'),channels=config.get('channels'))
                completed=True
                for p in result:
                    if rec and not self.cancel.is_set():
                        try:
                            from recognition import recognize, tag
                            metadata=recognize(p)
                            if metadata: tag(p,metadata); log(str(metadata))
                            else: log('Nincs találat')
                        except Exception as e: log(self.tr('Zenefelismerés')+': '+str(e))
                    self.events.put(('done',str(p)))
                progress((1.0,'Kész'))
            except Exception as e:
                self.events.put(('estimate',None)); self.events.put(('progress',(0.0,'Megszakítva / hiba')))
                detail=safe_error(e); category=error_category(e)
                if not self.cancel.is_set() and not self.shutdown.is_set() and not completed:failure=(category,detail)
                self.events.put(('log',self.tr(category)+': '+detail))
            finally:
                try: self.jobs.finish(keep=self.shutdown.is_set() and not completed,error=failure)
                except OSError as exc: self.queue_run.clear(); self.events.put(('log',str(exc))); break
    def close_app(self):
        if self.shutdown.is_set(): return
        self.exit_app()
    def exit_app(self):
        if self.shutdown.is_set(): return
        if getattr(self,'mini',None) and self.mini.winfo_exists(): self.mini.destroy()
        self.remember_position()
        if self.media:self.media.close()
        if self.panel_artwork:self.panel_artwork.close();self.panel_artwork=None
        self.shutdown.set(); self.cancel.set(); self.queue_run.set()
        if self.player:
            try: self.player.close()
            except Exception: pass
        self.withdraw()
        self._finish_close()
    def _finish_close(self):
        if self.worker.is_alive():
            self.after(100,self._finish_close)
            return
        while True:
            try: kind,msg=self.events.get_nowait()
            except queue.Empty: break
            if kind=='done': self.db.execute('INSERT INTO history VALUES (?,?)',(time.strftime('%Y-%m-%d %H:%M'),msg))
        self.config.update(volume=int(self.volume_value),repeat_track=self.repeat_track,shuffle_tracks=self.shuffle_tracks)
        problem=None
        try:save(self.config_path,self.config);self.db.commit()
        except (OSError,sqlite3.Error) as exc:problem=exc
        finally:
            self.db.close();self.jobs.close()
        if problem and not self.test_mode:messagebox.showwarning(self.tr('Hiba'),str(problem),parent=self)
        for timer in self.tk.splitlist(self.tk.call('after','info')):
            try:self.tk.call('after','cancel',timer)
            except tk.TclError:pass
        self.destroy()
    def get_player(self):
        if self.player is None:
            from player import Player
            self.player=Player()
            self.player.configure_eq(self.eq_values,self.effective_preamp(),self.eq_enabled)
        return self.player
    def action(self,fn):
        from tkinter import messagebox
        try: fn()
        except Exception as e: messagebox.showerror(self.tr('Hiba'),str(e))
    def history(self):
        from track_metadata import read_track
        self.clear()
        header=ctk.CTkFrame(self.panel,fg_color='transparent'); header.pack(fill='x',padx=16,pady=(16,6))
        ctk.CTkLabel(header,text='◉',font=('Arial',28),text_color='#819cfb').pack(side='left',padx=(0,12))
        heading=ctk.CTkFrame(header,fg_color='transparent'); heading.pack(side='left',fill='x',expand=True)
        self.localized(ctk.CTkLabel(heading,text=self.tr('Médiakönyvtár'),font=('Arial',25,'bold')), 'text','Médiakönyvtár').pack(anchor='w')
        ctk.CTkLabel(heading,text='SaturnNix Vinyl Music Studio',text_color=('#475569','#94a3b8')).pack(anchor='w')
        shell=ctk.CTkFrame(self.panel,fg_color='transparent'); shell.pack(fill='x',padx=16,pady=6)
        deck=ctk.CTkFrame(shell,corner_radius=18,fg_color=('#ffffff','#192233')); deck.pack(pady=2,fill='x')
        top=ctk.CTkFrame(deck,fg_color='transparent'); top.pack(pady=12); self.player_top=top
        art_frame=ctk.CTkFrame(top,width=220,height=220,fg_color='transparent'); art_frame.pack(side='left',padx=(0,20)); art_frame.pack_propagate(False); self.player_art_frame=art_frame
        self.art_label=ctk.CTkLabel(art_frame,text=''); self.art_label.pack(fill='both',expand=True)
        self.vinyl_angle=0; self.vinyl_path=None; self.set_vinyl(None)
        self.after(80,self.animate_vinyl)
        info=ctk.CTkFrame(top,width=240,height=250,fg_color='transparent'); info.pack(side='left'); info.pack_propagate(False); self.player_info=info
        self.now_label=ctk.CTkLabel(info,text=self.tr('Szünet'),text_color=('#3458a8','#93b4ff'),font=('Arial',12,'bold')); self.now_label.configure(width=240,height=20); self.now_label.place(x=0,y=4)
        self.track_label=self.localized(ctk.CTkLabel(info,text=self.tr('Válassz zenét'),font=('Arial',24,'bold'),wraplength=230,justify='left'), 'text','Válassz zenét'); self.track_label.configure(anchor='w'); self.track_label.configure(width=240,height=62); self.track_label.place(x=0,y=27)
        self.artist_label=ctk.CTkLabel(info,text='',font=('Arial',16),text_color=('#475569','#c1cde0')); self.artist_label.configure(anchor='w'); self.artist_label.configure(width=240,height=24); self.artist_label.place(x=0,y=91)
        self.album_label=ctk.CTkLabel(info,text='',text_color=('#475569','#94a3b8')); self.album_label.configure(anchor='w'); self.album_label.configure(width=240,height=22); self.album_label.place(x=0,y=116)
        self.format_label=ctk.CTkLabel(info,text='—',fg_color=('#e6edf9','#2c3c56'),corner_radius=5,width=54,text_color=('#3458a8','#a6c1ff')); self.format_label.configure(width=54,height=28); self.format_label.place(x=0,y=143)
        self.spectrum_canvas=tk.Canvas(info,width=220,height=60,bg='#192233' if ctk.get_appearance_mode()=='Dark' else '#ffffff',highlightthickness=0)
        self.spectrum_canvas.place(x=0,y=180,width=220,height=60)
        self.spectrum_busy=False; self.spectrum_results=queue.Queue(maxsize=1)
        self.spectrum_cache={}; self.spectrum_path=None; self.spectrum_levels=[0.0]*24
        self.spectrum_clock=None; self.spectrum_bars=[]
        self.after(33,self.spectrum_tick)
        inner=ctk.CTkFrame(deck,fg_color='transparent'); inner.pack(fill='x',padx=22,pady=(0,8))
        self.seek=ctk.CTkSlider(inner,from_=0,to=1,command=self.seek_track,progress_color='#819cfb',button_color='#a5b8ff',height=16); self.seek.set(0); self.seek.pack(fill='x')
        self.seek.bind('<ButtonPress-1>',lambda e:setattr(self,'seek_drag',True),add='+'); self.seek.bind('<ButtonRelease-1>',lambda e:setattr(self,'seek_drag',False),add='+')
        times=ctk.CTkFrame(inner,fg_color='transparent'); times.pack(fill='x')
        self.time_label=ctk.CTkLabel(times,text='0:00'); self.time_label.pack(side='left')
        self.duration_label=ctk.CTkLabel(times,text='0:00'); self.duration_label.pack(side='right')
        controls=ctk.CTkFrame(inner,fg_color='transparent'); controls.pack(pady=4)
        self.mode_buttons={}
        for label,fn in [('shuffle',None),('previous',lambda:self.step_track(-1)),('play',self.toggle_play),('next',lambda:self.step_track(1)),('repeat',None)]:
            primary=label=='play'; attr={'shuffle':'shuffle_tracks','repeat':'repeat_track'}.get(label)
            button=ctk.CTkButton(controls,text='',image=self.assets.icon(label,30 if primary else 24),width=58 if primary else 40,height=58 if primary else 40,corner_radius=29 if primary else 20,fg_color='#4268c5' if primary or (attr and getattr(self,attr)) else 'transparent',hover_color='#34466a')
            button.configure(command=(lambda a=attr,b=button:self.toggle_mode(a,b)) if attr else (lambda f=fn:self.action(f))); button.pack(side='left',padx=6)
            if primary: self.play_button=button; self.play_icon_state='play'
            elif attr: self.mode_buttons[attr]=button
        opts=ctk.CTkFrame(inner,fg_color='transparent'); opts.pack(fill='x',pady=5)
        ctk.CTkButton(opts,text='',image=self.assets.icon('stop',20),width=32,fg_color='transparent',command=self.stop_track).pack(side='left')
        ctk.CTkButton(opts,text='',image=self.assets.icon('volume',20),width=32,fg_color='transparent',command=self.toggle_mute).pack(side='left')
        self.volume_slider=ctk.CTkSlider(opts,from_=0,to=100,command=self.set_volume,progress_color='#819cfb',button_color='#a5b8ff'); self.volume_slider.set(self.volume_value); self.volume_slider.pack(side='left',fill='x',expand=True,padx=8)
        self.volume_label=ctk.CTkLabel(opts,text=f'{int(self.volume_value)}%',width=48); self.volume_label.pack(side='right')
        listhead=ctk.CTkFrame(self.panel,fg_color='transparent'); listhead.pack(fill='x',padx=16,pady=(12,0))
        self.localized(ctk.CTkLabel(listhead,text=self.tr('Zeneszámok'),font=('Arial',19,'bold')), 'text','Zeneszámok').pack(side='left')
        self.track_count=ctk.CTkLabel(listhead,text='0'); self.track_count.pack(side='right')
        search=self.localized(ctk.CTkEntry(self.panel,placeholder_text=self.tr('Keresés cím, előadó vagy album alapján'),height=36,corner_radius=10,fg_color=('#ffffff','#192233')), 'placeholder_text','Keresés cím, előadó vagy album alapján'); search.pack(fill='x',padx=16,pady=8); self.clipboard_menu(search)
        tools=ctk.CTkFrame(self.panel,fg_color='transparent'); tools.pack(fill='x',padx=16)
        track_list=AdaptivePanel(self.panel,height=180,fg_color=('#f4f6fb','#101522')); track_list.pack(fill='x',padx=16,pady=8);track_list.pack_propagate(False)
        self.viewport.track_list=track_list
        box=track_list.content
        def refresh(*args):
            self.track_rows.clear()
            for w in box.winfo_children(): w.destroy()
            q=search.get().casefold(); self.track_paths=[]
            for p in dict.fromkeys(r[0] for r in self.db.execute('SELECT path FROM history ORDER BY rowid DESC')):
                if not pathlib.Path(p).is_file(): continue
                from track_metadata import cached_library_track
                m=cached_library_track(self.metadata_cache,p)
                if q not in (' '.join([p,m['title'],m['artist'],m['album']])).casefold(): continue
                self.track_paths.append(p)
                row=ctk.CTkFrame(box,fg_color=('#e6edf9','#293b60') if p==self.playing_path else ('#f5f7fb','#202b3e'),corner_radius=9); row.pack(fill='x',padx=8,pady=3)
                self.track_rows[p]=row
                row.grid_columnconfigure(1,weight=3); row.grid_columnconfigure(2,weight=0)
                thumb=m['thumb']; image=ctk.CTkImage(light_image=thumb,dark_image=thumb,size=(44,44))
                cover=ctk.CTkLabel(row,text='',image=image); cover.image_ref=image; cover.grid(row=0,column=0,rowspan=2,padx=8,pady=6)
                title=ctk.CTkLabel(row,text=m['title'],anchor='w',font=('Arial',13,'bold'),wraplength=230,justify='left'); title.grid(row=0,column=1,sticky='w',pady=(7,0))
                ctk.CTkLabel(row,text=' · '.join(filter(None,[m['artist'],m['album']])),anchor='w',text_color=('#475569','#aab8d0'),wraplength=230).grid(row=1,column=1,sticky='w',pady=(0,7))
                ctk.CTkLabel(row,text=m['format'],width=54,fg_color=('#e6edf9','#30405b'),corner_radius=6,text_color=('#3458a8','#a5b8ff')).grid(row=0,column=3,rowspan=2)
                from track_metadata import clock
                ctk.CTkLabel(row,text=clock(m['duration']),width=48).grid(row=0,column=4,rowspan=2)
                ctk.CTkButton(row,text='',image=self.assets.icon('play',18),width=34,height=34,corner_radius=17,fg_color='#4566c4',command=lambda p=p:self.action(lambda:self.play_track(p))).grid(row=0,column=5,rowspan=2,padx=8)
                title.bind('<Button-1>',lambda e,p=p:self.play_track(p) if self.config['autoplay'] else self.select_track(p)); title.bind('<Double-Button-1>',lambda e,p=p:self.action(lambda:self.play_track(p)))
            self.track_count.configure(text=str(len(self.track_paths)))
            if not self.track_paths: self.localized(ctk.CTkLabel(box,text=self.tr('Nincs megjeleníthető zeneszám')), 'text', 'Nincs megjeleníthető zeneszám').pack(pady=16)
        def import_tracks():
            for p in fd.askopenfilenames(filetypes=[('Hangfájlok','*.mp3 *.flac *.ogg *.opus *.m4a *.wav *.aac')]):
                if not self.db.execute('SELECT 1 FROM history WHERE path=?',(p,)).fetchone(): self.db.execute('INSERT INTO history VALUES (?,?)',(time.strftime('%Y-%m-%d %H:%M'),p))
            self.db.commit(); refresh()
        for label,fn in [('Fájlok hozzáadása',import_tracks),('Frissítés',lambda:(self.metadata_cache.clear(),refresh())),('Mappa megnyitása',self.open_track_folder)]: self.localized(ctk.CTkButton(tools,text=self.tr(label),command=fn,width=100), 'text', label).pack(side='left',padx=4)
        search_timer=None
        def debounce(*_):
            nonlocal search_timer
            if search_timer is not None: self.after_cancel(search_timer)
            def run():
                nonlocal search_timer
                search_timer=None; refresh()
            search_timer=self.after(200,run)
        search.bind('<KeyRelease>',debounce); self.refresh_history=refresh; refresh()
        if self.selected: self.select_track(self.selected)
        self.responsive_mode=None;self.after_idle(self.resize_layout)
    def mini_player(self):
        if self.shutdown.is_set():return False
        if getattr(self,'mini',None) and self.mini.winfo_exists():
            self.mini.deiconify(); self.mini.lift(); self.withdraw(); return True
        if 'Médiakönyvtár' not in self.pages:self.navigate('Médiakönyvtár',self.history)
        if not self.selected and self.track_paths:self.select_track(self.track_paths[0])
        from mini_player import MiniPlayer
        before=set(self.winfo_children())
        try:
            self.mini=MiniPlayer(self)
            self.mini.deiconify(); self.mini.lift(); self.withdraw()
            return True
        except Exception as exc:
            for child in set(self.winfo_children())-before:
                if isinstance(child,tk.Toplevel): child.destroy()
            self.mini=None
            messagebox.showerror(self.tr('Hiba'),str(exc),parent=self)
            return False
    def restore_main(self):
        if self.shutdown.is_set():return
        self.deiconify(); self.lift()
        if getattr(self,'mini',None) and self.mini.winfo_exists(): self.mini.destroy()
        self.mini=None
    def close_mini(self):
        self.exit_app()
    def spectrum_tick(self):
        if self.shutdown.is_set(): return
        from visualizer import FPS, BLOCK_SECONDS, smooth_bands, display_time
        main_visible=self.current_page=='Médiakönyvtár' and self.state()=='normal'
        mini_visible=bool(getattr(self,'mini',None) and self.mini.winfo_exists() and self.mini.state()=='normal')
        visible=main_visible or mini_visible
        active=bool(visible and self.player and self.playing_path and self.player.player.is_playing())
        path=self.playing_path
        if path!=self.spectrum_path:
            self.spectrum_path=path; self.spectrum_cache.clear(); self.spectrum_clock=None; self.spectrum_levels=[0.0]*24
        try:
            result_path,block,frames=self.spectrum_results.get_nowait(); self.spectrum_busy=False
            if result_path==path and frames is not None: self.spectrum_cache[block]=frames
        except queue.Empty: pass
        target=[0.0]*24
        if active:
            raw=self.player.player.get_time()/1000; now=time.monotonic()
            if raw>=0:
                self.spectrum_clock,seconds=display_time(self.spectrum_clock,raw,now,True); block=int(seconds//BLOCK_SECONDS)
                for old in list(self.spectrum_cache):
                    if abs(old-block)>1: del self.spectrum_cache[old]
                frames=self.spectrum_cache.get(block)
                if frames is not None: target=frames[min(len(frames)-1,max(0,int((seconds-block*BLOCK_SECONDS)*FPS)))]
                else: target=self.spectrum_levels
                needed=block if frames is None else block+1 if seconds% BLOCK_SECONDS>1 else None
                if needed is not None and needed not in self.spectrum_cache and not self.spectrum_busy and now>=getattr(self,'spectrum_retry',0):
                    self.spectrum_busy=True
                    def work(p=path,b=needed):
                        from visualizer import analyze_block
                        try: values=analyze_block(p,b*BLOCK_SECONDS)
                        except Exception: values=None
                        self.spectrum_results.put((p,b,values))
                    self.spectrum_retry=now+0.5
                    threading.Thread(target=work,daemon=True).start()
        else: self.spectrum_clock=None
        self.spectrum_levels=smooth_bands(self.spectrum_levels,target) if visible else [0.0]*24
        c=self.spectrum_canvas
        if main_visible and (active or max(self.spectrum_levels)>.015):
            w=max(1,c.winfo_width()); h=max(1,c.winfo_height()); c.configure(bg='#192233' if ctk.get_appearance_mode()=='Dark' else '#ffffff')
            if not self.spectrum_bars:
                self.spectrum_bars=[c.create_rectangle(0,0,0,0,fill=('#638af1' if i<8 else '#819cfb' if i<16 else '#a8b8f5'),outline='') for i in range(24)]
            for i,(bar,v) in enumerate(zip(self.spectrum_bars,self.spectrum_levels)):
                c.itemconfigure(bar,state='normal')
                c.coords(bar,i*w/24+1,h-2-v*(h-5),(i+1)*w/24-1,h-2)
        elif main_visible:
            for bar in self.spectrum_bars: c.itemconfigure(bar,state='hidden')
            if visible: c.configure(bg='#192233' if ctk.get_appearance_mode()=='Dark' else '#ffffff')
        self.after(33 if visible and (active or max(self.spectrum_levels)>.015) else 150 if visible else 500,self.spectrum_tick)
    def toggle_mute(self):
        value=getattr(self,'previous_volume',75) if self.volume_value==0 else 0
        if self.volume_value: self.previous_volume=self.volume_value
        if hasattr(self,'volume_slider'):self.volume_slider.set(value)
        self.set_volume(value)
    def set_volume(self,value):
        self.volume_value=max(0,min(100,round(float(value))))
        value=self.volume_value
        self.config['volume']=value
        if hasattr(self,'volume_slider'): self.volume_slider.set(value)
        if hasattr(self,'volume_label'): self.volume_label.configure(text=f'{int(value)}%')
        if self.player: self.action(lambda:self.player.volume(value))
    def open_track_folder(self):
        if not self.selected: return
        path=str(pathlib.Path(self.selected).parent)
        if sys.platform=='win32': os.startfile(path)
        else: subprocess.Popen(['xdg-open',path],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    def select_track(self,path):
        from track_metadata import read_track
        self.selected=path; m=read_track(path)
        self.selected_media={k:m.get(k,'') for k in ('title','artist','album')}
        if sys.platform.startswith('linux'):
            try:
                from panel_artwork import PanelArtwork
                if self.panel_artwork is None:self.panel_artwork=PanelArtwork()
                self.selected_media['art_url']=self.panel_artwork.create(m.get('art'))
            except (OSError,ValueError):pass
        if not hasattr(self,'track_label') or not self.track_label.winfo_exists(): return
        self.track_label.configure(text=m['title']); self.artist_label.configure(text=m['artist']); self.album_label.configure(text=m['album']); self.format_label.configure(text=m['format'])
        self.vinyl_path=path; self.set_vinyl(m['art'])
    def toggle_mode(self,attr,button):
        active=not getattr(self,attr); setattr(self,attr,active); self.config[attr]=active
        button.configure(fg_color='#4268c5' if active else 'transparent')
    def set_vinyl(self,art):
        from vinyl import record
        self.vinyl_base=record(art,size=220); self.vinyl_angle=0; self.render_vinyl()
    def render_vinyl(self):
        frame=self.vinyl_base.rotate(self.vinyl_angle,resample=3)
        if getattr(self,'track_art',None) is None:
            self.track_art=ctk.CTkImage(light_image=frame,dark_image=frame,size=(self.player_art_size,self.player_art_size))
        else: self.track_art.configure(light_image=frame,dark_image=frame)
        self.art_label.configure(image=self.track_art)
    def animate_vinyl(self):
        if self.shutdown.is_set() or not self.art_label.winfo_exists(): return
        if self.state()=='normal' and self.current_page=='Médiakönyvtár' and self.player and self.playing_path==self.vinyl_path and self.player.player.is_playing():
            self.vinyl_angle=(self.vinyl_angle-16)%360; self.render_vinyl()
        self.after(80 if self.state()=='normal' and self.current_page=='Médiakönyvtár' and self.player and self.player.player.is_playing() else 500,self.animate_vinyl)
    def play_track(self,path):
        previous=self.playing_path
        self.pending_seek=None
        if self.resume_target and self.resume_target[0]==path:
            self.pending_seek=(path,self.resume_target[1],time.monotonic()+8)
        self.resume_target=None
        self.next_plan=None;self.next_probe=0;self.main_clock=None
        p=self.get_player();p.play(path);p.volume(self.volume_value);self.playing_path=path
        self.select_track(path); self.playing_media=dict(self.selected_media)
        self.config['last_track']=path; self.config['last_position_ms']=self.pending_seek[1] if self.pending_seek else 0
        self.highlight_tracks(previous,path)
    def highlight_tracks(self,previous,current):
        if 'Médiakönyvtár' not in self.pages: return
        for path in {previous,current}:
            row=self.track_rows.get(path)
            if row is not None and row.winfo_exists(): row.configure(fg_color=('#e6edf9','#293b60') if path==current else ('#f5f7fb','#202b3e'))
    def toggle_play(self):
        if not self.selected: return
        if self.playing_path==self.selected and self.player and self.player.player.get_state() in (self.player.vlc.State.Playing,self.player.vlc.State.Paused): self.player.pause()
        else: self.play_track(self.selected)
    def stop_track(self):
        if self.player: self.player.stop()
        self.resume_target=None; self.pending_seek=None; self.config['last_position_ms']=0
        previous=self.playing_path; self.playing_path=None; self.highlight_tracks(previous,None)
        self.spectrum_clock=None; self.main_clock=None; self.next_plan=None
        if hasattr(self,'seek') and self.seek.winfo_exists(): self.seek.set(0); self.time_label.configure(text='0:00'); self.duration_label.configure(text='0:00')
    def step_track(self,delta):
        from player import choose_track
        paths=[path for path in self.track_paths if pathlib.Path(path).is_file()]
        target=self.next_plan[1] if delta>0 and self.next_plan and self.next_plan[0]==(self.playing_path,self.repeat_track,self.shuffle_tracks,tuple(paths)) and self.next_plan[1] in paths and not self.repeat_track else choose_track(paths,self.playing_path or self.selected,delta,self.shuffle_tracks)
        if target: self.play_track(target)
        elif self.playing_path: self.stop_track()
    def seek_track(self,value):
        if self.player and self.playing_path:
            self.pending_seek=None
            self.player.player.set_position(float(value))
            length=self.player.player.get_length()
            if length>0:self.update_media(int(max(0,min(1,float(value)))*length*1000))
            self.spectrum_clock=None;self.main_clock=None
            if getattr(self,"mini",None): self.mini.clock_sample=None
    def remember_position(self):
        if self.player and self.playing_path and not self.pending_seek:
            p=self.player.player
            try:
                position=p.get_time(); length=p.get_length()
                if position>=0 and length>0:
                    self.config['last_track']=self.playing_path
                    self.config['last_position_ms']=position if position<length-1500 else 0
            except Exception: pass
    def apply_pending_seek(self):
        if not self.pending_seek or not self.player: return
        path,position,deadline=self.pending_seek; p=self.player.player
        if path!=self.playing_path or time.monotonic()>deadline:
            self.pending_seek=None; return
        length=p.get_length()
        if p.get_state() in (self.player.vlc.State.Playing,self.player.vlc.State.Paused) and length>0:
            if 0<position<length-1500:
                try:
                    if p.set_time(int(position))==-1: return
                except Exception: return
                self.spectrum_clock=None;self.main_clock=None
                if getattr(self,'mini',None): self.mini.clock_sample=None
            self.pending_seek=None
    def prepare_next_track(self,p):
        if not self.playing_path or not p.is_playing():return
        length=p.get_length();position=p.get_time()
        if length<=0 or position<0 or length-position>10000:return
        now=time.monotonic()
        if now-self.next_probe<.75:return
        self.next_probe=now
        from player import choose_track
        paths=[path for path in self.track_paths if pathlib.Path(path).is_file()]
        signature=(self.playing_path,self.repeat_track,self.shuffle_tracks,tuple(paths))
        if self.next_plan and self.next_plan[0]==signature:return
        target=self.playing_path if self.repeat_track else choose_track(paths,self.playing_path,1,self.shuffle_tracks)
        self.next_plan=(signature,target)
        if target:
            try:self.player.prepare(target)
            except Exception:pass
    def playback_tick(self):
        if self.shutdown.is_set():return
        try:self.player_tick()
        except Exception as exc:self.events.put(('log',safe_error(exc)))
        self.after(100 if self.playing_path else 500,self.playback_tick)
    def player_tick(self):
        from track_metadata import clock
        self.apply_pending_seek()
        if time.monotonic()-self.last_checkpoint>=15:
            self.last_checkpoint=time.monotonic(); self.remember_position()
            try: save(self.config_path,self.config)
            except OSError: pass
        main_visible=self.state()=='normal' and self.current_page=='Médiakönyvtár'
        if main_visible and hasattr(self,'play_button') and self.play_button.winfo_exists():
            for attr,button in self.mode_buttons.items():
                color='#4268c5' if getattr(self,attr) else 'transparent'
                if button.cget('fg_color')!=color: button.configure(fg_color=color)
            state='pause' if self.player and self.player.player.is_playing() else 'play'
            status=self.tr('Lejátszás' if state=='pause' else 'Szünet')
            if self.now_label.cget('text')!=status:self.now_label.configure(text=status)
            if state!=self.play_icon_state:
                self.play_button.configure(image=self.assets.icon(state,30)); self.play_icon_state=state
        if self.player and self.playing_path:
            p=self.player.player
            if p.get_state()==self.player.vlc.State.Ended:
                if self.repeat_track: self.play_track(self.playing_path)
                else: self.step_track(1)
                return
            self.prepare_next_track(p)
            if main_visible and hasattr(self,'seek') and self.seek.winfo_exists() and not self.seek_drag:
                from visualizer import display_time
                length=max(0,p.get_length())/1000;raw=max(0,p.get_time())/1000
                self.main_clock,seconds=display_time(self.main_clock,raw,time.monotonic(),bool(p.is_playing()))
                if length:seconds=min(length,seconds)
                self.seek.set(seconds/length if length else 0)
                for widget,value in ((self.time_label,clock(seconds)),(self.duration_label,clock(length))):
                    if widget.cget('text')!=value:widget.configure(text=value)
    def equalizer(self):
        from player import FREQUENCIES, PRESETS
        # Compact studio surface, matching the original design preview.
        top=ctk.CTkFrame(self.panel,corner_radius=16,fg_color=('#ffffff','#101522'),border_width=1,border_color=('#dce3ee','#344155'))
        top.pack(fill='x',padx=16,pady=12)
        header=ctk.CTkFrame(top,fg_color='transparent'); header.pack(fill='x',padx=18,pady=(14,8))
        self.localized(ctk.CTkLabel(header,text=self.tr('10 sávos equalizer'),image=self.assets.icon('equalizer'),compound='left',font=('Arial',23,'bold')),'text','10 sávos equalizer').pack(side='left')
        switch=ctk.CTkSwitch(header,text='',width=42,progress_color='#648aff',command=lambda:self.toggle_eq('eq_enabled')); switch.select() if self.eq_enabled else switch.deselect(); switch.pack(side='right')
        self.localized(ctk.CTkLabel(top,text=self.tr('Csak a lejátszás hangját módosítja.'),text_color=('#475569','#94a3b8')),'text','Csak a lejátszás hangját módosítja.').pack(anchor='w',padx=18)
        def separator():
            ctk.CTkFrame(top,height=2,corner_radius=0,fg_color=('#cbd5e1','#344155')).pack(fill='x',padx=18,pady=8)
        separator()
        self.localized(ctk.CTkLabel(top,text=self.tr('Hangprofilok'),font=('Arial',14,'bold')),'text','Hangprofilok').pack(anchor='w',padx=18)
        buttons=ctk.CTkFrame(top,fg_color='transparent'); buttons.pack(fill='x',padx=14)
        for column in range(3): buttons.grid_columnconfigure(column,weight=1,uniform='preset')
        self.eq_profile_buttons={}
        for i,key in enumerate(PRESETS):
            btn=self.localized(ctk.CTkButton(buttons,text=self.tr(key),width=128,height=30,corner_radius=7,fg_color=('#dce5f5','#222e42'),text_color=('#172033','#ffffff'),hover_color=('#b9caff','#345db0'),command=lambda k=key:self.apply_eq_profile(k)),'text',key)
            btn.grid(row=i//3,column=i%3,sticky='ew',padx=4,pady=3); self.eq_profile_buttons[key]=btn
        self.eq_sliders=[]; self.eq_labels=[]
        self.eq_graph=ctk.CTkFrame(top,fg_color='transparent'); self.eq_graph.pack(fill='x',padx=14,pady=(8,4))
        for i,hz in enumerate(FREQUENCIES):
            col=ctk.CTkFrame(self.eq_graph,fg_color='transparent'); col.grid(row=i//5,column=i%5,sticky='ew',padx=2,pady=3); self.eq_graph.grid_columnconfigure(i%5,weight=1,uniform='band')
            ctk.CTkLabel(col,text=f'{hz/1000:g} kHz' if hz>=1000 else f'{hz} Hz',font=('Arial',12,'bold'),height=19).pack()
            label=ctk.CTkLabel(col,text='+0 dB',text_color=('#2563eb','#93b4ff'),height=19); label.pack(); self.eq_labels.append(label)
            slider=ctk.CTkSlider(col,from_=-12,to=12,number_of_steps=48,orientation='vertical',height=112,width=30,button_length=10,button_corner_radius=4,corner_radius=4,fg_color=('#cbd5e1','#35445c'),progress_color='#648aff',button_color=('#345db0','#b9caff'),button_hover_color='#819cfb',command=lambda v,i=i:self.set_band(i,v)); slider.set(self.eq_values[i]); slider.pack(pady=3); self.eq_sliders.append(slider)
        separator()
        gain=ctk.CTkFrame(top,fg_color='transparent'); gain.pack(fill='x',padx=18)
        self.localized(ctk.CTkLabel(gain,text=self.tr('Előerősítés'),font=('Arial',14,'bold')),'text','Előerősítés').pack(side='left')
        self.eq_preamp_label=ctk.CTkLabel(gain,text='0 dB',text_color=('#2563eb','#93b4ff')); self.eq_preamp_label.pack(side='right')
        self.eq_preamp_slider=ctk.CTkSlider(top,from_=-12,to=12,number_of_steps=48,height=18,button_length=12,button_color=('#345db0','#b9caff'),button_hover_color='#819cfb',progress_color='#648aff',fg_color=('#cbd5e1','#35445c'),command=self.set_eq_preamp); self.eq_preamp_slider.set(self.eq_preamp); self.eq_preamp_slider.pack(fill='x',padx=18,pady=5)
        safe=self.localized(ctk.CTkSwitch(top,text=self.tr('Automatikus jelszint'),progress_color='#648aff',command=lambda:self.toggle_eq('eq_safe')),'text','Automatikus jelszint'); safe.select() if self.eq_safe else safe.deselect(); safe.pack(anchor='w',padx=18,pady=5)
        self.localized(ctk.CTkButton(top,text=self.tr('Alaphelyzet'),height=32,fg_color='#345db0',hover_color='#456dcc',command=self.reset_eq),'text','Alaphelyzet').pack(fill='x',padx=18,pady=(4,14))
        self.refresh_eq()
    def effective_preamp(self):
        from player import safe_preamp
        return safe_preamp(self.eq_values,self.eq_preamp) if self.eq_safe else self.eq_preamp
    def refresh_eq(self):
        for label,value in zip(self.eq_labels,self.eq_values): label.configure(text=f'{value:+g} dB')
        self.eq_preamp_label.configure(text=f'{self.eq_preamp:+g} dB → {self.effective_preamp():+g} dB')
        from player import PRESETS
        for key,btn in self.eq_profile_buttons.items():
            btn.configure(fg_color='#345db0' if list(PRESETS[key])==self.eq_values else ('#dce5f5','#222e42'),text_color='#ffffff' if list(PRESETS[key])==self.eq_values else ('#172033','#ffffff'))
    def schedule_eq(self):
        self.refresh_eq()
        if self.eq_pending is not None: self.after_cancel(self.eq_pending)
        self.eq_pending=self.after(75,self.commit_eq)
    def commit_eq(self):
        self.eq_pending=None
        if self.player is not None: self.action(lambda:self.player.configure_eq(self.eq_values,self.effective_preamp(),self.eq_enabled))
    def toggle_eq(self,attr):
        setattr(self,attr,not getattr(self,attr)); self.schedule_eq()
    def set_eq_preamp(self,value):
        self.eq_preamp=value; self.schedule_eq()
    def set_band(self,i,v):
        self.eq_values[i]=v; self.schedule_eq()
    def apply_eq_profile(self,key):
        from player import PRESETS
        self.eq_values=list(PRESETS[key]); self.eq_preamp=0; self.eq_preamp_slider.set(0)
        for slider,value in zip(self.eq_sliders,self.eq_values): slider.set(value)
        self.schedule_eq()
    def reset_eq(self): self.apply_eq_profile('Semleges')
    def progress_text(self,state):
        fraction,label=state
        text=self.tr(label)
        return f'{text} · {fraction:.0%}' if label=='Konvertálás' and fraction>0 else text
    def estimate_text(self,state):
        if state is None:return '—'
        kind,size,eta,trim=state
        label=self.tr('Tényleges fájlméret' if kind=='actual' else 'Becsült fájlméret')
        size_text=f'{size/1048576:.2f} MiB' if size is not None else '—'
        if trim and kind=='estimate' and size is not None:size_text='≤ '+size_text
        if kind=='actual':return label+': '+size_text
        from track_metadata import clock
        return label+': '+size_text+'  ·  '+self.tr('Hátralévő idő')+': '+(clock(eta) if eta is not None else '—')
    def poll(self):
        if self.shutdown.is_set(): return
        self.update_media()
        if hasattr(self,'job_rows'):
            label=self.tr('Várólista szüneteltetése' if self.queue_run.is_set() else 'Várólista folytatása')
            if self.queue_toggle.cget('text')!=label: self.queue_toggle.configure(text=label)
            with self.jobs.mutex: active=self.jobs.active; pending=tuple(self.jobs.queue); failed=tuple(self.jobs.failed)
            progress_id=active[-1]['job_id'] if active else None
            job_signature=(progress_id,tuple(job[-1]['job_id'] for job in pending),self.config['language'])
            signature=tuple((item['id'],self.config['language']) for item in failed)
            if signature!=self.failed_signature:
                self.failed_signature=signature
                for child in self.failed_box.winfo_children():child.destroy()
                if failed:ctk.CTkLabel(self.failed_box,text=self.tr('Sikertelen feladatok'),font=('Arial',14,'bold')).pack(anchor='w',padx=8)
                for item in failed:
                    row=ctk.CTkFrame(self.failed_box,fg_color=('#eef2f8','#352431'));row.pack(fill='x',pady=4)
                    ctk.CTkLabel(row,text=self.tr(item['category'])+' · '+item['job'][0][:65],wraplength=420,justify='left').pack(anchor='w',padx=8,pady=(5,0))
                    ctk.CTkLabel(row,text=item['error'][:260],wraplength=420,justify='left').pack(anchor='w',padx=8)
                    buttons=ctk.CTkFrame(row,fg_color='transparent');buttons.pack(fill='x',padx=8,pady=4)
                    ctk.CTkButton(buttons,text=self.tr('Újrapróbálás'),width=110,command=lambda i=item['id']:self.retry_failed(i)).pack(side='left',padx=(0,5))
                    ctk.CTkButton(buttons,text=self.tr('Eltávolítás'),width=100,fg_color='#475569',command=lambda i=item['id']:self.dismiss_failed(i)).pack(side='left')
            if job_signature!=self.job_signature:
                self.job_signature=job_signature
                self.active_row_id=progress_id;self.active_row_bar=None;self.active_row_status=None
                for child in self.job_rows.winfo_children(): child.destroy()
                rows=([active] if active else [])+list(pending)
                for job in rows:
                    identifier=job[-1]['job_id'];running=identifier==progress_id;name,fmt=job[0],job[2]
                    row=ctk.CTkFrame(self.job_rows,fg_color=('#e6edf9','#293b60') if running else ('#eef2f8','#263247'),corner_radius=8);row.pack(fill='x',pady=3)
                    top=ctk.CTkFrame(row,fg_color='transparent');top.pack(fill='x',padx=8,pady=4)
                    ctk.CTkLabel(top,text=name[:65]+' · '+fmt,anchor='w',wraplength=330,justify='left').pack(side='left',fill='x',expand=True)
                    ctk.CTkButton(top,text=self.tr('Megszakítás' if running else 'Eltávolítás'),width=90,fg_color='#a83245' if running else '#475569',command=lambda i=identifier:self.cancel_job(i)).pack(side='right',padx=4)
                    status=ctk.CTkLabel(row,text=self.tr('Feldolgozás folyamatban' if running else 'Várakozó feladat'),anchor='w');status.pack(anchor='w',padx=8)
                    if running:
                        self.active_row_status=status;self.active_row_bar=ctk.CTkProgressBar(row,height=6);self.active_row_bar.pack(fill='x',padx=8,pady=(0,6))
                        current=self.active_job_progress.get(identifier,(0.0,'Feldolgozás folyamatban'));self.active_row_bar.set(current[0]);status.configure(text=self.progress_text(current))
                self.active_job_progress={key:value for key,value in self.active_job_progress.items() if key==progress_id}
        if hasattr(self,'queue_label') and self.queue_label.winfo_exists(): self.queue_label.configure(text=self.tr('Várakozik: {count}').format(count=self.jobs.qsize()))
        cpu=psutil.cpu_percent(); ram=psutil.virtual_memory().percent
        self.stats.configure(text=f'CPU: {cpu}%\nRAM: {ram}%')
        if self.current_page=='Diagnosztika' and self.state()=='normal' and hasattr(self,'control_center'): self.control_center.tick(cpu,ram)
        for _ in range(100):
            if self.events.empty(): break
            kind,msg=self.events.get()
            if kind=='dependencies':
                self.dependency_busy=False;self.dependency_state=msg
                good=bool(msg) and all(ok or not required for _,ok,required in msg)
                self.dependency_notice.configure(text=self.tr('Függőségek rendben' if good else 'Függőségi hiba'),fg_color='#217a62' if good else '#a83245')
                continue
            if kind=='job_progress':
                identifier,value=msg
                if identifier==getattr(self,'active_row_id',None):
                    self.active_job_progress[identifier]=value
                    if self.active_row_bar:self.active_row_bar.set(value[0]);self.active_row_status.configure(text=self.progress_text(value))
                continue
            if kind=='media':
                self.action(lambda:self.media_action(*msg));continue
            if kind=='release_auto':
                if msg and self.config.get('auto_update'):
                    self.available_update=msg;self.update_notice.configure(text=self.tr('Új kiadás: {version}').format(version=msg));self.update_notice.pack(padx=12,pady=8)
                continue
            if kind=='estimate':
                self.estimate_state=msg
                if hasattr(self,'estimate_label'):self.estimate_label.configure(text=self.estimate_text(msg))
                continue
            if kind=='progress':
                self.progress_state=msg
                if hasattr(self,'progress_bar') and self.progress_bar.winfo_exists():
                    self.progress_bar.set(msg[0]); self.progress_label.configure(text=self.progress_text(msg))
                continue
            if kind.startswith('tools_'):
                if hasattr(self,'tools_output') and self.tools_output.winfo_exists():
                    if kind=='tools_wave':
                        c=self.tools_canvas; c.delete('all'); w=max(1,c.winfo_width()); h=160
                        for i,v in enumerate(msg):
                            x=(i+.5)*w/max(1,len(msg)); c.create_line(x,h/2-v*75,x,h/2+v*75,fill='#35c9a0',width=2)
                    else:
                        self.tools_output.delete('1.0','end')
                        self.tools_output.insert('end',('\n\n'.join('\n'.join(g) for g in msg) or self.tr('Nincs azonos fájl')) if kind=='tools_duplicates' else msg)
                continue
            if kind in ('diagnostic','update_done'):
                if hasattr(self,'diagnostic_box') and self.diagnostic_box.winfo_exists():
                    self.diagnostic_box.configure(state='normal'); self.diagnostic_box.insert('end','\n'+self.tr(msg)); self.diagnostic_box.configure(state='disabled')
                    if kind=='update_done': self.update_btn.configure(state='normal')
                continue
            if kind=='done':
                self.db.execute('INSERT INTO history VALUES (?,?)',(time.strftime('%Y-%m-%d %H:%M'),msg)); self.db.commit()
                if 'Médiakönyvtár' in self.pages: self.metadata_cache.pop(msg,None); self.refresh_history()
                if self.config['notifications']: self.bell()
            if hasattr(self,'log') and self.log.winfo_exists():self.log.insert('end',self.tr(msg)+'\n'); self.log.see('end')
        if not self.shutdown.is_set(): self.after(500,self.poll)
def self_test():
    # A frozen-app smoke check does not create a window or modify user settings.
    try:
        for tool in ('ffmpeg','ffprobe'):
            subprocess.run([tool,'-version'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=10,check=True)
        import vlc
        if not vlc.libvlc_get_version(): return 1
        if sys.platform.startswith('linux'):
            import dbus_next
        return 0
    except Exception: return 1

if __name__=='__main__':
    if '--self-test' in sys.argv: raise SystemExit(self_test())
    App().mainloop()
