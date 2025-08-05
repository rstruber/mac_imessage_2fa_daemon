#!/usr/bin/env python3
import sqlite3
import os
import re
import subprocess
import sys
import time
import signal
import argparse
from datetime import datetime, timedelta, timezone

LOG_LEVELS = {
    'debug': 10,
    'info': 20,
    'warn': 30,
    'error': 40,
    'none': 50
}

LOG_LEVEL = LOG_LEVELS['info']  # Default
PATH_BASE = os.path.expanduser('~/Library')
PATH_APP = os.path.join(PATH_BASE, '2FA')
PATH_CHAT_DB = os.path.join(PATH_BASE, 'Messages/chat.db')
PATH_SEEN = os.path.join(PATH_APP, 'seen.txt')
KEEP_SEEN_TIME = 30 # seconds
POLL_NEWER_THAN_MESSAGES = 7 # seconds
POLL_INTERVAL = 5 # seconds

running = True

CODE_PATTERNS = [
    r"\b\d{4,8}\b",
    r"(?:code|Code|CODE)[^\d]{0,5}(\d{4,8})",
    r"(?:verification|auth)[^\d]{0,5}(\d{4,8})",
    r"use[^\d]{0,5}(\d{4,8})"
]

def log(msg, level='info'):
    if LOG_LEVELS[level] >= LOG_LEVEL:
        print(f"[{datetime.now().isoformat()}] [{level.upper()}] {msg}", flush=True)

def load_seen():
    seen = {}
    cutoff = datetime.now() - timedelta(seconds=KEEP_SEEN_TIME)
    os.makedirs(os.path.dirname(PATH_SEEN), exist_ok=True)

    if not os.path.exists(PATH_SEEN):
        log(f"Creating seen database", "debug")
        with open(PATH_SEEN, 'w'):
            pass
        return seen

    with open(PATH_SEEN, 'r') as f:
        for line in f:
            parts = line.strip().split()
            if len(parts) == 2:
                rowid_str, ts_str = parts
                try:
                    ts = datetime.fromisoformat(ts_str)
                    if ts > cutoff:
                        seen[int(rowid_str)] = ts_str
                except ValueError:
                    continue
        f.truncate(0)
    return seen

def save_seen(seen_dict):
    with open(PATH_SEEN, 'w') as f:
        for rowid, timestamp in seen_dict.items():
            f.write(f"{rowid} {timestamp}\n")

def get_recent_messages():
    conn = sqlite3.connect(PATH_CHAT_DB)
    cursor = conn.cursor()
    now = int((datetime.now(timezone.utc) - datetime(2001, 1, 1, tzinfo=timezone.utc)).total_seconds() * 1_000_000_000)
    threshold = now - (POLL_NEWER_THAN_MESSAGES * 1_000_000_000)
    query = """
        SELECT rowid, text, attributedBody
        FROM message
        WHERE is_from_me = 0
          AND date > ?
        ORDER BY date DESC
        LIMIT 20
    """
    cursor.execute(query, (threshold,))
    results = cursor.fetchall()
    conn.close()
    log(f"Polling. Found {len(results)} results", 'debug')
    return results

def extract_code(text):
    if not text:
        return None
    for pattern in CODE_PATTERNS:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return match.group(1) if match.lastindex else match.group(0)
    return None

def copy_to_clipboard(text):
    p = subprocess.Popen(['pbcopy'], stdin=subprocess.PIPE)
    p.communicate(input=text.encode('utf-8'))

def notify_code_copied(code):
    script = f'display notification "Code {code} copied to clipboard" with title "2FA Code Detected"'
    subprocess.run(['osascript', '-e', script])


def handle_quit(signum, frame):
    global running
    running = False
    log("Exiting...", "info")

def main():
    signal.signal(signal.SIGTERM, handle_quit)

    global LOG_LEVEL
    parser = argparse.ArgumentParser(description='2FA Watcher')
    parser.add_argument('--log-level', choices=LOG_LEVELS.keys(), default='info', help='Set log level')
    args = parser.parse_args()
    LOG_LEVEL = LOG_LEVELS[args.log_level]
    log("Starting 2FA watcher", "info")

    seen = load_seen()
    try:
        while running:
            new_messages = get_recent_messages()
            for rowid, text, body in new_messages:
                if rowid in seen or (not text and not body):
                    continue

                code = extract_code(text or '')

                if not code and body:
                    try:
                        body_text = body.decode('utf-8', errors='replace')
                        code = extract_code(body_text)
                    except Exception:
                        pass

                if code:
                    copy_to_clipboard(code)
                    notify_code_copied(code)
                    seen[rowid] = datetime.now().isoformat()

            save_seen(seen)
            time.sleep(POLL_INTERVAL)
    except KeyboardInterrupt:
        log('Keyboard interrupt received', 'info')
    except Exception as e:
        log(f"Unhandled exception: {e}", 'error')
    finally:
        pass
        

if __name__ == '__main__':
    main()
