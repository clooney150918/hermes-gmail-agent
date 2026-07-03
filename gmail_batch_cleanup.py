#!/usr/bin/env python3
import json, subprocess, sys
BIN='/root/.local/bin/himalaya'
NOISE={
 'notifications@github.com','noreply@github.com','posts-recap@mail.instagram.com','stories-recap@mail.instagram.com',
 'follow-suggestions@mail.instagram.com','notification@priority.instagram.com','notification@priority.facebookmail.com',
 'friendsuggestion@facebookmail.com','hello@send.vidiq.com','updates@okx.com','news@info.mexc.com',
 'discover@airbnb.com','googleplay-noreply@google.com','marketing@mail.bybit.com',
 'posts-recaps@mail.instagram.com','pluuug@pluuug.com','noreply@pdfaid.com','no-reply@strike.me',
 'hello@mail.miricanvas.com'
}
INFO={
 'notifications@replit.com','contact@mail.replit.com','no-reply@email.claude.com','Coursera@m.learn.coursera.org',
 'hello@news.railway.app','hello@notify.railway.app','googlecloud@google.com','googleaistudio-noreply@google.com',
 'googleone-noreply@google.com','onboarding@mem0.dev','taranjeet@mem0.io','notify@appsheet.com',
 'no_reply@email.heygen.com','marketing@meeting.ai','kling@user-service.klingai.com','contact@napkin.ai','noreply@netlify.com',
 'marie@tally.so','drive-shares-dm-noreply@google.com','official.fitmarketing-gmail.com@send.stibee.com',
 'feedback@flex.team'
}
IMPORTANT={
 'no-reply@accounts.google.com','advisory-notifications-noreply@google.com','PlatformNotifications-noreply@google.com',
 'no-reply@contabo.com','support@contabo.com','noreply@auth.contabo.com','no-reply@identity.oci.oraclecloud.com',
 'no-reply@organizations.oci.oraclecloud.com','noreply@verify.signup.us-ashburn-1.oci.oraclecloud.com','noreply@x.ai','verify@x.com',
 'invoice+statements@mail.anthropic.com'
}

def envs(page=500):
    out=subprocess.check_output([BIN,'envelope','list','--folder','INBOX','--output','json','--page-size',str(page)], stderr=subprocess.DEVNULL)
    return json.loads(out or '[]')

def chunks(xs,n=40):
    for i in range(0,len(xs),n): yield xs[i:i+n]

def move(target, ids, seen=False):
    moved=0
    for batch in chunks(ids):
        if seen:
            subprocess.run([BIN,'flag','add',*batch,'--flag','seen'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        r=subprocess.run([BIN,'message','move',target,*batch,'--folder','INBOX'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if r.returncode==0: moved += len(batch)
    return moved

items=envs(500)
buckets={'중요':[], '정보':[], '기타':[]}
for m in items:
    frm=(m.get('from') or {}).get('addr','')
    subj=(m.get('subject') or '')
    mid=str(m.get('id') or '')
    if not mid: continue
    low=subj.lower()
    if frm in IMPORTANT or any(k in low for k in ['error','stopped','실패','중지','보안','security','login','로그인','verification','verify','인증','mandatory','action required','payment','billing','invoice']):
        buckets['중요'].append(mid)
    elif frm in NOISE:
        buckets['기타'].append(mid)
    elif frm in INFO:
        buckets['정보'].append(mid)

res={}
res['중요']=move('중요', buckets['중요'])
res['정보']=move('정보', buckets['정보'])
res['기타']=move('기타', buckets['기타'], seen=True)
import os
if os.environ.get('GMAIL_TIDY_SILENT') != '1':
    print(json.dumps(res, ensure_ascii=False))
