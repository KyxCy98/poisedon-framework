import random
from utils import spin, banner, clear, startup
from utils.messages import color, c
from system import inputdata, directoryvalidate

#
# STARTUP MESSAGE. YOU CAN CUSTOM IT IF YOU WANT:)
#

STARTUP_MSGS = [
    "212 plugins loaded. She still hasn't texted back.",
    "Poseidon ready. Love is just a zero-day nobody bothered to patch.",
    "Framework loaded. The only ping I get is from the network.",
    "Ready. Her memory leaks worse than my heap allocations.",
    "Poseidon up. I still check our chat like it's a vulnerable endpoint.",
    "Loaded. She said we were fine. False positive like everything else.",
    "All systems go. My heart is a deprecated API — still responding but not maintained.",
]

def main():
    spin("Loading Poseidon Framework...")
    clear()
    banner()
    startup()
    print(f"  {color(random.choice(STARTUP_MSGS), c.green)}\n")
    directoryvalidate("plugins").__v__()
    directoryvalidate("system").__v__()
    directoryvalidate("utils").__v__()
    directoryvalidate("module").__v__()
    directoryvalidate("")
    inputdata()

if __name__ == "__main__":
    main()
