"""Single-worker, atomic on-disk queue; restored jobs require an explicit resume."""
import json, os, queue, tempfile, time, uuid
from pathlib import Path
from engine import FORMATS, supported_url, quality_args

def clean_job(job):
    if not isinstance(job,(list,tuple)) or len(job)!=8: raise ValueError('Invalid job')
    source,folder,fmt,norm,local,trim,rec,config=job
    if not all(isinstance(s,str) and 0<len(s)<=4096 and '\0' not in s for s in (source,folder)) or fmt not in FORMATS: raise ValueError('Invalid source')
    if not all(type(v) is bool for v in (norm,local,trim,rec)) or not isinstance(config,dict): raise ValueError('Invalid options')
    c={k:config.get(k,False) is True for k in ('sponsor','artwork','playlist')}
    for k in ('threads','fragments'):
        v=config.get(k,2); c[k]=max(1,min(4,v)) if type(v) is int else 2
    c['bitrate']=config.get('bitrate'); c['sample_rate']=config.get('sample_rate'); c['wave_bits']=config.get('wave_bits'); c['channels']=config.get('channels')
    identifier=config.get('job_id'); c['job_id']=identifier if isinstance(identifier,str) and len(identifier)==32 and all(ch in '0123456789abcdef' for ch in identifier) else uuid.uuid4().hex
    quality_args(fmt,c['bitrate'],c['sample_rate'],norm,c['wave_bits'],c['channels'])
    if local: source=str(Path(source).expanduser().absolute())
    else: supported_url(source,c['playlist'])
    return (source,folder,fmt,norm,local,trim,rec,c)

class DurableQueue(queue.Queue):
    def __init__(self,path,maxsize=100):
        super().__init__(maxsize)
        self.path=Path(path); self.path.parent.mkdir(parents=True,exist_ok=True)
        self.lockfile=self.path.with_suffix('.lock').open('a+b')
        try:
            if os.name=='nt':
                import msvcrt
                self.lockfile.seek(0,2)
                if self.lockfile.tell()==0: self.lockfile.write(b'0'); self.lockfile.flush()
                self.lockfile.seek(0); msvcrt.locking(self.lockfile.fileno(),msvcrt.LK_NBLCK,1)
            else:
                import fcntl
                fcntl.flock(self.lockfile.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
        except OSError:
            self.lockfile.close(); raise RuntimeError('A SaturnNix már fut.') from None
        self.active=None; self.failed=[]; self.restored=False; self.interrupted=False; self.warning=None
        if self.path.exists():
            try:
                if self.path.stat().st_size>2_000_000: raise ValueError('Oversized queue')
                data=json.loads(self.path.read_text(encoding='utf-8'))
                if data.get('version')!=1 or not isinstance(data.get('pending'),list) or len(data['pending'])>maxsize+1: raise ValueError('Invalid queue')
                items=data['pending']; self.interrupted=data.get('active') is not None
                if self.interrupted: items=[data['active']]+items
                valid=[clean_job(item) for item in items]
                failures=data.get('failed',[])
                if not isinstance(failures,list) or len(failures)>20: raise ValueError('Invalid failures')
                for item in failures:
                    if not isinstance(item,dict) or not isinstance(item.get('id'),str) or not isinstance(item.get('error'),str) or not isinstance(item.get('category'),str): raise ValueError('Invalid failure')
                    self.failed.append({'id':item['id'],'job':clean_job(item['job']),'error':item['error'][:1000],'category':item['category'][:100]})
                self.queue.extend(valid); self.unfinished_tasks=len(valid); self.restored=bool(valid)
            except (OSError,ValueError,TypeError,AttributeError,KeyError):
                self.failed=[]; self.warning='A várólista nem olvasható; a régi fájl megőrizve.'
                try: os.replace(self.path,self.path.with_name(f'{self.path.name}.invalid-{time.time_ns()}'))
                except OSError: self.close(); raise
    def _save(self,pending,active,failed=None):
        payload={'version':1,'pending':list(pending),'active':active,'failed':self.failed if failed is None else failed}
        tmp=None
        try:
            with tempfile.NamedTemporaryFile(dir=self.path.parent,delete=False,mode='w',encoding='utf-8') as f:
                tmp=Path(f.name); json.dump(payload,f,ensure_ascii=False); f.flush(); os.fsync(f.fileno())
            os.replace(tmp,self.path)
        finally:
            if tmp is not None: tmp.unlink(missing_ok=True)
    def _put(self,item):
        item=clean_job(item)
        if any(x[-1]['job_id']==item[-1]['job_id'] for x in [*self.queue,self.active] if x is not None): item[-1]['job_id']=uuid.uuid4().hex
        self._save([*self.queue,item],self.active)
        self.queue.append(item)
    def _get(self):
        if self.active is not None: raise RuntimeError('Another active job')
        item=self.queue[0]
        self._save(list(self.queue)[1:],item)
        self.active=item; return self.queue.popleft()
    def finish(self,keep=False,error=None):
        with self.all_tasks_done:
            if self.active is None: raise ValueError('No active job')
            pending=list(self.queue)
            if keep: pending.insert(0,self.active)
            failed=list(self.failed)
            if error is not None and not keep:
                category,detail=error
                failed=([{'id':uuid.uuid4().hex,'job':self.active,'category':str(category)[:100],'error':str(detail)[:1000]}]+failed)[:20]
            self._save(pending,None,failed)
            self.failed=failed
            if keep: self.queue.appendleft(self.active)
            else: self.unfinished_tasks-=1
            self.active=None; self.not_full.notify_all(); self.not_empty.notify_all()
            if not self.unfinished_tasks: self.all_tasks_done.notify_all()
    def retry_failed(self,identifier):
        with self.all_tasks_done:
            record=next((x for x in self.failed if x['id']==identifier),None)
            if record is None: return False
            if self.maxsize and len(self.queue)>=self.maxsize: raise queue.Full
            item=clean_job(record['job']); failed=[x for x in self.failed if x['id']!=identifier]
            self._save([*self.queue,item],self.active,failed)
            self.failed=failed; self.queue.append(item); self.unfinished_tasks+=1; self.not_empty.notify()
            return True
    def dismiss_failed(self,identifier):
        with self.all_tasks_done:
            failed=[x for x in self.failed if x['id']!=identifier]
            if len(failed)==len(self.failed): return False
            self._save(self.queue,self.active,failed); self.failed=failed; return True
    def _remove_pending_locked(self,identifier):
        pending=[x for x in self.queue if x[-1]['job_id']!=identifier]
        removed=len(self.queue)-len(pending)
        if not removed:return False
        self._save(pending,self.active);self.queue.clear();self.queue.extend(pending)
        self.unfinished_tasks-=removed;self.not_full.notify_all()
        if not self.unfinished_tasks:self.all_tasks_done.notify_all()
        return True
    def remove_pending(self,identifier):
        with self.all_tasks_done:return self._remove_pending_locked(identifier)
    def cancel_job(self,identifier,cancel):
        with self.all_tasks_done:
            if self.active is not None and self.active[-1]['job_id']==identifier:
                cancel.set();return 'active'
            return 'pending' if self._remove_pending_locked(identifier) else None
    def task_done(self): self.finish()
    def clear_pending(self):
        with self.all_tasks_done:
            self._save([],self.active); self.unfinished_tasks-=len(self.queue); self.queue.clear()
            self.not_full.notify_all()
            if not self.unfinished_tasks: self.all_tasks_done.notify_all()
    def close(self):
        if not self.lockfile.closed: self.lockfile.close()
