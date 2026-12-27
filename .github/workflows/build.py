import ipaddress
import json
import sys

file = sys.argv[1]
name = sys.argv[2]

STRICT = True  # True = 遇到未知规则就警告

domain, suffix, keyword, regex, ip = [], [], [], [], []
seen = set()


def add_unique(bucket, kind, value):
    key = (kind, value)
    if key not in seen:
        seen.add(key)
        bucket.append(value)


with open(file, encoding="utf-8") as f:
    for raw_line in f:
        line = raw_line.strip()
        if not line or line.startswith("#") or line.startswith("//"):
            continue

        try:
            if line.startswith("DOMAIN,"):
                val = line.split(",", 1)[1].strip().lower()
                add_unique(domain, "domain", val)
            elif line.startswith("DOMAIN-SUFFIX,"):
                val = line.split(",", 1)[1].strip().lower()
                add_unique(suffix, "suffix", val)
            elif line.startswith("DOMAIN-KEYWORD,"):
                val = line.split(",", 1)[1].strip().lower()
                add_unique(keyword, "keyword", val)
            elif line.startswith("DOMAIN-REGEX,"):
                val = line.split(",", 1)[1].strip()
                add_unique(regex, "regex", val)
            elif line.startswith(("IP-CIDR,", "IP-CIDR6,")):
                cidr = line.split(",", 1)[1].split(",")[0].strip()
                add_unique(ip, "ip", cidr)
            elif line.startswith("IP-SUFFIX,"):
                print(f"[INFO] IP-SUFFIX skipped (not exported): {line}")
            else:
                candidate = line.split(",")[0].strip()
                try:
                    ipaddress.ip_network(candidate, strict=False)
                    add_unique(ip, "ip", candidate)
                except ValueError:
                    if STRICT:
                        print(f"[WARN] Unknown rule type, skipped: {line}")
                    else:
                        add_unique(domain, "domain", candidate.lower())
        except Exception as e:
            print(f"[ERROR] Parse failed: {line} | {e}")

if keyword or regex:
    print(f"[WARN] {name}: keyword/regex only written to sing-box JSON, not Mihomo .mrs")

rule = {}
if domain:
    rule["domain"] = domain
if suffix:
    rule["domain_suffix"] = suffix
if keyword:
    rule["domain_keyword"] = keyword
if regex:
    rule["domain_regex"] = regex
if ip:
    rule["ip_cidr"] = ip

if not rule:
    print("Empty rule set")
    sys.exit(0)

data = {"version": 3, "rules": [rule]}
with open(f"{name}.json", "w", encoding="utf-8") as f:
    json.dump(data, f, indent=2, ensure_ascii=False)

with open(f"{name}_domain.list", "w", encoding="utf-8") as f:
    for d in suffix:
        f.write(f"+.{d}\n")
    for d in domain:
        f.write(f"{d}\n")

with open(f"{name}_ip.list", "w", encoding="utf-8") as f:
    for cidr in ip:
        f.write(f"{cidr}\n")

print(f"✓ Built: {name} | domain:{len(domain)+len(suffix)} ip:{len(ip)}")
