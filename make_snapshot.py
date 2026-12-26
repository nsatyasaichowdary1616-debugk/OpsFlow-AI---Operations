"""Build standalone read-only evidence from a disposable demo. Run as a separate process."""
import os,tempfile,html
from pathlib import Path
from fastapi.testclient import TestClient

def capture():
    from api import app
    panels=[]
    with TestClient(app) as client:
        def api(path,**kwargs):
            response=client.request("POST" if kwargs else "GET","/api/v1"+path,**kwargs)
            response.raise_for_status()
            return response.json()
        def panel(timing,title,d,notes,facts):
            h=html.escape
            ledger=''.join(f'<span class="{h(v)}">[{i:02}] {h(v)}</span>' for i,v in enumerate(d['steps'],1))
            rows=''.join(f'<tr><th>{h(k)}</th><td>{h(str(v))}</td></tr>' for k,v in facts)
            panels.append(f'<section><small>{timing} · {h(d["doc_number"])}</small><h1>{title}</h1><p>{notes}</p><article>{ledger}</article><table>{rows}</table><footer>correlation_id {d["correlation_id"]}<br>SHA-256 {d["file_sha256"]}</footer></section>')
        docs=api('/state')['documents']
        d=docs[0]
        assert d['doc_number']=='INV-2026-245'
        url='/documents/'+d['id']
        panel('00–20s','Ingest & validate',d,'The simulated inbox commits the record before review. An acknowledgement is ready, with delivery locked.',[('Vendor',d['vendor_id']),('Verified arithmetic','₹41,101.69 + ₹7,398.31 = ₹48,500.00'),('Draft',d['mail']['body'])])
        dup=api('/ingestions',files={'file':(d['filename'],client.get('/api/v1'+url+'/file').content)},headers={'Idempotency-Key':'snapshot'})
        assert dup['duplicate_check']['original']==d['id']
        semantic=next(x for x in docs if x['duplicate_check'].get('method')=='Business key')
        panel('20–36s','Block the second submission',dup,'A new request reused the file bytes. A separate seeded copy demonstrates matching by vendor, document number, date and total.',[('Match',dup['duplicate_check']['method']),('Original ID',d['id']),('Blocked attempt ID',dup['id']),('Business-key example',semantic['doc_number']+' · '+semantic['status'])])
        d=api(url+'/decision',json=dict(version=d['version'],decision='approved'))
        states=[]
        for action in ['dry-run','send']:
            mail=d['mail'].copy();mail.pop('status')
            d=api(url+'/mail',json=dict(**mail,version=d['version'],action=action))
            states.append(d['mail']['status'])
        panel('36–62s','Approve & resume',d,'The invoice exceeds the ₹35,000 policy limit. Human approval completes step 09 and unlocks the confirmation. No email leaves demo mode.',[('Reviewer decision',d['status']),('Document version',d['version']),('Outbox',' → '.join(states)),('Confirmation',d['mail']['subject'])])
        d=next(x for x in docs if x['doc_number']=='INV-2026-243')
        url='/documents/'+d['id']
        fields={k:d[k] for k in ['doc_type','vendor_id','doc_number','doc_date','currency','totals','line_items']}
        fields['totals']['tax']=495000
        edit=api(url+'/edit',json=dict(version=d['version'],fields=fields))
        final=api(url+'/replay?version='+str(edit['version']),json={})
        events=[x['event'] for x in api('/state')['logs'] if x['correlation_id']==d['correlation_id']]
        assert not final['validation'] and len(events)==3
        panel('62–85s','Correct & replay',final,'Correcting the tax clears the validation error. Replay preserves the audit trail and keeps human approval pending.',[('Initial issue',d['validation'][0]),('Tax correction','₹5,150 → ₹4,950'),('Validation','₹27,500 + ₹4,950 = ₹32,450'),('Same trace',' → '.join(reversed(events)))])
    return ''.join(panels)
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as temp:
        os.environ.update(MODE='demo',DATA_DIR=temp,DATABASE_URL='sqlite:///'+temp+'/snapshot.db',PROVIDER='local',DEMO_AI='0',S3_ENDPOINT='')
        content=capture()
    Path('OFFLINE_DEMO.html').write_text("""<!DOCTYPE html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src 'none';style-src 'unsafe-inline'"><title>OpsFlow AI · Offline snapshot</title>
<style>body{margin:0;background:#eef2f7;font:16px/1.5 system-ui;color:#17233a}header{position:sticky;top:0;padding:16px 6%;background:#fff;border-bottom:1px solid #cbd5e1}b,small{color:#4f46e5}strong{display:inline-block;color:#92400e;background:#fff2d2;font-size:12px;padding:5px 10px;margin-left:15px}section{max-width:900px;margin:30px auto;padding:4%;border:1px solid #cbd5e1;border-radius:14px;background:white}h1{margin:8px 0}article{display:flex;flex-wrap:wrap;gap:5px;margin:20px 0}span{background:#f1f5f9;padding:5px;font:12px monospace}.complete,.approved{background:#d9f9f3;color:#086960}.exception,.blocked,.waiting{color:#92400e;background:#ffedd5}table{width:100%;text-align:left;border-collapse:collapse}td,th{padding:12px;border-bottom:1px solid #cbd5e1;overflow-wrap:anywhere;white-space:pre-line}td{font-variant-numeric:tabular-nums}footer{margin-top:20px;font:12px/2 monospace;color:#53627c;overflow-wrap:anywhere}</style><header><b>OpsFlow AI</b><strong>READ-ONLY · SIMULATED MODE</strong> &nbsp; Scroll for all four scenarios</header>"""+content+'</html>',encoding='utf8')
