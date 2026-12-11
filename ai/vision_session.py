"""A new, ephemeral ChatGPT-authenticated visual player for one game only."""
import base64
import json
import os
import queue
import shutil
import subprocess
import threading
import time
from pathlib import Path


BASE = ("You are a player in a browser-game usability session. Your only source of "
        "information is the supplied game screenshot, your own previous screenshots, "
        "and your own previous actions in this session. Never use tools, files, the "
        "internet, other players or prior sessions. Select your own mouse/keyboard "
        "inputs as if playing. The research operator only performs the inputs you "
        "request. Give only the requested JSON. Do not give private deliberations.")


class Player:
    def __init__(self, cwd, model=None):
        clean = {k:v for k,v in os.environ.items() if not k.startswith(
            ('OPENAI_', 'CODEX_THREAD', 'CODEX_TURN', 'CODEX_SPAWN', 'CODEX_PARENT'))}
        self.empty = str(Path(cwd).resolve())
        args = [shutil.which('codex'), 'app-server', '--stdio']
        for flag in ('memories','plugins','shell_tool','multi_agent','unified_exec'):
            args += ['--disable',flag]
        args += ['-c','web_search="disabled"','-c','project_doc_max_bytes=0']
        self.p = subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL, text=True, encoding='utf-8', cwd=self.empty, env=clean,
            creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        self.queue = queue.Queue()
        def drain():
            for line in self.p.stdout:
                self.queue.put(json.loads(line))
            self.queue.put(None)
        threading.Thread(target=drain,daemon=True).start()
        self.counter = 0
        self.request('initialize',{'clientInfo':{'name':'pixel_playtest','title':'Pixel playtest','version':'1'}})
        self.write({'method':'initialized','params':{}})
        try:
            auth = self.request('account/read',{'refreshToken':False})['account']
            if (auth or {}).get('type') != 'chatgpt':
                raise RuntimeError('A ChatGPT-authenticated local session is required')
            self.models = self.request('model/list',{'limit':100})['data']
            model = model or next(m['model'] for m in self.models if m['isDefault'])
            params = dict(model=model,cwd=self.empty,approvalPolicy='never',sandbox='read-only',
                ephemeral=True,baseInstructions=BASE,developerInstructions='Only respond to the experiment interface. Use no tools.',
                config={'features.memories':False,'features.shell_tool':False,'features.plugins':False,'project_doc_max_bytes':0})
            response = self.request('thread/start',params)
            self.model = response['model']
            self.id = response['thread']['id']
            self.sources = response.get('instructionSources',[])
            if self.sources:
                raise RuntimeError('Unexpected external instructions attached: '+str(len(self.sources)))
        except Exception:
            self.close()
            raise

    def write(self, obj):
        self.p.stdin.write(json.dumps(obj,ensure_ascii=True)+'\n')
        self.p.stdin.flush()

    def next(self, timeout=100):
        obj=self.queue.get(timeout=timeout)
        if obj is None:
            raise RuntimeError('Codex app-server ended')
        if 'method' in obj and 'id' in obj:
            self.write({'id':obj['id'],'error':{'code':-32601,'message':'Player tools disabled'}})
            raise RuntimeError('Unexpected model tool or permission request')
        return obj

    def request(self,method,params):
        self.counter+=1
        self.write({'id':self.counter,'method':method,'params':params})
        while True:
            obj=self.next()
            if obj.get('id')==self.counter:
                if 'error' in obj:
                    raise RuntimeError(str(obj['error'])[:750])
                return obj['result']

    def ask(self, prompt, png, schema):
        start=time.monotonic()
        inputs=[{'type':'text','text':prompt,'text_elements':[]},
            {'type':'image','url':'data:image/png;base64,'+base64.b64encode(png).decode()}]
        turn=self.request('turn/start',dict(threadId=self.id,input=inputs,effort='low',outputSchema=schema))['turn']
        answer=None
        while time.monotonic()-start<140:
            msg=self.next(timeout=140)
            kind=msg.get('method','')
            par=msg.get('params',{})
            if par.get('turnId',turn['id'])!=turn['id']:
                continue
            if kind in ('item/started','item/completed'):
                item=par['item']
                if item['type'] not in ('userMessage','agentMessage','reasoning','plan'):
                    raise RuntimeError('Nonvisual player item: '+item['type'])
                if item['type']=='agentMessage' and kind=='item/completed':
                    answer=item['text']
            if kind=='turn/completed':
                if par['turn']['status']!='completed' or answer is None:
                    raise RuntimeError('Player turn failed: '+str(par['turn'].get('error'))[:450])
                return json.loads(answer),turn['id'],round(time.monotonic()-start,3)
        raise TimeoutError('Player turn did not finish')

    def close(self):
        if self.p.poll() is None:
            self.p.terminate()
            self.p.wait(timeout=12)
