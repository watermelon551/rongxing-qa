"""只停止本目录下启动的蓉行问答实例。"""
from pathlib import Path
import psutil
root=Path(__file__).resolve().parent
for p in psutil.process_iter(['name']):
 try:
  if (p.info['name'] or '').lower() not in ('python.exe','pythonw.exe'): continue
  args=p.cmdline()
  if not args or args[-1]!='app.py' or Path(p.cwd()).resolve()!=root: continue
  if not any(c.laddr.port==7866 and c.status==psutil.CONN_LISTEN for c in p.net_connections(kind='tcp')):continue
  p.terminate();p.wait(8)
  print('Local demo stopped.')
 except (psutil.NoSuchProcess,psutil.AccessDenied):continue
