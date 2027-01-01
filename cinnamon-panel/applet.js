const Applet = imports.ui.applet;
const Gio = imports.gi.Gio;
const GLib = imports.gi.GLib;
const St = imports.gi.St;
const Clutter = imports.gi.Clutter;
const Meta = imports.gi.Meta;
const Mainloop = imports.mainloop;
const Tooltips = imports.ui.tooltips;
const NAME = 'org.mpris.MediaPlayer2.SaturnNix';
const PATH = '/org/mpris/MediaPlayer2';
const PLAYER = 'org.mpris.MediaPlayer2.Player';
const ROOT = 'org.mpris.MediaPlayer2';

class SaturnPanel extends Applet.Applet {
    constructor(metadata, orientation, panelHeight, instanceId) {
        super(orientation, panelHeight, instanceId);
        this.setAllowedLayout(Applet.AllowedLayout.BOTH);
        this.actor.set_style_class_name('applet-box saturnix-panel');
        this.actor.set_vertical(orientation === St.Side.LEFT || orientation === St.Side.RIGHT);
        this.orientation = orientation;
        this.baseHeight = panelHeight;
        this.metadata = metadata;
        this.closed = false;
        this.owner = null;
        this.proxy = null;
        this.propSignal = 0;
        this.angle = 0;
        this.animation = 0;
        this.playing = false;
        this.lastSize = 0;
        this.artUri = '';
        this.tooltips = [];
        this.vinyl = new St.Icon({ icon_type: St.IconType.FULLCOLOR, icon_size: 24 });
        this.vinyl.set_pivot_point(.5,.5);
        this.artButton = this.makeButton(this.vinyl, 'SaturnNix – főablak / Open', () => this.restoreWindow());
        this.prev = this.control('media-skip-backward-symbolic','Előző / Previous','Previous');
        this.play = this.control('media-playback-start-symbolic','Lejátszás / Play','PlayPause');
        this.next = this.control('media-skip-forward-symbolic','Következő / Next','Next');
        this.resetArt();
        this.set_applet_tooltip('SaturnNix');
        this.actor.hide();
        this.watch = Gio.bus_watch_name(Gio.BusType.SESSION, NAME, Gio.BusNameWatcherFlags.NONE,
            (_bus,_name,owner) => this.appeared(owner),
            () => this.vanished());
        this.layoutTimer = Mainloop.timeout_add(180, () => {
            if (this.closed) return false;
            this.layout();
            return true;
        });
    }
    makeButton(child,tip,handler) {
        const button = new St.Button({ style_class:'saturnix-control', reactive:true, can_focus:true, track_hover:true, child:child });
        button.connect('clicked',handler);
        this.actor.add_actor(button);
        const tooltip = new Tooltips.Tooltip(button,tip);
        this.tooltips.push(tooltip);
        button._saturnTip = tooltip;
        return button;
    }
    control(icon,tip,method) {
        const image = new St.Icon({icon_name:icon, icon_type:St.IconType.SYMBOLIC, icon_size:16});
        const button = this.makeButton(image,tip,() => this.call(PLAYER,method));
        button._saturnImage = image;
        return button;
    }
    call(iface,method) {
        if (!this.owner || this.closed) return;
        Gio.DBus.session.call(this.owner,PATH,iface,method,null,null,Gio.DBusCallFlags.NO_AUTO_START,2000,null,
            (connection,result) => {try {connection.call_finish(result);} catch(e) {}});
    }
    appeared(owner) {
        if (this.closed) return;
        this.disconnectProxy();
        this.owner = owner;
        Gio.DBusProxy.new_for_bus(Gio.BusType.SESSION,Gio.DBusProxyFlags.DO_NOT_AUTO_START,null,owner,PATH,PLAYER,null,
            (_source,result) => {
                let proxy;
                try {proxy=Gio.DBusProxy.new_for_bus_finish(result);} catch(e) {return;}
                if (this.closed || owner !== this.owner) return;
                this.proxy=proxy;
                this.propSignal=proxy.connect('g-properties-changed',()=>this.refresh());
                this.refresh();
            });
    }
    disconnectProxy() {
        if(this.proxy && this.propSignal) this.proxy.disconnect(this.propSignal);
        this.propSignal=0; this.proxy=null;
    }
    vanished() {
        if(this.closed)return;
        this.owner=null;
        this.disconnectProxy();
        this.playing=false;
        this.stopAnimation();
        this.resetArt();
        this.actor.hide();
    }
    value(name,fallback) {
        if(!this.proxy)return fallback;
        const p=this.proxy.get_cached_property(name);
        return p ? p.deep_unpack() : fallback;
    }
    text(value) {
        return value && typeof value.deep_unpack==='function' ? value.deep_unpack() : value;
    }
    allowed(button,on) {
        button.reactive=on;
        button.can_focus=on;
        button.change_style_pseudo_class('insensitive',!on);
    }
    refresh() {
        this.playing=this.value('PlaybackStatus','Stopped')==='Playing';
        this.play._saturnImage.icon_name=this.playing?'media-playback-pause-symbolic':'media-playback-start-symbolic';
        this.play._saturnTip.set_text(this.playing?'Szünet / Pause':'Lejátszás / Play');
        this.allowed(this.prev,this.value('CanGoPrevious',false));
        this.allowed(this.next,this.value('CanGoNext',false));
        this.allowed(this.play,this.value('CanPlay',false)||this.value('CanPause',false));
        const meta=this.value('Metadata',{});
        const title=this.text(meta['xesam:title'])||'SaturnNix';
        const artists=this.text(meta['xesam:artist'])||[];
        this.artButton._saturnTip.set_text(title+(artists.length?' · '+artists.join(', '):''));
        const uri=this.text(meta['mpris:artUrl'])||'';
        if(uri!==this.artUri) {
            this.resetArt();
            if(uri.startsWith('file:///')) {
                try {
                    const f=Gio.File.new_for_uri(uri);
                    if(f.query_exists(null)) {this.vinyl.gicon=new Gio.FileIcon({file:f});this.artUri=uri;}
                } catch(e) {}
            }
        }
        this.layout();
    }
    resetArt() {
        this.artUri='';
        this.vinyl.gicon=new Gio.FileIcon({file:Gio.File.new_for_path(this.metadata.path+'/record.png')});
        this.angle=0;
        this.vinyl.set_rotation_angle(Clutter.RotateAxis.Z_AXIS,0);
    }
    playerWindows() {
        // Muffin is authoritative: Tk may report normal even for an iconic window.
        // Match only the SaturnNix main/mini windows, not other media players or dialogs.
        let windows=[];
        try {windows=global.display.get_tab_list(Meta.TabList.NORMAL_ALL,null);}
        catch(e) {windows=global.get_window_actors().map(actor=>actor.meta_window);}
        return windows.filter(w=>{
            if(!w)return false;
            const title=String(w.get_title()||'');
            const cls=String(w.get_wm_class()||'').toLowerCase();
            return (cls==='saturnnix'||cls==='toplevel'||cls==='') &&
                (title.startsWith('SaturnNix Audio Studio ')||title.startsWith('SaturnNix • '));
        });
    }
    minimized() {
        const windows=this.playerWindows();
        return windows.length>0 && windows.every(w=>w.minimized);
    }
    restoreWindow() {
        // Restore the actual native window even if Tk's cached state is stale.
        for(const window of this.playerWindows()) {
            if(window.minimized && String(window.get_title()).startsWith('SaturnNix Audio Studio ')) {
                window.unminimize();
                window.activate(global.get_current_time());
                break;
            }
        }
        this.call(ROOT,'Raise');
        this.actor.hide();
        this.stopAnimation();
    }
    layout() {
        if(this.closed || !this.owner || !this.proxy || !this.minimized()) {this.actor.hide();this.stopAnimation();return;}
        const panel=this.panel;
        if(!panel || !panel.actor) return;
        const vertical=this.orientation===St.Side.LEFT||this.orientation===St.Side.RIGHT;
        const scale=global.ui_scale||1;
        const length=vertical?panel.actor.height:panel.actor.width;
        const cross=vertical?panel.actor.width:panel.actor.height;
        if(length<1||cross<1)return;
        let occupied=0;
        // Only the native panel's unused extent may be used. Do not move or overlay other applets.
        for(const box of [panel._leftBox,panel._centerBox,panel._rightBox]) {
            if(!box)continue;
            for(const child of box.get_children()) {
                if(child===this.actor||!child.visible)continue;
                const preferred=vertical?child.get_preferred_height(-1):child.get_preferred_width(-1);
                const actual=vertical?child.height:child.width;
                occupied+=Math.max(0,Math.min(preferred[1], Math.max(preferred[0],actual)));
            }
        }
        const free=Math.max(0,length-occupied-16*scale);
        const ideal=Math.max(18,Math.min(34,Math.floor(cross/scale)-6));
        const chosen=Math.min(ideal,Math.floor((free/scale-16)/4));
        this.free=Math.round(free/scale);
        this.chosen=chosen;
        // Shrink the four controls together; hide and retry if no safe space remains.
        if(chosen<16) {this.actor.hide();this.stopAnimation();return;}
        if(chosen!==this.lastSize) {
            this.lastSize=chosen;
            for(const btn of [this.artButton,this.prev,this.play,this.next])btn.set_size(chosen*scale,chosen*scale);
            this.vinyl.icon_size=Math.max(16,chosen-2);
            for(const btn of [this.prev,this.play,this.next])btn._saturnImage.icon_size=Math.max(12,chosen-7);
        }
        this.actor.show();
        if(this.playing)this.startAnimation();else this.stopAnimation();
    }
    startAnimation() {
        if(this.animation)return;
        this.animation=Mainloop.timeout_add(50,()=>{
            if(this.closed||!this.playing||!this.actor.visible) {this.animation=0;return false;}
            this.angle=(this.angle+6)%360;
            this.vinyl.set_rotation_angle(Clutter.RotateAxis.Z_AXIS,this.angle);
            return true;
        });
    }
    stopAnimation() {
        if(this.animation){Mainloop.source_remove(this.animation);this.animation=0;}
    }
    on_panel_height_changed(){if(this.layoutTimer)this.layout();}
    on_orientation_changed(orientation){
        if(!this.vinyl)return;
        this.orientation=orientation;
        this.actor.set_vertical(orientation===St.Side.LEFT||orientation===St.Side.RIGHT);
        this.lastSize=0;this.layout();
    }
    on_applet_removed_from_panel() {
        this.closed=true;
        this.stopAnimation();
        if(this.layoutTimer)Mainloop.source_remove(this.layoutTimer);
        if(this.watch)Gio.bus_unwatch_name(this.watch);
        this.disconnectProxy();
        for(const tip of this.tooltips)tip.destroy();
    }
}
function main(metadata,orientation,panelHeight,instanceId) {
    return new SaturnPanel(metadata,orientation,panelHeight,instanceId);
}
