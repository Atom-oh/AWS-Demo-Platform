# ─────────────────────────────────────────────────────────────────────────────
# OIDC DNS sync — keeps production-vpc's private zone for the EKS OIDC issuer on
# live IPs (CronJob in k8s/system/oidc-dns-sync).
#
# The EKS interface endpoint's private DNS (eks.ap-northeast-2.amazonaws.com)
# shadows oidc.eks.ap-northeast-2.amazonaws.com inside the VPC, so a manually
# created private zone (not managed here) holds the issuer's public IPs. Those IPs
# rotate; stale records broke the tls_certificate data source in this module and
# one of them later served another tenant's certificate.
# ─────────────────────────────────────────────────────────────────────────────

data "aws_route53_zone" "eks_oidc" {
  name         = "oidc.eks.${var.region}.amazonaws.com"
  private_zone = true
  vpc_id       = data.terraform_remote_state.shared.outputs.vpc_id
}

resource "aws_iam_role" "oidc_dns_sync" {
  name = "mall-apne2-mgmt-oidc-dns-sync"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect = "Allow"
      Principal = {
        Service = "pods.eks.amazonaws.com"
      }
      Action = ["sts:AssumeRole", "sts:TagSession"]
    }]
  })

  tags = merge(var.tags, { Name = "mall-apne2-mgmt-oidc-dns-sync" })
}

resource "aws_iam_role_policy" "oidc_dns_sync" {
  name = "route53-eks-oidc-record"
  role = aws_iam_role.oidc_dns_sync.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect   = "Allow"
        Action   = ["route53:ListResourceRecordSets"]
        Resource = data.aws_route53_zone.eks_oidc.arn
      },
      {
        Effect   = "Allow"
        Action   = ["route53:ChangeResourceRecordSets"]
        Resource = data.aws_route53_zone.eks_oidc.arn
        Condition = {
          "ForAllValues:StringEquals" = {
            "route53:ChangeResourceRecordSetsNormalizedRecordNames" = ["oidc.eks.${var.region}.amazonaws.com"]
            "route53:ChangeResourceRecordSetsRecordTypes"           = ["A"]
            "route53:ChangeResourceRecordSetsActions"               = ["UPSERT"]
          }
        }
      },
      {
        # Zone lookup by VPC Name tag at run time (no hard-coded VPC or zone IDs).
        Effect   = "Allow"
        Action   = ["ec2:DescribeVpcs", "route53:ListHostedZonesByVPC"]
        Resource = "*"
      }
    ]
  })
}

resource "aws_eks_pod_identity_association" "oidc_dns_sync" {
  cluster_name    = "mall-apne2-mgmt"
  namespace       = "oidc-dns-sync"
  service_account = "oidc-dns-sync"
  role_arn        = aws_iam_role.oidc_dns_sync.arn

  tags = merge(var.tags, { Name = "oidc-dns-sync" })

  depends_on = [module.eks]
}
