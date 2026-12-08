# Production Environment ve GitHub Actions Secrets Yapılandırması

Bu rehber, PR #6 release workflow’unun production’a güvenli biçimde bağlanması içindir. Komutlar örnektir; bu sandbox ortamında GitHub settings veya secret yazma işlemi yapılmamıştır.

## 1. GitHub Environment oluşturma

Repository ayarlarında `Settings → Environments → New environment` yoluyla `production` adında environment oluşturun. Environment protection rules altında en az bir veya iki bağımsız required reviewer seçin. Production branch/tag kısıtlaması kullanılıyorsa yalnız `main` ve onaylı `v*.*.*` tag pattern’lerine izin verin. Deployment branch policy, release workflow’unun beklenen ref’ler dışında çalışmasını engeller.

Environment için deployment wait timer yalnız operasyon politikanız gerektiriyorsa kullanılmalı; timer approval’ın yerine geçmemelidir. Environment deployment history ve audit log erişimi yalnız release/incident rollerine verilmelidir.

## 2. Variables ve secrets ayrımı

Hassas olmayan ve rotasyonu gerektirmeyen değerleri environment variables olarak saklayın:

```text
PRODUCTION_URL=https://finance.example.com
PRODUCTION_DEPLOY_ROLE=arn:aws:iam::123456789012:role/finance-release
```

Hassas değerleri environment secrets olarak saklayın. Örneğin webhook için:

```bash
gh secret set ALERT_WEBHOOK_URL \
  --repo ifuatgucluer/my-demo-repo \
  --env production
```

Komut interaktif secret değeri ister; secret’ı shell history’ye veya komut satırına yazmayın. SMTP credentials gerekiyorsa doğrudan GitHub secret yerine mümkünse cloud secret manager + OIDC kullanın. Secret değerlerini workflow log’larına yazdırmayın, `set -x` kullanmayın ve JSON artifact’lerine koymayın.

## 3. OIDC ile deploy kimliği

Cloud sağlayıcısında GitHub Actions OIDC trust policy oluşturun. Trust koşulları en azından repository, organization ve ref/environment bağlamını sınırlamalıdır. Örnek mantık:

```text
repository == ifuatgucluer/my-demo-repo
ref == refs/heads/main veya onaylı release tag
environment == production
```

Workflow deploy job’ında yalnız şu izinler bulunmalıdır:

```yaml
permissions:
  contents: read
  id-token: write
```

Long-lived cloud access key, PAT veya kişisel kullanıcı token’ı repository secret olarak kullanılmamalıdır. OIDC deployer yalnız gerekli artifact storage ve deployment kaynaklarına erişebilmelidir.

## 4. Release workflow güvenlik kapıları

Önerilen job sırası:

```text
validate
→ coverage
→ package immutable artifact
→ checksum
→ production environment approval
→ OIDC deploy
→ smoke health check
→ failure notification
```

`deploy-production` job’ı environment’ı açıkça belirtmelidir:

```yaml
deploy-production:
  needs: package
  if: startsWith(github.ref, 'refs/tags/v')
  environment:
    name: production
    url: ${{ vars.PRODUCTION_URL }}
  permissions:
    contents: read
    id-token: write
```

Dry-run approval JSON’u validate job’ında artifact olarak upload edilebilir; deploy job’ı yalnız checksum’li immutable release artifact’ini indirmeli. `merge_ready_in_simulation` alanı deployment gate olarak kullanılmamalıdır.

## 5. Secret erişimi için minimum yetki

- `validate`: `contents: read`; production secret erişimi yok.
- `package`: `contents: read`; secret erişimi yok.
- `deploy-production`: yalnız `production` environment’ına bağlı variables/secrets ve OIDC.
- `notify-failure`: yalnız gerekli alert webhook secret’ı.
- `pull_request_target` auto-merge: yalnız auto-merge için gereken GitHub token izinleri; production secret’larına erişim yok.

Fork PR’larına production environment secret’ları açılmamalıdır. `pull_request_target` workflow’ları untrusted PR kodunu checkout edip çalıştırmamalı; yalnız sabit workflow içindeki güvenilir komutları yürütmelidir.

## 6. Kurulum sonrası doğrulama

Aşağıdaki kontrolleri gerçek bir release öncesinde gerçekleştirin:

1. Environment reviewer olmadan deploy job’ının beklediği yerde durduğunu doğrulayın.
2. `PRODUCTION_URL` değerinin secret yerine variable olarak bulunduğunu kontrol edin.
3. OIDC token audience, subject ve repository/ref koşullarının doğru olduğunu doğrulayın.
4. Test deployment ile yalnız beklenen cloud kaynaklarına erişilebildiğini kontrol edin.
5. Artifact checksum doğrulamasının başarısız olması halinde deploy’un durduğunu test edin.
6. Health check başarısızlığının release failure alert ürettiğini doğrulayın.
7. Secret değerlerinin logs, reports, JSON artifacts ve exception mesajlarında görünmediğini tarayın.
8. Environment deployment history ve GitHub audit log’da reviewer, commit SHA ve workflow run ID ilişkisinin tutulduğunu kontrol edin.
9. Rollback için önceki immutable artifact’in erişilebilir ve checksum’ının doğrulanabilir olduğunu test edin.

## 7. PR #6 özel go/no-go listesi

PR #6 production’a alınmadan önce Python 3.10, 3.11 ve 3.12 kontrolleri başarılı olmalı; bağımsız maintainer approval bulunmalı; `auto-merge.yml` trusted `main` branch’inde olmalı; production environment required reviewer ile korunmalı; OIDC deploy role sınırlandırılmalı; dry-run JSON yalnız kanıt artifact’i olarak saklanmalı ve rollback artifact’i hazır olmalıdır.
