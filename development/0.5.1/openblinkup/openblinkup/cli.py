"""Small CLI for OpenBlinkUp reference encoder (experimental).

Examples:
  python -m openblinkup.cli encode --ssid LAB_TEST_SSID_24G --password LAB_TEST_PASSWORD_NOT_REAL --dummy-token
"""
from __future__ import annotations
import argparse, json
from .encoder import encode_wifi_experimental, EncodeOptions


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    e = sub.add_parser('encode')
    e.add_argument('--ssid', default='LAB_TEST_SSID_24G')
    e.add_argument('--password', default='')
    e.add_argument('--enrollment-token', default='')
    e.add_argument('--dummy-token', action='store_true')
    e.add_argument('--mode', default='binary', choices=['binary','trilevel'])
    e.add_argument('--frame-ms', type=int, default=33)
    e.add_argument('--no-symbols', action='store_true')
    args = ap.parse_args()
    if args.cmd == 'encode':
        if args.enrollment_token and args.enrollment_token != 'DUMMY_TOKEN_NOT_REAL':
            raise SystemExit('Refusing non-dummy enrollment token. No token fabrication/bypass.')
        res = encode_wifi_experimental(ssid=args.ssid, password=args.password, enrollment_token=args.enrollment_token, include_dummy_token=args.dummy_token, options=EncodeOptions(mode=args.mode, frame_ms=args.frame_ms))
        if args.no_symbols:
            res.pop('symbols', None)
        print(json.dumps(res, indent=2))

if __name__ == '__main__':
    main()
