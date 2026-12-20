# Finance validation skill, sparse encoder ve CI artifact ayrıntıları

Bu belge üç bileşenin birlikte nasıl çalıştığını açıklar: `finance-automation-pr-validation` skill’inin referans dokümanları ve invocation payload’u, high-cardinality categorical veriler için `OneHotEncoder` değişiklikleri ve CI içindeki dry-run validation workflow’u.

## Finance validation skill referansları

Skill’in ana dosyası [`/home/ubuntu/skills/finance-automation-pr-validation/SKILL.md`](file:///home/ubuntu/skills/finance-automation-pr-validation/SKILL.md) yerel validation akışını tanımlar. Repository’deki test komutları, shell syntax kontrolü, `git diff --check`, pytest, coverage ve JSON contract kontrolleri bu akışın temelidir.

`references/release-and-merge.md` release ve merge aşamasındaki sınırları tanımlar. Metin, self-approval’ın geçerli olmadığını, bağımsız maintainer review gerektiğini, guarded manual merge kullanımını ve `pull_request_target` workflow’unun önce trusted `main` branch’e alınmasını açıklar. Aynı referans branch protection dry-run scriptini, benchmark komutunu, AWS OIDC şablonunu, production environment rehberini ve örnek invocation payload’unu birbirine bağlar.

Repository tarafındaki [`docs/pr-6-production-readiness-and-bootstrap.md`](pr-6-production-readiness-and-bootstrap.md) dry-run JSON’un production artifact’i olarak nasıl korunacağını anlatır. Bu belge checksum, immutable artifact, protected environment, approval ayrımı ve fail-closed davranışını açıklar.

[`docs/production-environment-and-secrets.md`](production-environment-and-secrets.md) GitHub Environment, required reviewer, environment variables, secret kapsamı, OIDC ve audit adımlarını tanımlar. [`docs/aws-oidc-release-guide.md`](aws-oidc-release-guide.md) AWS IAM trust policy, `id-token: write` izni ve least-privilege deployment role kullanımını açıklar.

Categorical performans için [`docs/categorical-benchmark-guide.md`](categorical-benchmark-guide.md) benchmark profillerini ve ölçüm aşamalarını açıklar. High-cardinality sparse matrix ayarları [`docs/categorical-sparse-memory-optimization.md`](categorical-sparse-memory-optimization.md) içinde bulunur.

## Örnek invocation payload

Örnek payload [`examples/skill/finance-automation-pr-validation-invocation.json`](../examples/skill/finance-automation-pr-validation-invocation.json) dosyasındadır:

```json
{
  "skill": "finance-automation-pr-validation",
  "operation": "validate",
  "repository": ".",
  "python_bin": "python3",
  "dry_run": true,
  "checks": {
    "skill_structure": true,
    "release_merge_references": true,
    "branch_protection_payload": true,
    "production_environment_docs": true,
    "oidc_workflow_template": true,
    "categorical_benchmark_docs": true
  },
  "expected_side_effects": {
    "github_settings_changed": false,
    "environment_created": false,
    "secrets_written": false,
    "deployment_started": false,
    "auto_merge_enabled": false
  },
  "artifacts": {
    "dry_run_report": "/tmp/finance-skill-validation-report.json"
  }
}
```

`skill` alanı hangi reusable skill’in çağrıldığını belirtir. `operation` validation türünü ifade eder. `repository` hedef çalışma alanını gösterir. `python_bin` skill validator’ın kullanacağı Python yorumlayıcısını seçer. `dry_run: true` mutasyon yapılmaması gerektiğini ifade eder.

`checks` nesnesi beklenen doküman ve yapılandırma kontrollerini listeler. Validator bütün değerlerin `true` olmasını bekler. `expected_side_effects` nesnesindeki tüm değerler `false` olmalıdır. Bu bölüm, branch protection, Environment, secret, deployment veya auto-merge işlemlerinin invocation sırasında çalıştırılmadığını test eder.

## Payload doğrulama komutu

Payload’u skill ve repository referanslarıyla birlikte doğrulamak için:

```bash
bash scripts/validate_finance_skill_dry_run.sh \
  examples/skill/finance-automation-pr-validation-invocation.json
```

Script önce skill metadata’sını `quick_validate.py` ile kontrol eder. Sonra release/merge referanslarında production readiness, benchmark ve OIDC belgelerine bağlantı olduğunu arar. Payload JSON’u parse edilir. `dry_run` değeri ve yan etki bayrakları doğrulanır. Son olarak branch protection scripti dry-run modunda çalıştırılır.

Validator hiçbir GitHub API write çağrısı yapmaz. `APPLY_BRANCH_PROTECTION=1` komutunu çalıştırmaz. Environment, secret, cloud role, deployment veya merge işlemi başlatmaz.

## `loan_prediction_error_analysis.py` encoder değişikliği

`python/loan_prediction_error_analysis.py` içindeki `make_pipeline` fonksiyonu text sütunlarını `object`, `string` ve `category` dtype’larıyla categorical gruba alır. Encoder ayarı şöyledir:

```python
OneHotEncoder(
    handle_unknown="ignore",
    sparse_output=True,
    dtype=np.float32,
)
```

`handle_unknown="ignore"` validation veya inference verisinde eğitim sırasında görülmeyen kategori geldiğinde pipeline’ın kırılmasını önler. `sparse_output=True` one-hot matrisi sparse formatta tutar. `dtype=np.float32` değer belleğini float64’e göre azaltır.

Error analysis pipeline’ı threshold taraması için cross-validation ile kullanılır. Sparse encoder, categorical feature sayısı büyüdüğünde dense matrisin gereksiz bellek maliyetini önler. Model estimator’ın sparse input davranışı ayrıca benchmark edilmelidir.

## `loan_prediction_inference.py` encoder değişikliği

`python/loan_prediction_inference.py` içindeki `build_pipeline` aynı dtype sınıflandırmasını ve aynı sparse float32 encoder ayarını kullanır. Bu nokta train ve predict arasında önemlidir. Model artifact’i eğitimde hangi encoder sözleşmesiyle üretildiyse prediction aşamasında da aynı sparse yapı korunur.

Pipeline numeric ve categorical transformer’ları `ColumnTransformer` içinde ayırır. Numeric taraf median imputation ve scaling yapar. Categorical taraf most-frequent imputation ve sparse one-hot encoding yapar. Böylece CSV veya JSON’dan gelen `object` metin sütunları numeric scaler’a gönderilmez.

Yeni uyumluluk testi `test_inference_encoder_keeps_sparse_float32_output`, encoder’ın `sparse_output` değerini ve `np.float32` dtype’ını doğrular. İlgili fit testi de mixed-type DataFrame üzerinde pipeline’ın çalıştığını gösterir.

## High-cardinality bellek sonucu

High-cardinality sütunlarda asıl maliyet pipeline oluşturma değil, encoder’ın oluşturduğu feature alanının fit ve transform edilmesidir. Sparse yapı yalnız non-zero değerleri sakladığı için dense matris dönüşümüne göre daha az bellek kullanır. Buna rağmen kategori sayısı, encoded feature sayısı, `nnz`, density, RSS peak ve p95 latency izlenmelidir.

`float32` değer belleğini azaltır. Bazı solver veya estimator’lar içerde float64 kullanabilir. Bu yüzden yalnız encoder dtype’ını kontrol etmek yeterli değildir; model fit belleği de ölçülmelidir.

## CI workflow adımı

Örnek workflow [`examples/ci/finance-skill-dry-run-validation.yml`](../examples/ci/finance-skill-dry-run-validation.yml) dosyasındadır. Workflow `pull_request`, `push` to `main` ve manuel `workflow_dispatch` olaylarında çalışacak şekilde tasarlanmıştır. `contents: read` dışında izin istemez.

İş adımları şu sırayı izler:

1. Repository checkout edilir.
2. Python 3.12 kurulumu yapılır.
3. `requirements-dev.txt` yüklenir.
4. Onaylı skill provisioning adımı sonunda `SKILL_PATH/SKILL.md` kontrol edilir.
5. Invocation payload ile read-only validator çalıştırılır.
6. Validator scriptinde branch protection apply komutu çalıştırılmadığı kontrol edilir.
7. Varsa validation report artifact olarak yüklenir.

Workflow’un skill provisioning adımı örnektir. Ekip kendi onaylı kurulum yöntemini bu adıma koymalıdır. CI runner’da skill yolu mevcut değilse job başarısız olur; bu durum sessizce atlanmaz.

## CI artifact raporu

Artifact adı `finance-skill-dry-run-validation` olarak tanımlıdır. Retention süresi 7 gündür. Beklenen rapor yolu `/tmp/finance-skill-validation-report.json`’dır.

Validator artık bu yolu gerçekten JSON raporuyla doldurur. `VALIDATION_REPORT` environment variable’ı verilirse farklı bir yol seçilebilir. Rapor; validation zamanı, skill path, payload path, kontrol sonuçları ve yan etki bayraklarını içerir. Secret, token, transaction verisi ve credential rapora yazılmaz. `result: "passed"` yalnız read-only kontrollerin tamamlandığını ifade eder.

Örnek artifact yapısı şöyledir:

```json
{
  "validation": "finance-automation-pr-validation",
  "mode": "read-only-dry-run",
  "timestamp_utc": "2026-12-08T18:00:00+00:00",
  "skill_path": "/home/ubuntu/skills/finance-automation-pr-validation",
  "payload_path": "examples/skill/finance-automation-pr-validation-invocation.json",
  "checks": {
    "skill_structure": true,
    "release_merge_references": true,
    "branch_protection_payload": true,
    "production_environment_docs": true,
    "oidc_workflow_template": true,
    "categorical_benchmark_docs": true
  },
  "side_effects": {
    "github_settings_changed": false,
    "environment_created": false,
    "secrets_written": false,
    "deployment_started": false,
    "auto_merge_enabled": false
  },
  "result": "passed"
}
```

## CI çalıştırma örneği

```yaml
- name: Run read-only skill validation
  env:
    PYTHON_BIN: python
    SKILL_PATH: /home/ubuntu/skills/finance-automation-pr-validation
  run: |
    bash scripts/validate_finance_skill_dry_run.sh \
      examples/skill/finance-automation-pr-validation-invocation.json

- name: Upload validation report if present
  if: always()
  uses: actions/upload-artifact@v4
  with:
    name: finance-skill-dry-run-validation
    path: /tmp/finance-skill-validation-report.json
    if-no-files-found: ignore
    retention-days: 7
```

Bu artifact yalnız validation kanıtıdır. Branch protection değişikliği, Environment kurulumu, secret yazımı, production deployment veya auto-merge işlemi başlatmaz.


## e6de22f CI ve memory benchmark sonuçları

`e6de22fb0b86fdaa2ce64618125c1a503830ef3d` commit’i için [GitHub Actions run 48128172711](https://github.com/ifuatgucluer/my-demo-repo/actions/runs/48128172711) Python 3.10, 3.11 ve 3.12 matrislerinin tamamında başarılıdır. Ayrıntılı job bağlantıları, validation artifact şeması ve ölçülmüş sparse/dense karşılaştırması [`docs/e6de22f-ci-and-memory-report.md`](e6de22f-ci-and-memory-report.md) içinde tutulur.

High-cardinality karşılaştırmada `10.000 x 1.000` encoded matris ve `%0,1` density kullanıldı. Sparse `float32` CSR çıktısı `120.004` byte, dense `float64` çıktı `80.000.000` byte ölçüldü. Bu profil için dense `float64` belleğine göre yaklaşık `666,6x` azaltma elde edildi. Sonuç yalnız encoder matrisini kapsar; RSS peak ve estimator iç kopyaları ayrıca izlenmelidir.

Gerçek dry-run artifact’i [`reports/finance-skill-validation-report.json`](../reports/finance-skill-validation-report.json) dosyasındadır. `result` değeri `passed`, tüm yapısal kontroller `true` ve tüm yan etki bayrakları `false`’tur.
