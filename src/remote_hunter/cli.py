from __future__ import annotations
import argparse, json
from pathlib import Path
import yaml
from .models import CandidateProfile, Job
from .adapters.greenhouse import GreenhouseAdapter
from .adapters.ashby import AshbyPublicAdapter
from .scoring.matcher import score_job
from .verification import verify_job
from .dedupe import dedupe_jobs
from .storage.db import Database
from .report import write_csv, write_html, write_json

def load_yaml(path:str):
    with open(path,encoding='utf-8') as f: return yaml.safe_load(f) or {}

def load_profile(path:str)->CandidateProfile:
    raw=load_yaml(path)
    return CandidateProfile(name=raw.get('candidate',{}).get('name',''),email=raw.get('candidate',{}).get('email',''),phone=raw.get('candidate',{}).get('phone',''),country=raw.get('candidate',{}).get('country',''),city=raw.get('candidate',{}).get('city',''),timezone=raw.get('candidate',{}).get('timezone','Asia/Karachi'),linkedin=raw.get('candidate',{}).get('linkedin',''),headline=raw.get('candidate',{}).get('headline',''),total_years=raw.get('experience',{}).get('total_years',0),seniority=raw.get('experience',{}).get('seniority',''),roles=[x.get('title',x) if isinstance(x,dict) else x for x in raw.get('experience',{}).get('roles',[])],skills=raw.get('skills',{}),target_roles=sum([v for v in raw.get('preferences',{}).get('target_role_groups',{}).values() if isinstance(v,list)],[]),excluded_roles=raw.get('preferences',{}).get('excluded_roles',[]),countries_allowed=raw.get('preferences',{}).get('countries_allowed',['WORLDWIDE_REMOTE']),remote_only=raw.get('preferences',{}).get('remote_only',True),salary_min=raw.get('preferences',{}).get('salary_min'),currencies=raw.get('preferences',{}).get('currencies',['USD','EUR','GBP']),employment_types=raw.get('preferences',{}).get('employment_types',['full_time','contract']))

def process_jobs(profile,jobs,settings):
    jobs=dedupe_jobs([verify_job(j) for j in jobs])
    db=Database(settings['storage']['sqlite_path']); db.upsert_jobs(jobs)
    pairs=[(j,score_job(profile,j)) for j in jobs]
    pairs=[x for x in pairs if x[1].priority!='reject' and x[0].verification_status!='rejected']
    pairs.sort(key=lambda x:x[1].score,reverse=True)
    write_csv(pairs,settings['report']['csv_path']); write_html(pairs[:settings['report']['top_n']],settings['report']['html_path']); write_json(pairs[:settings['report']['top_n']],settings['report']['json_path'])
    return jobs,pairs

def main():
    parser=argparse.ArgumentParser(description='Remote Hunter V2'); sub=parser.add_subparsers(dest='cmd',required=True)
    sub.add_parser('init-db')
    gh=sub.add_parser('greenhouse'); gh.add_argument('board_token')
    ab=sub.add_parser('ashby'); ab.add_argument('job_board_name')
    args=parser.parse_args(); settings=load_yaml('config/settings.yaml')
    if args.cmd=='init-db': Database(settings['storage']['sqlite_path']); print('Database ready'); return
    profile=load_profile(settings['candidate']['profile_path'])
    if args.cmd=='greenhouse': jobs=GreenhouseAdapter(args.board_token).list_jobs()
    else: jobs=AshbyPublicAdapter(args.job_board_name).list_jobs()
    jobs,pairs=process_jobs(profile,jobs,settings)
    print(f'Discovered: {len(jobs)} | report rows: {len(pairs)} | high/exceptional: {sum(m.priority in {"high","exceptional"} for _,m in pairs)}')
