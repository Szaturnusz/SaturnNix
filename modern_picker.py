from pathlib import Path
import tkinter as tk
import customtkinter as ctk

AUDIO={'.mp3','.aac','.m4a','.wav','.flac','.ogg','.opus','.wma','.aiff','.webm','.mp4','.mkv','.m4b'}

def choose(parent, directory=False):
    tr=parent.tr; win=ctk.CTkToplevel(parent); win.title(tr('Célmappa' if directory else 'Helyi hangfájl kiválasztása')); win.geometry('780x520'); win.minsize(620,400); win.transient(parent)
    result=[]; current=Path(parent.folder).expanduser(); current=current if current.is_dir() else Path.home(); selected=None
    top=ctk.CTkFrame(win,fg_color='transparent'); top.pack(fill='x',padx=16,pady=12)
    path=ctk.CTkEntry(top); path.pack(side='left',fill='x',expand=True,padx=6)
    search=ctk.CTkEntry(win,placeholder_text=tr('Keresés')); search.pack(fill='x',padx=22,pady=(0,8))
    body=ctk.CTkFrame(win,fg_color='transparent'); body.pack(fill='both',expand=True,padx=16)
    side=ctk.CTkFrame(body,width=150); side.pack(side='left',fill='y',padx=(0,8))
    listing=ctk.CTkScrollableFrame(body); listing.pack(side='left',fill='both',expand=True)
    footer=ctk.CTkFrame(win,fg_color='transparent'); footer.pack(fill='x',padx=16,pady=12)
    status=ctk.CTkLabel(footer,text='',anchor='w'); status.pack(side='left',fill='x',expand=True)
    def finish():
        p=current if directory else selected
        if p and (p.is_dir() if directory else p.is_file()): result.append(str(p)); win.destroy()
    def select(p):
        nonlocal selected
        selected=p; status.configure(text=p.name); ok.configure(state='normal')
    def refresh(*_):
        nonlocal selected
        selected=None; ok.configure(state='normal' if directory else 'disabled'); status.configure(text=current.name)
        for w in listing.winfo_children(): w.destroy()
        try: entries=sorted(current.iterdir(),key=lambda p:(not p.is_dir(),p.name.casefold()))
        except OSError: entries=[]; status.configure(text=tr('Hiba'))
        query=search.get().casefold()
        for p in entries:
            if p.name.startswith('.') or query not in p.name.casefold(): continue
            folder=p.is_dir()
            if not folder and (directory or p.suffix.lower() not in AUDIO): continue
            b=ctk.CTkButton(listing,text=p.name,image=parent.assets.icon('folder' if folder else 'library'),anchor='w',fg_color='transparent',text_color=('#24354e','#dce5f5'),command=lambda p=p,f=folder: go(p) if f else select(p)); b.pack(fill='x',pady=2)
            if not folder: b.bind('<Double-Button-1>',lambda e,p=p:(select(p),finish()))
    def go(p):
        nonlocal current
        p=Path(p).expanduser()
        if p.is_dir(): current=p; path.delete(0,'end'); path.insert(0,str(p)); search.delete(0,'end'); refresh()
        else: status.configure(text=tr('Hiba'))
    ok=ctk.CTkButton(footer,text=tr('Célmappa' if directory else 'Helyi hangfájl kiválasztása'),command=finish); ok.pack(side='right',padx=4)
    ctk.CTkButton(top,text='↑',width=38,command=lambda:go(current.parent)).pack(side='left'); path.bind('<Return>',lambda e:go(path.get())); search.bind('<KeyRelease>',refresh)
    for p in dict.fromkeys([Path.home(),Path(parent.folder),Path.home()/'Downloads',Path.home()/'Music',Path(current.anchor)]):
        if p.is_dir(): ctk.CTkButton(side,text=p.name or str(p),image=parent.assets.icon('folder'),anchor='w',fg_color='transparent',text_color=('#24354e','#dce5f5'),command=lambda p=p:go(p)).pack(fill='x',padx=5,pady=4)
    win.bind('<Escape>',lambda e:win.destroy()); go(current); win.after(50,lambda:win.grab_set() if win.winfo_exists() else None); parent.wait_window(win); return result[0] if result else None
