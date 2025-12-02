#!/usr/bin/env python3
import argparse
import sys
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError


def main():
    p = argparse.ArgumentParser(description="Send GET request and print response")
    p.add_argument(
        "url",
        nargs="?",
        default="https://api.github.com",
        help="URL to GET (default: https://api.github.com)",
    )
    p.add_argument(
        "--header",
        action="append",
        default=[],
        help="Custom header in Key:Value form (can repeat)",
    )
    p.add_argument("--timeout", type=float, default=10.0, help="Request timeout in seconds")
    args = p.parse_args()

    # Build headers dictionary
    headers = {"User-Agent": "python-urllib/3"}
    for h in args.header:
        if ":" in h:
            k, v = h.split(":", 1)
            headers[k.strip()] = v.strip()
        else:
            sys.stderr.write(f"Ignoring malformed header '{h}' (expected Key:Value)\n")

    req = Request(args.url, headers=headers)
    try:
        with urlopen(req, timeout=args.timeout) as resp:
            status = resp.getcode()
            resp_headers = resp.getheaders()
            raw = resp.read()

            # determine charset
            charset = None
            try:
                charset = resp.headers.get_content_charset()
            except Exception:
                pass
            if not charset:
                ctype = resp.headers.get("Content-Type", "")
                if "charset=" in ctype:
                    charset = ctype.split("charset=")[-1].split(";")[0].strip()

            text = raw.decode(charset or "utf-8", errors="replace")

            print(f"HTTP {status}")
            for k, v in resp_headers:
                print(f"{k}: {v}")
            print()
            print(text)
    except HTTPError as e:
        sys.stderr.write(f"HTTP error: {e.code} {e.reason}\n")
        try:
            body = e.read().decode("utf-8", "replace")
            sys.stderr.write(body + "\n")
        except Exception:
            pass
        sys.exit(1)
    except URLError as e:
        sys.stderr.write(f"Network error: {e.reason}\n")
        sys.exit(1)


if __name__ == "__main__":
    main()