# GitHub Actions OIDC ile AWS Release Rehberi

Örnek workflow: [`examples/ci/aws-oidc-release.yml`](../examples/ci/aws-oidc-release.yml)

Bu workflow yalnızca örnektir; production deploy komutu placeholder’dır ve bu repository’de otomatik deploy başlatmaz.

## GitHub Environment

`production` environment oluşturun ve required reviewer ekleyin. Workflow yalnız `v*.*.*` tag’lerinde deploy job’ını çalıştırır. `PRODUCTION_AWS_ROLE_ARN` ve `PRODUCTION_URL` hassasiyetlerine göre Environment variable olarak tanımlanır; role ARN secret olmak zorunda değildir, ancak dışarıya açık loglarda gereksiz yere yazdırılmamalıdır.

Örnek variables:

```text
PRODUCTION_AWS_ROLE_ARN=arn:aws:iam::123456789012:role/finance-automation-production
PRODUCTION_URL=https://finance.example.com
AWS_REGION=eu-central-1
```

Gerçek credential, access key veya secret key GitHub’a eklenmemelidir. AWS credential OIDC token karşılığında kısa ömürlü olarak alınır.

## AWS IAM trust policy

AWS IAM role trust policy, GitHub OIDC provider’ı ve repository/ref/environment koşullarını sınırlamalıdır. Örnek mantık:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": {
        "Federated": "arn:aws:iam::123456789012:oidc-provider/token.actions.githubusercontent.com"
      },
      "Action": "sts:AssumeRoleWithWebIdentity",
      "Condition": {
        "StringEquals": {
          "token.actions.githubusercontent.com:aud": "sts.amazonaws.com"
        },
        "StringLike": {
          "token.actions.githubusercontent.com:sub": "repo:ifuatgucluer/my-demo-repo:environment:production"
        }
      }
    }
  ]
}
```

`sub` koşulu production environment ile sınırlandırıldığı için aynı repository’deki herhangi bir branch’in doğrudan production role alması engellenir. Organization ve repository adını gerçek değerlerle değiştirin; wildcard kullanımını yalnız güvenlik incelemesi sonrasında değerlendirin.

## Workflow izinleri

Deploy job’ında yalnız şu izinler bulunmalıdır:

```yaml
permissions:
  contents: read
  id-token: write
```

`id-token: write` yalnız OIDC token isteyen deploy job’ına verilmeli; validation ve package job’larında bulunmamalıdır. Workflow untrusted PR kodunu `pull_request_target` ile checkout edip çalıştırmamalıdır.

## AWS role policy

Assume role sonrası policy yalnız gereken kaynaklara ve işlemlere izin vermelidir. Örneğin yalnız belirli S3 artifact bucket’ı, ECS service veya Lambda function. `AdministratorAccess` production release role’üne verilmemelidir. Deployment sırasında kullanılan role session name olarak `${{ github.run_id }}` audit korelasyonu için kullanılabilir.

## Release akışı

Workflow sırası şöyledir:

```text
validate → package → checksum → production reviewer approval → OIDC assume role → deploy → health check
```

`download-artifact` sonrası checksum doğrulaması başarısız olursa deploy durmalıdır. Dry-run JSON approval raporu audit artifact’i olarak saklanabilir; simulated approval production gate’i değildir.

## Kurulum sonrası testler

1. Required reviewer onayı olmadan deploy job’ının beklediğini doğrulayın.
2. AWS CloudTrail’de role assumption event’ini workflow run ID ile eşleştirin.
3. Yanlış branch veya environment subject’iyle role assumption’ın reddedildiğini test edin.
4. Checksum’u bilerek bozup deploy’un durduğunu doğrulayın.
5. Health check failure durumunda release alert’inin üretildiğini doğrulayın.
6. Role policy’nin yalnız beklenen AWS kaynaklarına eriştiğini doğrulayın.
7. Token, role ARN ve secret değerlerinin log/artifact içinde gereksizce görünmediğini kontrol edin.
