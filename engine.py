"""Grounded ticket triage with optional IBM watsonx.ai chat completion."""
import json, os, re, urllib.request, urllib.parse, logging
from pathlib import Path
KB = json.loads((Path(__file__).parent / 'knowledge.json').read_text())
STOP = set('i my me the a an is are it to and or for with in on of not can cannot cant after have has been this that need help please when getting get work working'.split())

def tokens(s): return set(re.findall(r'[a-z0-9]+', s.lower())) - STOP

def retrieve(message):
    words = tokens(message) - {'update', 'send', 'receive', 'sign', 'code', 'connection'}
    ranked = sorted(((len(words & tokens(d['keywords'])) * 2 + len(words & tokens(d['title'])), d) for d in KB), key=lambda x:x[0], reverse=True)
    return ranked[0][1] if ranked[0][0] >= 2 else None

def triage(message):
    doc = retrieve(message)
    security = bool(tokens(message) & {'phishing','malware','ransomware','compromise','hacked','breach','virus','suspicious','malicious','compromised','security'}) or bool(doc and doc['id']=='KB-105')
    urgent = bool(tokens(message) & {'outage','urgent','critical','everyone'})
    if security: doc = next(d for d in KB if d['id']=='KB-105')
    if not doc:
        return dict(category='Other', team='Service Desk', priority='High' if urgent else 'Medium', source=None, recommendation='There is no matching article in the demo knowledge base. A support specialist should review this request.', mode='Local retrieval', requires_review=True)
    priority = 'High' if security or urgent else ('Low' if doc['id'] in ('KB-102','KB-106') else 'Medium')
    return dict(category=doc['category'], team=doc['team'], priority=priority, source=doc['id'], recommendation='\n'.join(f'{i}. {step}' for i,step in enumerate(doc['steps'],1)), mode='Local retrieval', requires_review=priority=='High')
