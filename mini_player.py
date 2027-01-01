"""Compact shared-engine player. Native window manager handles taskbar minimization."""
import tkinter as tk
import time
import customtkinter as ctk
from vinyl import record
from track_metadata import read_track, clock

from visualizer import display_time

class MiniPlayer(ctk.CTkToplevel):
    def __init__(self, app):
        super().__init__(app)
        self.withdraw()
        if app.test_mode:self.attributes('-alpha',0.0)
        self.app=app; self.title('SaturnNix • '+app.tr('Mini lejátszó')); self.geometry('440x420'); self.resizable(False,False)
        self.protocol('WM_DELETE_WINDOW',app.close_mini)
        if getattr(app,'app_icon',None):self.iconphoto(False,app.app_icon)
        self.configure(fg_color=('#f4f6fb','#131925'))
        self.path=None; self.angle=0; self.image=None; self.base=record(size=150); self.drag=False
        head=ctk.CTkFrame(self,fg_color='transparent'); head.pack(fill='x',padx=14,pady=(8,4))
        brand=ctk.CTkLabel(head,text='SaturnNix',image=app.brand_icon,compound='left',font=('Arial',15,'bold')); brand.pack(side='left')
        for w in (head,brand):
            w.bind('<ButtonPress-1>',self.start_move); w.bind('<B1-Motion>',self.move)
        self.line()
        body=ctk.CTkFrame(self,height=154,fg_color='transparent'); body.pack(fill='x',padx=14); body.pack_propagate(False)
        self.art=ctk.CTkLabel(body,text='',width=150,height=150); self.art.place(x=0,y=0)
        self.status=ctk.CTkLabel(body,text='',font=('Arial',11,'bold'),text_color=('#3458a8','#93b4ff'),anchor='w'); self.status.configure(width=240,height=20); self.status.place(x=166,y=0)
        self.name=ctk.CTkLabel(body,text='',font=('Arial',18,'bold'),anchor='w',wraplength=235,justify='left'); self.name.configure(width=240,height=42); self.name.place(x=166,y=20)
        self.artist=ctk.CTkLabel(body,text='',anchor='w'); self.artist.configure(width=240,height=20); self.artist.place(x=166,y=62)
        self.album=ctk.CTkLabel(body,text='',anchor='w',text_color=('#475569','#94a3b8')); self.album.configure(width=240,height=18); self.album.place(x=166,y=82)
        self.format=ctk.CTkLabel(body,text='—',corner_radius=5,fg_color=('#e6edf9','#30405b'),text_color=('#3458a8','#a6c1ff')); self.format.configure(width=48,height=20); self.format.place(x=166,y=101)
        self.canvas=tk.Canvas(body,highlightthickness=0,bd=0); self.canvas.place(x=166,y=124,width=238,height=28)
        self.bars=[self.canvas.create_rectangle(0,0,0,0,fill='#819cfb',outline='') for _ in range(24)]
        self.seek=ctk.CTkSlider(self,from_=0,to=1,command=app.seek_track,progress_color='#819cfb',button_color='#a5b8ff'); self.seek.pack(fill='x',padx=16); self.seek.set(0)
        self.seek.bind('<ButtonPress-1>',lambda e:setattr(self,'drag',True),add='+'); self.seek.bind('<ButtonRelease-1>',lambda e:setattr(self,'drag',False),add='+')
        times=ctk.CTkFrame(self,fg_color='transparent'); times.pack(fill='x',padx=16)
        self.elapsed=ctk.CTkLabel(times,text='0:00',height=16); self.elapsed.pack(side='left'); self.duration=ctk.CTkLabel(times,text='0:00',height=16); self.duration.pack(side='right')
        controls=ctk.CTkFrame(self,fg_color='transparent'); controls.pack(pady=2)
        self.buttons={}
        for icon,fn in [('shuffle',lambda:self.mode('shuffle_tracks')),('previous',lambda:app.step_track(-1)),('play',lambda:app.media_action('toggle',None)),('next',lambda:app.step_track(1)),('repeat',lambda:self.mode('repeat_track'))]:
            primary=icon=='play'; b=ctk.CTkButton(controls,text='',image=app.assets.icon(icon,28 if primary else 22),width=54 if primary else 38,height=54 if primary else 38,corner_radius=27 if primary else 19,fg_color='#4268c5' if primary else 'transparent',hover_color='#34466a',command=lambda f=fn:app.action(f)); b.pack(side='left',padx=5); self.buttons[icon]=b
        opts=ctk.CTkFrame(self,fg_color='transparent'); opts.pack(fill='x',padx=14)
        for icon,fn in [('stop',app.stop_track),('volume',app.toggle_mute)]: ctk.CTkButton(opts,text='',image=app.assets.icon(icon,18),width=30,fg_color='transparent',command=fn).pack(side='left')
        self.volume=ctk.CTkSlider(opts,from_=0,to=100,command=app.set_volume,progress_color='#819cfb',button_color='#a5b8ff'); self.volume.pack(side='left',fill='x',expand=True,padx=6)
        self.percent=ctk.CTkLabel(opts,text='',width=40); self.percent.pack(side='right')
        self.line(); footer=ctk.CTkFrame(self,fg_color='transparent'); footer.pack(fill='x',padx=14)
        ctk.CTkLabel(footer,text='VINYL MUSIC STUDIO',font=('Arial',10),text_color=('#475569','#94a3b8')).pack(side='left'); self.restore_button=ctk.CTkButton(footer,text='↗  '+app.tr('Főablak megnyitása'),width=220,height=34,corner_radius=8,font=('Arial',12,'bold'),fg_color='#4268c5',hover_color='#3455a8',text_color='#ffffff',command=app.restore_main); self.restore_button.pack(side='right',pady=(0,8))
        self.last_state=None; self.timer=None; self.display_cache={}; self.clock_sample=None; self.next_vinyl=0; self.tick()
    def destroy(self):
        if getattr(self,"timer",None) is not None:
            self.after_cancel(self.timer); self.timer=None
        super().destroy()
    def line(self): ctk.CTkFrame(self,height=1,fg_color=('#cbd5e1','#344155')).pack(fill='x',padx=14,pady=4)
    def start_move(self,e): self.offset=(e.x_root-self.winfo_x(),e.y_root-self.winfo_y())
    def move(self,e): self.geometry(f'+{e.x_root-self.offset[0]}+{e.y_root-self.offset[1]}')
    def mode(self,attr):
        value=not getattr(self.app,attr); setattr(self.app,attr,value); self.app.config[attr]=value
    def changed(self,key,value,apply):
        if self.display_cache.get(key)!=value:
            self.display_cache[key]=value; apply(value)
    def tick(self):
        a=self.app
        if a.shutdown.is_set(): return
        if self.state()!='normal': self.clock_sample=None; self.timer=self.after(250,self.tick); return
        now=time.monotonic()
        path=a.playing_path or a.selected; p=a.player.player if a.player else None; active=bool(p and a.playing_path and p.is_playing())
        if path!=self.path or self.image is None:
            self.path=path; m=read_track(path) if path else {'title':a.tr('Válassz zenét'),'artist':'','album':'','format':'—','art':None}
            self.name.configure(text=m['title']); self.artist.configure(text=m['artist']); self.album.configure(text=m['album']); self.format.configure(text=m['format']); self.base=record(m['art'],size=150); self.angle=0; self.image=None; self.clock_sample=None
        if (active and now>=self.next_vinyl) or self.image is None:
            self.next_vinyl=now+.08
            self.angle=(self.angle-16)%360 if active else self.angle; frame=self.base.rotate(self.angle,resample=3)
            if self.image is None: self.image=ctk.CTkImage(light_image=frame,dark_image=frame,size=(150,150)); self.art.configure(image=self.image)
            else: self.image.configure(light_image=frame,dark_image=frame)
        self.changed('status',a.tr('Lejátszás' if active else 'Szünet'),lambda v:self.status.configure(text=v))
        if active!=self.last_state: self.buttons['play'].configure(image=a.assets.icon('pause' if active else 'play',28)); self.last_state=active
        for key,attr in [('shuffle','shuffle_tracks'),('repeat','repeat_track')]:
            self.changed(key,getattr(a,attr),lambda v,k=key:self.buttons[k].configure(fg_color='#4268c5' if v else 'transparent'))
        raw=max(0,p.get_time())/1000 if p and a.playing_path else 0
        length=max(0,p.get_length())/1000 if p and a.playing_path else 0
        self.clock_sample,seconds=display_time(self.clock_sample,raw,now,active)
        if not self.drag: self.changed("seek",round(min(1,seconds/length),4) if length else 0,self.seek.set)
        self.changed('elapsed',clock(seconds),lambda v:self.elapsed.configure(text=v))
        self.changed('duration',clock(length),lambda v:self.duration.configure(text=v))
        self.changed('volume',a.volume_value,self.volume.set)
        self.changed('percent',f'{int(a.volume_value)}%',lambda v:self.percent.configure(text=v))
        self.changed('bg','#131925' if ctk.get_appearance_mode()=='Dark' else '#f4f6fb',lambda v:self.canvas.configure(bg=v))
        for i,(bar,v) in enumerate(zip(self.bars,getattr(a,'spectrum_levels',[0]*24))): self.canvas.coords(bar,i*238/24+1,28-(v*26 if active else 0),(i+1)*238/24-1,28)
        self.timer=self.after(max(1,33-int((time.monotonic()-now)*1000)) if active else 150,self.tick)
