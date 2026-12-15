"""Evaluate the local classifier against a small manually labelled demo set."""
from engine import triage
CASES=[
 ('My VPN client keeps disconnecting','Network'),('Cannot connect to wireless internet','Network'),
 ('I forgot my account password','Access'),('My authenticator code is failing','Access'),('Shared folder permission denied','Access'),
 ('Outlook application crashes on startup','Software'),('Need to install approved software','Software'),
 ('Received a suspicious email attachment','Security'),('Potential ransomware on company laptop','Security'),
 ('My laptop keeps freezing','Hardware'),('Printer refuses to print','Hardware'),
 ('Please update my building parking reservation','Other'),('Need cafeteria opening hours','Other'),
 ('VPN outage for everyone','Network'),('Phone lost and cannot use MFA','Access'),
 ('My monitor is blank','Hardware'),('I need a replacement keyboard','Hardware'),
 ('Microsoft 365 calendar stopped syncing','Software'),('I clicked a phishing link','Security'),('My office chair is broken','Other')]
if __name__=='__main__':
    correct=0
    for text,expected in CASES:
        actual=triage(text)['category']; correct+=actual==expected
        print(f'{"PASS" if actual==expected else "FAIL"} | {expected:9} | {actual:9} | {text}')
    print(f'\nAccuracy: {correct}/{len(CASES)} ({correct/len(CASES):.1%}) — small synthetic evaluation, not production performance.')
