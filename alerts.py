"""Personal job digest. Python 3.10+, Windows 10/11. No pip packages."""
import sys, os, re, json, ssl, smtplib, subprocess, html, logging, shutil
from datetime import datetime, timezone, timedelta
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
from concurrent.futures import ThreadPoolExecutor
from email.message import EmailMessage
ROOT=Path(__file__).resolve().parent
STATE=Path(os.getenv("JOBPULSE_STATE_DIR") or Path(os.getenv("LOCALAPPDATA",str(ROOT)))/"MohanJobAlerts")
STATE.mkdir(parents=True,exist_ok=True)
IST=timezone(timedelta(hours=5,minutes=30))
logging.basicConfig(filename=STATE/"alerts.log",level=logging.INFO,format="%(asctime)s %(message)s")
CFG_PATH=ROOT/"settings.json"
if not CFG_PATH.exists():CFG_PATH=ROOT/"settings.example.json"
CFG=json.loads(CFG_PATH.read_text(encoding="utf-8-sig"))
MAIL=os.getenv("GMAIL_EMAIL",CFG["email"]).strip()
CURL=str(Path(os.environ["SystemRoot"])/"System32/curl.exe") if os.name=="nt" else "curl"
HAS_CURL=bool(shutil.which(CURL) or (os.name=="nt" and Path(CURL).exists()))
def rx(p,s): return re.search(p,s,re.I)
def get(url):
    if HAS_CURL:
        raw=subprocess.check_output([CURL,'-q','-fsS','--proto','=https','--connect-timeout','8','--max-time','24',url],stderr=subprocess.DEVNULL,timeout=28)
        return json.loads(raw)
    if not url.startswith('https://'):raise ValueError('HTTPS required')
    with urlopen(Request(url,headers={'User-Agent':'JobPulse/1.0'}),timeout=24,context=ssl.create_default_context()) as resp:
        return json.loads(resp.read())
def fresh(stamp,now):
    try:return timedelta(0)<=now-datetime.fromisoformat(stamp.replace('Z','+00:00'))<=timedelta(hours=72)
    except (ValueError,TypeError,AttributeError):return False
def norm(s):return re.sub('[^a-z0-9]','',s.lower())
def citymode(loc,mode):
    m={'remote':'Remote','onsite':'Onsite','hybrid':'Hybrid'}.get(norm(mode or ''))
    if not m:return
    if rx(r'\b(usa|canada|australia|europe|uk|indiana)\b',loc):return
    for rank,(city,p) in enumerate([('Hyderabad','hyderabad|secunderabad'),('Bengaluru','bangalore|bengaluru'),('Pune','pune'),('Chennai','chennai')]):
        if rx(r'\b('+p+r')\b',loc):return (0 if m=='Remote' else rank,city,m)
    if m=='Remote' and rx(r'\bindia\b',loc):return (0,'India',m)
def target(title):
    return rx(r'full[ -]?stack|backend|back.end|MERN|node\.?js|python|computer vision|software (developer|engineer)|AI (applications? |software )?engineer|machine learning engineer|applied AI|web developer',title) and not rx(r'\b(intern|lead|manager|staff|principal|test|QA|SDET|architect|director|contract|android|ios|sales|support|internship|trainee)\b',title)
def assess(company,title,loc,mode,stamp,body,url,perm,salary='',source=''):
    place=citymode(loc,mode)
    if not place or not target(title) or not url:return
    if urlsplit(url).hostname not in ('jobs.ashbyhq.com','jobs.smartrecruiters.com','apply.smartrecruiters.com') or not url.startswith('https://'):return
    body=' '.join(html.unescape(re.sub('<[^>]+>',' ',body)).split())
    summary=(body[:217].rsplit(' ',1)[0]+'...') if len(body)>220 else body
    if rx(r'fixed.term|contract.to.hire|temporary (position|role)|part.time (role|position)|employment type.{0,15}contract|pay (a |the )?(registration|application) fee|security deposit|telegram\.me|t\.me/',body):return
    if not perm and not rx(r'\bpermanent\b|indefinite contract',body):return
    yrs=rx(r'\b(\d{1,2})\s*\+?\s*(?:(?:to|[-–—])\s*(\d{1,2})\+?)?\s*(?:years?|yrs?)\b(?!\s*(?:ago|since|old|of existence))',body)
    if not yrs or not 2<=int(yrs[1])<=5:return
    exp=yrs[0]
    pay=rx(r'(\d+(?:\.\d+)?)\s*(?:LPA|lakhs?|L)?\s*(?:to|[-–—])\s*(?:₹|INR)?\s*(\d+(?:\.\d+)?)\s*(?:LPA|lakhs? (?:per annum|p.a.))\b',salary+' '+body)
    if pay:
        if float(pay[1])>15 or float(pay[2])<9:return
        salary=pay[1]+'–'+pay[2]+' LPA'
    elif salary:
        nums=[float(x.replace(',','')) for x in re.findall(r'[\d,]+(?:\.\d+)?',salary) if x.strip(',')]
        if not rx('INR|₹',salary) or not nums or min(nums)>1500000 or max(nums)<900000:return
    elif rx(r'₹\s*\d|\d+\s*LPA\b|INR\s*\d',body):return
    text=title+' '+body
    hits=[s for s,p in CFG['skills'].items() if rx(p,text)]
    gaps=[s for s in CFG['check'] if rx(r'\b'+re.escape(s)+r'\b',text)]
    if not any(x in hits for x in ['Python','Node.js','MERN','React','OpenCV','YOLO','PyTorch','FastAPI']):return
    relevant=bool(rx('computer vision|object detection|video analytics|traffic|e-commerce|ecommerce|full.stack|MERN|restful|rest api|image processing|CRM|geospatial',text))
    score=min(96,48+min(len(hits),7)*5+10*relevant+(8 if int(yrs[1])<=3 else 4 if int(yrs[1])==4 else -5)-min(len(gaps),5)*3)
    if score<65:return
    rank,city,m=place
    days=rx(r'(?:one|two|three|four|five|six|[1-6])(?:\s*[-–]\s*[1-6])?\s*days?\b.{0,26}?(?:office|onsite|on-site)',body)
    if days and m=='Remote':return
    if days:m+=' · '+days[0]
    date=datetime.fromisoformat(stamp.replace('Z','+00:00')).astimezone(IST).strftime('%d %b %Y %H:%M')
    return dict(company=company,title=title,city=city,mode=m,date=date,exp=exp,pay=salary or 'Undisclosed',score=score,hits=', '.join(hits[:7]),gaps=', '.join(gaps[:4]) or 'None identified',url=url,rank=rank,key=norm(company+title),summary=summary,source=source)
def fetch(item,now):
    provider,b=item
    out=[]
    try:
        if provider=='ashby':
            data=get('https://api.ashbyhq.com/posting-api/job-board/'+b+'?includeCompensation=true')
            for j in data['jobs']:
                if not fresh(j.get('publishedAt'),now) or j.get('employmentType')!='FullTime' or not j.get('isListed'):continue
                for loc in [j['location']]+[l.get('location','') for l in j.get('secondaryLocations') or []]:
                    x=assess(b,j['title'],loc,j.get('workplaceType'),j['publishedAt'],j.get('descriptionPlain') or '',j.get('applyUrl'),True,(j.get('compensation') or {}).get('scrapeableCompensationSalarySummary') or '','Ashby')
                    if x:out.append(x);break
        else:
            base='https://api.smartrecruiters.com/v1/companies/'+b+'/postings'
            for offset in range(0,1000,100):
                data=get(base+'?country=in&limit=100'+('&offset='+str(offset) if offset else ''))
                for j in data['content']:
                    if not fresh(j.get('releasedDate'),now) or not target(j['name']):continue
                    if j.get('typeOfEmployment',{}).get('id')!='permanent':continue
                    d=get(base+'/'+j['id'])
                    loc=d['location']
                    if not d.get('active') or loc.get('country','').lower()!='in' or not fresh(d['releasedDate'],now):continue
                    if d['typeOfEmployment']['id']!='permanent' or norm(d['typeOfEmployment']['label'])!='fulltime':continue
                    mode='Hybrid' if loc.get('hybrid') else 'Remote' if loc.get('remote') else 'Onsite' if loc.get('remote')==loc.get('hybrid')==False else ''
                    body=' '.join(v.get('text') or '' for v in d['jobAd']['sections'].values() if isinstance(v,dict))
                    x=assess(d['company']['name'],d['name'],loc.get('city','')+' India',mode,d['releasedDate'],body,d.get('applyUrl'),True,'','SmartRecruiters')
                    if x:out.append(x)
                if offset+100>=data['totalFound'] or not data['content'] or all(not fresh(j.get('releasedDate'),now) for j in data['content']):break
        return out,''
    except Exception as e:
        logging.warning('%s %s',b,str(e)[:200])
        return out,b
def verify(x):
    try:
        if HAS_CURL:
            result=subprocess.run([CURL,'-q','-fsSL','--proto','=https','--proto-redir','=https','--max-redirs','4','--max-time','18','-w','\n%{url_effective}',x['url']],capture_output=True,timeout=22,check=True)
            body,final=result.stdout.decode('utf8','replace').rsplit('\n',1)
        else:
            if not x['url'].startswith('https://'):return False
            with urlopen(Request(x['url'],headers={'User-Agent':'JobPulse/1.0'}),timeout=18,context=ssl.create_default_context()) as resp:
                final=resp.geturl()
                body=resp.read().decode('utf8','replace')
        return bool(body) and final.startswith('https://') and urlsplit(final).hostname in ('jobs.ashbyhq.com','jobs.smartrecruiters.com','apply.smartrecruiters.com') and len(urlsplit(final).path.strip('/').split('/'))>=2 and not rx('job is no longer available|no longer accepting applications|posting has expired|job has expired|job not found',body)
    except Exception:return False
def digest(rows,now,errors,n,skipped):
    status=f'{len(rows)} new matches' if rows else ('Search unavailable' if len(errors)==n else 'No new verified matches')
    heading='Job Alerts | '+now.strftime('%d %b %Y')+' | '+status
    info=f'{n-len(errors)}/{n} employer feeds completed. Last 72 hours ending '+now.strftime('%d %b %Y %H:%M IST')+f'. Unverified links skipped: {skipped}.'
    if errors:info+=' Incomplete feeds: '+', '.join(errors)+'.'
    esc=html.escape
    msg='<html><body style="font:15px Arial;color:#142942"><h2>'+esc(heading)+'</h2><p>'+esc(info)+'</p>'
    if rows:
        msg+='<table cellpadding="9" style="border-collapse:collapse;width:100%" border="1" bordercolor="#cbd5e1"><tr bgcolor="#e6f3fa" align="left"><th>Role &amp; details</th><th>Location / mode</th><th>Posted IST</th><th>Experience / pay</th><th>Fit &amp; skills</th><th>Apply directly</th></tr>'
        for i,x in enumerate(rows):
            v={k:esc(str(val)) for k,val in x.items()}
            src=f' · {v["source"]}' if x.get('source') else ''
            summary_html=f'<br><span style="color:#475569;font-size:13px">{v["summary"]}</span>' if x.get('summary') else ''
            msg+='<tr><td>'+('<b>Top pick</b><br>' if i<3 else '')+'<a href="{url}" target="_blank" rel="noopener noreferrer"><b>{title}</b></a><br>{company}{src}{summary_html}</td><td>{city}<br>{mode}</td><td>{date}</td><td>{exp}<br>{pay}</td><td><b>{score}%</b><br>Matched: {hits}<br><span style="color:#64748b;font-size:13px">Check: {gaps}</span></td><td align="center"><a href="{url}" target="_blank" rel="noopener noreferrer" style="display:inline-block;padding:8px 14px;background:#0b57d0;color:#ffffff;text-decoration:none;border-radius:4px;font-weight:bold;white-space:nowrap">Apply Now</a><br><span style="font-size:11px;color:#64748b;word-break:break-all"><a href="{url}" target="_blank" rel="noopener noreferrer">{url}</a></span></td></tr>'.format(src=src,summary_html=summary_html,**v)
        msg+='</table>'
    msg+='<p>Estimated fit uses your saved skills and project areas. Review requirements and pay on the employer page. No applications submitted.</p></body></html>'
    return heading,msg
def plain_digest(title,rows):
    lines=[title,'']
    if not rows:lines.append('No new verified matches in this run.')
    for i,x in enumerate(rows,1):
        lines.extend([
            f"{i}. {x['title']} — {x['company']}"+(f" ({x['source']})" if x.get('source') else ''),
            f"   Location: {x['city']} | {x['mode']} | Posted: {x['date']} IST",
            f"   Experience: {x['exp']} | Pay: {x['pay']} | Fit: {x['score']}%",
            f"   Matched skills: {x['hits']} | Check: {x['gaps']}",
            *( [f"   Details: {x['summary']}"] if x.get('summary') else [] ),
            f"   Apply directly: {x['url']}",
            ''
        ])
    return '\n'.join(lines)
def write_summary(title,rows):
    summary_path=os.getenv('GITHUB_STEP_SUMMARY')
    if not summary_path:return
    lines=[f'## {title}','']
    if not rows:
        lines.append('No new verified matches in this run.')
    else:
        lines.append('| # | Role | Company | Location / Mode | Experience / Pay | Fit | Matched Skills | Direct Apply |')
        lines.append('| --- | --- | --- | --- | --- | --- | --- | --- |')
        for i,x in enumerate(rows,1):
            esc_md=lambda s:str(s).replace('|','/').replace('\n',' ')
            lines.append(f"| {i} | **{esc_md(x['title'])}** | {esc_md(x['company'])} | {esc_md(x['city'])} ({esc_md(x['mode'])}) | {esc_md(x['exp'])} / {esc_md(x['pay'])} | {x['score']}% | {esc_md(x['hits'])} | [Apply Now]({x['url']}) |")
        lines.append('')
        lines.append('### Detected Job Details')
        for i,x in enumerate(rows,1):
            src=f" ({x['source']})" if x.get('source') else ''
            lines.append(f"- **{i}. {x['title']} — {x['company']}{src}** ({x['score']}%): {x.get('summary','')} — [Apply directly]({x['url']})")
    with open(summary_path,'a',encoding='utf-8') as f:f.write('\n'.join(lines)+'\n')
def search(now):
    sources=[(p,b) for p,file in [('ashby','boards.txt'),('smart','smart.txt')] for b in (ROOT/file).read_text().split() if re.fullmatch(r'[\w.-]+',b)]
    hist=STATE/'sent.json'
    seen=set(json.loads(hist.read_text()) if hist.exists() else [])|{norm(k) for k in CFG['prior']}
    errors=[];rows=[];skipped=0
    with ThreadPoolExecutor(5) as pool:
        for entries,bad in pool.map(lambda item:fetch(item,now),sources):
            if bad:errors.append(bad)
            for x in entries:
                if x['key'] in seen or x['url'] in seen:continue
                if not verify(x):skipped+=1;continue
                rows.append(x);seen.update([x['key'],x['url']])
    rows.sort(key=lambda x:(-x['score'],x['rank']))
    rows=rows[:20]
    title,body=digest(rows,now,errors,len(sources),skipped)
    logging.info('%s feeds=%d errors=%s',title,len(sources),errors)
    return title,body,rows
def password():
    env_pw=os.getenv("GMAIL_APP_PASSWORD")
    if env_pw:return env_pw.strip().replace(' ','')
    ps=Path(os.environ['SystemRoot'])/'System32/WindowsPowerShell/v1.0/powershell.exe'
    code="$ErrorActionPreference='Stop';$s=Get-Content -LiteralPath (Join-Path $env:LOCALAPPDATA 'MohanJobAlerts\\gmail.dat')|ConvertTo-SecureString;[System.Net.NetworkCredential]::new('', $s).Password"
    return subprocess.check_output([str(ps),'-NoProfile','-NonInteractive','-Command',code],timeout=30,text=True).strip().replace(' ','')
def send(title,body,text=None):
    if not MAIL or MAIL=='your-email@example.com':raise RuntimeError('GMAIL_EMAIL not configured')
    msg=EmailMessage();msg['From']=MAIL;msg['To']=MAIL;msg['Subject']=title
    msg.set_content(text or (title+'\nOpen this email in HTML for details.'));msg.add_alternative(body,subtype='html')
    pw=password()
    context=ssl.create_default_context()
    for port in (465,587):
        sending=False
        try:
            if port==465:
                client=smtplib.SMTP_SSL('smtp.gmail.com',port,timeout=35,context=context)
            else:
                client=smtplib.SMTP('smtp.gmail.com',port,timeout=35)
            with client as server:
                if port==587:
                    server.starttls(context=context)
                server.login(MAIL,pw)
                sending=True
                server.send_message(msg)
            return
        except (smtplib.SMTPServerDisconnected,ConnectionError,TimeoutError):
            if sending or port==587:
                raise
            logging.warning('Gmail disconnected before send on 465. Trying STARTTLS on 587.')
def run(action):
    now=datetime.now(IST)
    if action=='test':
        send('Job Alerts | Email test','<p>Gmail delivery is working. Setup will now register the daily job search.</p>')
        return
    if action not in ('preview','send','daily'):raise ValueError('Unknown action')
    marker=STATE/'last.txt'
    if action=='daily' and marker.exists() and marker.read_text()==now.date().isoformat():return
    title,body,rows=search(now)
    text=plain_digest(title,rows)
    (STATE/'latest.html').write_text('<meta charset="utf-8">'+body,encoding='utf8')
    print(text)
    write_summary(title,rows)
    if action=='preview':return
    send(title,body,text)
    hist=STATE/'sent.json'
    seen=set(json.loads(hist.read_text()) if hist.exists() else [])
    for x in rows:seen.update([x['key'],x['url']])
    temp=hist.with_suffix('.tmp');temp.write_text(json.dumps(sorted(seen)));temp.replace(hist)
    marker.write_text(now.date().isoformat())
    logging.info('Gmail accepted digest')
if __name__=='__main__':
    try:
        with (STATE/'lock').open('a+') as lock:
            if os.name=='nt':
                import msvcrt
                lock.seek(0);msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
            run(sys.argv[1] if len(sys.argv)>1 else 'preview')
    except Exception as e:
        logging.error('Run failed: %s',type(e).__name__)
        print('Run failed:',type(e).__name__,'. Check Gmail setup, network and',STATE/'alerts.log')
        sys.exit(1)
