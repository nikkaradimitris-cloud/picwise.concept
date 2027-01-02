"""Whether mail to the site's own contact address is taken: a read-only look (2/1/2027), run on the server. No email is sent.

    python3 - < look_mail_address.py

The domain's mail is forwarded by a service (its MX). It is asked, as any sending server asks, whether it takes a message for the address on the site's
contact page and for a name that does not exist, and then told to forget it (RSET, QUIT): only the two answers' codes are printed.
"""
import re
import smtplib
import subprocess

DOMAIN, NAMES = "subby.cloud", ("contact.picwise", "no-such-name-of-2-january")
said = ""
for ask in (["resolvectl", "query", "--type=MX", DOMAIN], ["dig", "+short", "MX", DOMAIN], ["host", "-t", "MX", DOMAIN]):
    try:
        said = subprocess.run(ask, capture_output=True, text=True, timeout=20, check=False).stdout
    except (OSError, subprocess.TimeoutExpired):
        continue
    if said.strip():
        break
hosts = sorted(set(re.findall(r"\b((?:[a-z0-9-]+\.)+[a-z]{2,})\.?\s*(?:--|$)", said, re.M)) - {DOMAIN}) or ["mx1.improvmx.com"]
print("the domain's mail goes to:", ", ".join(hosts))
for host in hosts[:2]:
    try:
        with smtplib.SMTP(host, 25, timeout=25) as talk:
            print(host, "| greeting", talk.ehlo()[0], end="")
            if talk.has_extn("starttls"):
                print(" | tls", talk.starttls()[0], "| greeting", talk.ehlo()[0], end="")
            print()
            for name in NAMES:
                talk.mail(f"contact.picwise@{DOMAIN}")
                code, words = talk.rcpt(f"{name}@{DOMAIN}")
                print(f"{host} | {name}@{DOMAIN}: {code} {'taken' if 200 <= code < 300 else 'refused'} | {re.sub(r'[0-9a-f.:]{7,}', '...', words.decode('utf-8', 'replace'))[:90]}")
                talk.rset()
        break
    except Exception as error:  # noqa: BLE001 - a look prints what happened
        print(host, "| not asked:", type(error).__name__)
