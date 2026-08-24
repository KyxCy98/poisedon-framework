import random

# ── Colors ──
class c:
    reset = "\033[0m"
    bold = "\033[1m"
    dim = "\033[2m"
    red = "\033[31m"
    green = "\033[32m"
    yellow = "\033[33m"
    blue = "\033[34m"
    magenta = "\033[35m"
    cyan = "\033[36m"
    white = "\033[37m"

def color(text, color_code):
    return f"{color_code}{text}{c.reset}"

# ── Exit messages ──
EXIT_MSGS = [
    "Exiting. She left too, but I'm still here writing exploits.",
    "Poseidon out. Love is just a buffer overflow waiting to happen.",
    "Exiting. Some bugs get patched. Some people never do.",
    "Quitting. Just like she did without a trace.",
    "Exiting. I check /var/log for errors more than I check my phone for her texts.",
    "Done. The only shell I trust is a reverse shell.",
    "Exiting. She said I was emotionally unavailable. I just prefer stateless connections.",
    "Leaving. Love is a race condition — unpredictable and always breaks.",
    "Exiting. My only commit message to her was 'fix: try harder'. It didn't work.",
    "Poseidon offline. Still waiting for her to reply to my ICMP packets.",
    "Shutting down. Some connections time out. Some people leave on read.",
    "Exiting. I thought we were fine, but it was a 403 Forbidden.",
    "Bye. She was my favourite vulnerability — unpatched and unforgettable.",
    "Exiting. Even my exploits are more reliable than her promises.",
    "Poseidon signing off. Deploying to production broke us both.",
]

CTRL_C_MSGS = [
    "Ctrl+C. Just like she cut me off mid-sentence.",
    "KeyboardInterrupt. If only I could interrupt her wedding.",
    "Aborted. Like every date I've ever been on.",
    "Interrupted. Even my signals get rejected.",
    "Ctrl+C. Copy and paste my empty heart.",
    "Aborted. She ghosted me faster than this exit.",
    "Signal caught. I caught feelings once too. Look where that got me.",
    "KeyboardInterrupt. She left me on read then left me for good.",
    "Interrupted. My love life is a segfault — core dumped.",
    "Ctrl+C. The only rejection I'm used to.",
]

def exit_msg():
    return random.choice(EXIT_MSGS)

def ctrlc_msg():
    return random.choice(CTRL_C_MSGS)

# ── Status icons ──
OK = color("✓", c.green)
WARN = color("!", c.yellow)
ERR = color("✗", c.red)
INFO = color("*", c.cyan)

# ── Title ascii ──
TITLES = [
    "Poseidon Framework",
    "Poseidon Pentesting Framework",
    "Poseidon - Security Testing Framework",
    "Poseidon: Hacking the tides",
]
