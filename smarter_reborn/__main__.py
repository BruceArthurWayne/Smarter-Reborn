"""Print a snapshot by default. Network access requires explicit opt-in."""
import argparse
import sys
import time
from .models import snapshot
from .mqtt import publish


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mqtt", action="store_true", help="Send to a TLS test broker")
    parser.add_argument("--loop", action="store_true", help="Repeat every 15 seconds")
    args = parser.parse_args()
    step = 0
    while True:
        payload = snapshot(step)
        if args.mqtt:
            try:
                publish(payload)
            except (OSError, ValueError, KeyError, OverflowError, RuntimeError):
                print("Publish failed. Check broker, TLS and secret files.", file=sys.stderr)
                if not args.loop:
                    return 1
        else:
            print(payload, flush=True)
        if not args.loop:
            return 0
        time.sleep(15)
        step += 1


if __name__ == "__main__":
    sys.exit(main())
