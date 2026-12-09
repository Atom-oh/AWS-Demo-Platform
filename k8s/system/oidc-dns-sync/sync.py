"""Keep production-vpc's private zone for the EKS OIDC issuer pointed at live IPs.

The EKS interface endpoint's private DNS (eks.ap-northeast-2.amazonaws.com) shadows
oidc.eks.ap-northeast-2.amazonaws.com inside the VPC, so a private zone holds A
records for the issuer's public IPs. Those IPs rotate; a stale one was observed
serving another tenant's certificate. This job resolves the name through public
DNS-over-HTTPS, keeps only IPs that present a certificate valid for the name, and
UPSERTs the record when the verified set differs from what the zone holds.
"""

import json
import os
import socket
import ssl
import sys
import urllib.request

import boto3

NAME = os.environ.get("RECORD_NAME", "oidc.eks.ap-northeast-2.amazonaws.com")
VPC_NAME = os.environ.get("VPC_NAME", "production-vpc")
REGION = os.environ.get("AWS_REGION", "ap-northeast-2")
MIN_IPS = int(os.environ.get("MIN_IPS", "2"))
DOH = ["https://cloudflare-dns.com/dns-query", "https://dns.google/resolve"]
ROUNDS = 6


def public_ips() -> set[str]:
    found: set[str] = set()
    for _ in range(ROUNDS):
        for endpoint in DOH:
            req = urllib.request.Request(
                f"{endpoint}?name={NAME}&type=A", headers={"accept": "application/dns-json"}
            )
            try:
                with urllib.request.urlopen(req, timeout=5) as resp:
                    answers = json.load(resp).get("Answer", [])
            except Exception as exc:  # one provider failing must not stop the other
                print(f"warn: {endpoint}: {exc}", file=sys.stderr)
                continue
            found.update(a["data"] for a in answers if a.get("type") == 1)
    return found


def serves_name(ip: str) -> bool:
    ctx = ssl.create_default_context()
    try:
        with socket.create_connection((ip, 443), timeout=5) as sock:
            with ctx.wrap_socket(sock, server_hostname=NAME):
                return True
    except (OSError, ssl.SSLError) as exc:
        print(f"drop {ip}: {exc}", file=sys.stderr)
        return False


def zone_id(route53, ec2) -> str:
    vpcs = ec2.describe_vpcs(Filters=[{"Name": "tag:Name", "Values": [VPC_NAME]}])["Vpcs"]
    if len(vpcs) != 1:
        sys.exit(f"expected one VPC named {VPC_NAME}, found {len(vpcs)}")
    zones = route53.list_hosted_zones_by_vpc(VPCId=vpcs[0]["VpcId"], VPCRegion=REGION)
    ids = [z["HostedZoneId"] for z in zones["HostedZoneSummaries"] if z["Name"] == NAME + "."]
    if len(ids) != 1:
        sys.exit(f"expected one private zone {NAME} on {VPC_NAME}, found {len(ids)}")
    return ids[0]


def current_ips(route53, zone: str) -> set[str]:
    sets = route53.list_resource_record_sets(
        HostedZoneId=zone, StartRecordName=NAME, StartRecordType="A", MaxItems="1"
    )["ResourceRecordSets"]
    if sets and sets[0]["Name"] == NAME + "." and sets[0]["Type"] == "A":
        return {r["Value"] for r in sets[0].get("ResourceRecords", [])}
    return set()


def main() -> None:
    route53 = boto3.client("route53")
    zone = zone_id(route53, boto3.client("ec2", region_name=REGION))
    held = current_ips(route53, zone)
    # Public DNS hands out a rotating subset, so held IPs that still verify are kept;
    # only IPs that stop presenting a valid certificate for the name are dropped.
    verified = {ip for ip in sorted(public_ips() | held) if serves_name(ip)}
    if len(verified) < MIN_IPS:
        sys.exit(f"only {len(verified)} verified IPs {sorted(verified)}; leaving the zone unchanged")
    if held == verified:
        print(f"in sync: {sorted(held)}")
        return
    route53.change_resource_record_sets(
        HostedZoneId=zone,
        ChangeBatch={
            "Comment": "oidc-dns-sync",
            "Changes": [{
                "Action": "UPSERT",
                "ResourceRecordSet": {
                    "Name": NAME, "Type": "A", "TTL": 60,
                    "ResourceRecords": [{"Value": ip} for ip in sorted(verified)],
                },
            }],
        },
    )
    print(f"updated {sorted(held)} -> {sorted(verified)}")


if __name__ == "__main__":
    main()
