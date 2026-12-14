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
