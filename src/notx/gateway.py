"""Local authenticated HTTP API gateway."""
from __future__ import annotations
import json,secrets
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from .agent import respond
from .config import load_config,save_config
from .safety import require_running

class Handler(BaseHTTPRequestHandler):
    server_version="NotXGateway"
    def send_json(self,status,payload):
        body=json.dumps(payload).encode()
        self.send_response(status); self.send_header("Content-Type","application/json"); self.send_header("Content-Length",str(len(body))); self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        if self.path=="/health": self.send_json(200,{"status":"ok","agent":"NotX"})
        else: self.send_json(404,{"error":"not_found"})
    def do_POST(self):
        if self.path!="/v1/chat/completions": self.send_json(404,{"error":"not_found"}); return
        cfg=load_config(); token=cfg.get("gateway",{}).get("api_token","")
        if not token or not secrets.compare_digest(self.headers.get("Authorization",""),"Bearer "+token):
            self.send_json(401,{"error":"unauthorized"}); return
        try:
            require_running()
            size=int(self.headers.get("Content-Length","0"))
            if size<1 or size>1_000_000: self.send_json(400,{"error":"invalid_body_size"}); return
            data=json.loads(self.rfile.read(size).decode())
            if not isinstance(data,dict):
                self.send_json(400,{"error":"request body must be a JSON object"}); return
            messages=data.get("messages",[])
            if not isinstance(messages,list):
                self.send_json(400,{"error":"messages must be an array"}); return
            user=[m.get("content","") for m in messages if isinstance(m,dict) and m.get("role")=="user"]
            if not user or not isinstance(user[-1],str) or not user[-1].strip():
                self.send_json(400,{"error":"a non-empty user message is required"}); return
            answer=respond(user[-1])
            self.send_json(200,{"id":"notx-chat","object":"chat.completion","choices":[{"index":0,"message":{"role":"assistant","content":answer},"finish_reason":"stop"}]})
        except (ValueError,RuntimeError,json.JSONDecodeError) as exc: self.send_json(503,{"error":str(exc)})
    def log_message(self,fmt,*args): print("[NotX API] "+fmt%args)

def serve(host="127.0.0.1",port=8765):
    if host not in ("127.0.0.1","localhost","::1"): raise RuntimeError("Gateway is localhost-only in this build.")
    cfg=load_config(); gateway=cfg.setdefault("gateway",{}); token=gateway.get("api_token") or secrets.token_urlsafe(32)
    gateway["api_token"]=token; save_config(cfg)
    print(f"NotX API: http://{host}:{port}\nBearer token (keep private): {token}\nCtrl+C to stop.")
    server=ThreadingHTTPServer((host,port),Handler)
    try: server.serve_forever()
    except KeyboardInterrupt: print("\nNotX API stopped.")
    finally: server.server_close()
