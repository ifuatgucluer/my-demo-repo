# PR #6 Production Readiness, Performans ve Auto-Merge Bootstrap

Bu belge üç konuyu birlikte tanımlar: PR #6 dry-run JSON raporunun production ortamında güvenli artifact olarak kullanılması, Python 3.10 categorical dtype düzeltmesinin performans etkisi ve `auto-merge.yml` workflow’unun trusted `main` branch’e alınması.

## 1. Dry-run JSON’un production’a taşınması

`pr-6-maintainer-approval-dry-run.json` bir karar desteği ve denetim artifact’idir; approval, deployment veya merge yetkisi değildir. Production pipeline bu dosyayı yalnızca doğrulama kanıtı olarak saklamalıdır. JSON içindeki `simulated_review.state=APPROVED` değeri hiçbir koşulda gerçek GitHub review’u yerine kullanılmamalıdır. Gerçek approval yalnızca GitHub API metadata’sındaki bağımsız maintainer review’undan kabul edilmelidir.

### Güvenlik politikaları

1. **Artifact bütünlüğü:** JSON, CI job’ı tarafından üretildikten sonra SHA-256 checksum ile birlikte saklanmalı; deploy job’ı yalnızca aynı workflow run’ından gelen immutable artifact’i kabul etmelidir.
2. **Kimlik ve yetki ayrımı:** Validation job’ı `contents: read` ile çalışmalı. Merge job’ı varsa `pull-requests: write` ve `contents: write` yalnızca trusted `main` branch workflow’unda tanımlanmalı.
3. **Approval ayrımı:** `simulated_review` alanı deploy gate olarak kullanılamaz. Gerçek approval `reviewDecision == APPROVED`, branch protection ve required status checks ile birlikte değerlendirilmelidir.
4. **Secret yönetimi:** PAT, SMTP şifresi, webhook secret, cloud credential ve finansal veri JSON içine yazılmamalıdır. GitHub Environment secrets, OIDC ve gerektiğinde secret manager kullanılmalıdır.
5. **Production approval:** Deploy job’ı `production` protected environment kullanmalı; environment reviewer onayı olmadan çalışmamalıdır.
6. **Veri minimizasyonu:** Rapor yalnız PR numarası, branch, check sonucu ve merge önkoşullarını taşımalı. Transaction, banka hesabı, müşteri, e-posta gövdesi veya access token eklenmemelidir.
7. **Retention ve erişim:** Artifact retention ekip politikasına göre sınırlandırılmalı; production kanıtı yalnız gerekli repository/Environment rollerince okunabilmelidir.
8. **Replay önleme:** JSON tek başına deploy tetiklememeli. Workflow run ID, commit SHA, repository ve artifact checksum release manifest ile eşleştirilmelidir.
9. **Başarısızlık politikası:** JSON parse edilemezse, checksum eşleşmezse, gerçek approval yoksa veya required check başarısızsa pipeline fail-closed davranmalıdır.
10. **Audit:** Artifact üretimi, approval, environment approval, merge ve deploy olayları GitHub audit log ve release kaydında ilişkilendirilmelidir.

Branch protection payload’ını değiştirmeden görmek için [`scripts/configure_pr6_branch_protection.sh`](../scripts/configure_pr6_branch_protection.sh) varsayılan dry-run modunda çalıştırılabilir. Betik şu kuralları önerir: strict required checks olarak `Python 3.10`, `Python 3.11` ve `Python 3.12`; en az bir approving review; stale review dismissal; code-owner review; son push için approval; admin enforcement; linear history; force-push ve branch deletion yasağı; conversation resolution zorunluluğu. `APPLY_BRANCH_PROTECTION=1` yalnız bağımsız maintainer tarafından payload incelendikten sonra kullanılmalıdır.

### Önerilen production akışı

`read-only simulation → schema validation → secret scan → checksum → artifact upload → independent review → protected environment approval → deploy → health check`.

Simulation job’ı hiçbir GitHub yazma işlemi yapmamalıdır. `gh pr view` ile okunan metadata, approval gönderen bir token veya deploy secret ile aynı job’da tutulmamalıdır. Deploy job’ı dry-run raporunun `merge_ready_in_simulation` değerini değil, gerçek GitHub branch protection sonucunu ve immutable release manifest’i kullanmalıdır.

## 2. Categorical dönüşüm performans analizi

Python 3.10 düzeltmesi şu seçimi genişletir:

```python
X.select_dtypes(include=["object", "string", "category"])
```

Önceki sürümde CSV’den gelen `object` sütunları categorical listesine girmiyor ve numeric imputer/scaler zincirine düşebiliyordu. Yeni mantık öncelikle doğruluk ve sürüm uyumluluğu düzeltmesidir; amaç yeni bir model algoritması eklemek değildir.

### Zaman maliyeti

`select_dtypes` DataFrame sütun metadata’sı üzerinde çalışır ve sütun sayısı `p` ile yaklaşık O(p) maliyetlidir. Bu çağrı pipeline oluşturulurken yapılır; her satır için tekrar edilmez. `OneHotEncoder` sonrasındaki gerçek maliyet ise satır sayısı `n`, categorical sütun sayısı `c` ve öğrenilen kategori sayısı `k` ile kabaca O(n × k) dönüşüm maliyetidir. Bu maliyet dtype listesinin genişletilmesinden değil, zaten gerekli olan categorical encoding işleminden kaynaklanır.

### Bellek etkisi

`object` ve `string` sütunlarını doğru categorical transformer’a almak sparse `OneHotEncoder` çıktısı sayesinde genellikle kontrollü bellek kullanır. Kategori sayısı yüksek sütunlarda `k` büyüyebilir; bu durumda `handle_unknown="ignore"`, kategori cardinality raporu, gerekirse rare-category grouping ve sparse output korunmalıdır. `sparse_output=False` yalnız benchmark veya küçük veri için kullanılmalı; production’da bilinçsizce dense matrise geçilmemelidir.

### Beklenen etkiler

| Alan | Beklenen etki | Değerlendirme |
|---|---|---|
| Pipeline oluşturma | İhmal edilebilir O(p) artış | Bir kez gerçekleşir |
| Fit doğruluğu | Artış/bug fix | Metin sütunları artık doğru encoder’a gider |
| Fit süresi | Kategori sayısına bağlı normal encoding maliyeti | Eski hatalı numeric yol ile kıyaslanmamalı |
| Predict süresi | Çok düşük veya nötr fark | Aynı encoder sözleşmesi korunur |
| Bellek | Kategori cardinality ile artabilir | Sparse output ve cardinality alarmı kullanılmalı |
| Python 3.10 uyumluluğu | İyileşme | `object` dtype açıkça desteklenir |

### Ölçüm planı

Production verisi kullanılmadan sentetik ve maskelenmiş fixture’larla en az üç profil ölçülmelidir: küçük (`n=1,000`), orta (`n=50,000`) ve yüksek-cardinality (`n=50,000`, kategorilerden biri 10,000 benzersiz değer). Her profil için pipeline creation, fit, transform, predict süresi, RSS peak ve encoded feature sayısı kaydedilmelidir. En az 5 tekrarın medyanı ve p95’i raporlanmalıdır.

Önerilen kabul eşikleri ekip tarafından veri boyutuna göre belirlenmelidir; başlangıç kontrolü olarak pipeline creation için 100 ms, predict p95 için mevcut baseline’ın 1.25 katı ve bellek için container limitinin %70’i aşılmaması izlenebilir. Bunlar evrensel SLA değildir; gerçek yük testiyle kalibre edilmelidir.

## 3. Auto-merge bootstrap’un `main` branch’e entegrasyonu

PR kendi head branch’indeki workflow ile kendisini güvenli biçimde merge edemez. Bootstrap, workflow dosyasının önce trusted default `main` branch’e ulaşmasını sağlayan ayrı bir değişikliktir.

### Pipeline yapılandırma sırası

1. Workflow-only bootstrap PR oluşturun: yalnız `.github/workflows/auto-merge.yml` ve gerekiyorsa workflow test dokümanı.
2. `pull_request_target` kullanımını ve `permissions` bloğunu security review’dan geçirin.
3. Job koşullarının aynı repository, `main`, açık PR ve `automerge` etiketiyle sınırlı olduğunu doğrulayın.
4. Gerçek review gate’i olarak `reviewDecision == APPROVED` kontrolünü kullanın; self-approval geçerli kabul edilmez.
5. Bağımsız maintainer approval ve required CI kontrolleri alındıktan sonra bootstrap PR’ı guarded manual helper ile squash merge edin.
6. GitHub Actions sayfasında workflow’un source branch’inin `main` olduğunu doğrulayın.
7. Branch protection’da required approvals, required checks, conversation resolution ve squash policy’yi koruyun.
8. Sonraki PR’larda önce review, sonra `automerge` label; workflow yalnızca uygun koşullarda `gh pr merge --auto --squash` çalıştırmalıdır.
9. Workflow değişiklikleri privileged CI code olarak tekrar review edilmelidir.

### Main’e alınacak workflow örneği

Aşağıdaki örnek repository içinde [`examples/ci/auto-merge-bootstrap.yml`](../examples/ci/auto-merge-bootstrap.yml) olarak tutulur. Bootstrap PR ile `.github/workflows/auto-merge.yml` konumuna alınmadan etkin değildir.

```yaml
name: Opt-in PR Auto Merge

on:
  pull_request_target:
    types: [labeled, synchronize, reopened, ready_for_review]
    branches: [main]

permissions:
  contents: write
  pull-requests: write

jobs:
  enable-auto-merge:
    if: >-
      github.event.pull_request.head.repo.full_name == github.repository &&
      github.event.pull_request.base.ref == 'main' &&
      github.event.pull_request.draft == false &&
      contains(github.event.pull_request.labels.*.name, 'automerge')
    runs-on: ubuntu-latest
    steps:
      - name: Require an independent approval
        env:
          GH_TOKEN: ${{ secrets.GITHUB_TOKEN }}
          PR_NUMBER: ${{ github.event.pull_request.number }}
        run: |
          decision=$(gh pr view "$PR_NUMBER" --repo "$GITHUB_REPOSITORY" --json reviewDecision --jq '.reviewDecision')
          test "$decision" = "APPROVED"

      - name: Enable squash auto-merge
        env:
          GH_TOKEN: ${{ secrets.GITHUB_TOKEN }}
          PR_NUMBER: ${{ github.event.pull_request.number }}
        run: gh pr merge "$PR_NUMBER" --auto --squash --repo "$GITHUB_REPOSITORY"
```

Bu örnekte `GITHUB_TOKEN` yalnız trusted `pull_request_target` workflow’unda kullanılır; fork PR’ları koşul nedeniyle dışarıda bırakılır. Branch protection yine son kontrol noktasıdır. Workflow approval kontrolü branch protection’ın yerine geçmez; ek fail-closed katmanıdır.

## Production go/no-go koşulları

PR #6 için production veya auto-merge readiness şu koşulların tümü sağlanmadan `GO` olarak işaretlenmemelidir: tam test suite başarılı, Python 3.10/3.11/3.12 CI başarılı, gerçek bağımsız maintainer approval mevcut, workflow `main` branch’inde, required branch protection kontrolleri aktif, JSON artifact checksum’li ve secrets Git dışında, protected production environment hazır ve rollback artifact’i doğrulanmış.
