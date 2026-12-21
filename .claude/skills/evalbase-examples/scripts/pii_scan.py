"""Scan eval files for personal data and secrets before they are saved or shared. Standard library only.

Usage:
  python scripts/pii_scan.py <file or folder> [...]

Finds emails, phone numbers, card numbers (Luhn-valid), US social security numbers and common secret formats
(API keys, private keys, tokens). Safe placeholders are allowed: emails at example.com, example.org, example.net
or a .test/.example/.invalid domain; phone numbers in the fictional 555-01xx range; well-known public test card
numbers.

Matches are printed with the middle masked, never in full.
Exit codes: 0 nothing found, 1 something found (stop and mask it), 2 the scan could not run.
"""
import re
import sys
from pathlib import Path

TEXT_SUFFIXES = {".csv", ".jsonl", ".json", ".md", ".txt", ".yaml", ".yml", ".log", ".html", ".xml", ".tsv"}

SAFE_EMAIL_DOMAIN = re.compile(r"(^|\.)(example\.(com|org|net)|[a-z0-9-]+\.(test|example|invalid|localhost))$", re.I)
TEST_CARDS = {"4111111111111111", "4242424242424242", "4000056655665556", "5555555555554444", "2223003122003222",
              "5105105105105100", "378282246310005", "371449635398431", "6011111111111117", "3056930009020004"}

EMAIL = re.compile(r"\b[A-Za-z0-9._%+-]+@([A-Za-z0-9.-]+\.[A-Za-z]{2,})\b")
CARD = re.compile(r"(?<![\d-])(?:\d[ -]?){12,18}\d(?![\d-])")
PHONE = re.compile(r"(?<![\w-])(?:\+\d{1,3}[ .-]?)?(?:\(\d{3}\)|\d{3})[ .-]\d{3}[ .-]\d{4}(?![\w-])")
SSN = re.compile(r"(?<![\d-])(?!000|666|9\d\d)\d{3}-(?!00)\d{2}-(?!0000)\d{4}(?![\d-])")
SAFE_SECRET_PLACEHOLDER = re.compile(r"^(?:\[?REDACTED\]?|<[A-Za-z0-9_ -]+>|\*{3,}|x{4,}|placeholder|changeme|example)$", re.I)
SECRETS = [
    ("private key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("AWS access key", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("GitHub token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}\b")),
    ("API key", re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b")),
    ("Slack token", re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}\b")),
    ("bearer token", re.compile(r"(?i)\b(?:authorization['\"]?\s*[:=]\s*['\"]?)?bearer\s+([^\s'\",}]{8,})")),
    ("token/secret field", re.compile(r"(?i)\b(?:access[_-]?token|refresh[_-]?token|id[_-]?token|auth[_-]?token|bearer[_-]?token|client[_-]?secret)['\"]?\s*[:=]\s*['\"]?([^\s'\",}]{6,})")),
    ("password value", re.compile(r"(?i)\b(?:password|passwd|pwd|secret|api[_-]?key)['\"]?\s*[:=]\s*['\"]?([^\s'\",}]{6,})")),
    ("bank account number", re.compile(r"(?i)\b(?:(?:bank[ _-]?)?(?:account|acct)[ _-]?(?:number|num|no)|bank[ _-]?account|iban)\b[\"']?(?:\s*[:=]\s*|\s+)['\"]?(?:[A-Z]{2}\d{2}[A-Z0-9]{8,}|(?:\d[ -]?){5,16}\d)\b")),
    ("routing number", re.compile(r"(?i)\b(?:routing[ _-]?(?:number|num|no)|aba[ _-]?(?:routing|number)?)\b[\"']?(?:\s*[:=]\s*|\s+)['\"]?(?:\d[ -]?){8}\d\b")),
]


def luhn_ok(digits):
    total = 0
    for i, ch in enumerate(reversed(digits)):
        d = int(ch)
        if i % 2:
            d = d * 2 - 9 if d > 4 else d * 2
        total += d
    return total % 10 == 0


def mask(value):
    value = value.strip()
    if len(value) <= 6:
        return "*" * len(value)
    keep = min(4, max(2, len(value) // 6))
    return value[:keep] + "*" * (len(value) - 2 * keep) + value[-keep:]


def scan_text(text):
    """Return [(line_number, kind, masked_value)] for one file's text."""
    found = []
    for n, raw_line in enumerate(text.splitlines(), 1):
        line = raw_line.replace('\\"', '"') if '\\"' in raw_line else raw_line
        for m in EMAIL.finditer(line):
            if not SAFE_EMAIL_DOMAIN.search(m.group(1)):
                found.append((n, "email", mask(m.group(0))))
        for m in CARD.finditer(line):
            digits = re.sub(r"\D", "", m.group(0))
            if 13 <= len(digits) <= 19 and luhn_ok(digits) and digits not in TEST_CARDS:
                found.append((n, "card number", mask(digits)))
        for m in PHONE.finditer(line):
            digits = re.sub(r"\D", "", m.group(0))
            if not re.search(r"555 ?01\d\d$", digits[-7:-4] + " " + digits[-4:]):
                found.append((n, "phone number", mask(m.group(0))))
        for m in SSN.finditer(line):
            found.append((n, "social security number", mask(m.group(0))))
        for kind, pattern in SECRETS:
            for m in pattern.finditer(line):
                val = m.group(1) if m.lastindex else m.group(0)
                if SAFE_SECRET_PLACEHOLDER.match(val.strip("'\"")):
                    continue
                found.append((n, kind, mask(val)))
    return found


def files_under(paths):
    for p in map(Path, paths):
        if p.is_dir():
            yield from sorted(f for f in p.rglob("*") if f.is_file() and f.suffix.lower() in TEXT_SUFFIXES)
        elif p.is_file():
            yield p
        else:
            raise FileNotFoundError(f"{p} does not exist")


def main(argv):
    if len(argv) < 2:
        print("error: usage: pii_scan.py <file or folder> [...]")
        return 2
    try:
        hits = 0
        for f in files_under(argv[1:]):
            for line, kind, value in scan_text(f.read_text(encoding="utf-8-sig", errors="replace")):
                print(f"{f}:{line}: {kind}: {value}")
                hits += 1
    except OSError as exc:
        print(f"error: {exc}")
        return 2
    if hits:
        print(f"FOUND {hits} possible personal data or secret value(s). Mask them before saving or sharing.")
        return 1
    print("ok: no personal data or secrets found")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
