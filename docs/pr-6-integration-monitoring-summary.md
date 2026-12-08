# PR #6 Integration, Monitoring and Auto-Merge Summary

Bu belge PR #6 kapsamındaki haftalık finans otomasyonu, rollback tatbikatı, monitoring ve CI/CD süreçlerinin tek sayfalık operasyon özetidir.

Alert durumlarını dış servise bağlanmadan simüle etmek için `scripts/simulate_monitoring_alerts.py`, mimariyi ekip toplantısında anlatmak için `docs/finance-automation-architecture-presentation.md` kullanılabilir.

## 1. Kapsam

PR #6 şu akışları birleştirir:

- Pazartesi 08:00 haftalık harcama raporu cron’u.
- Tutar anomalisi ve tekrarlayan ödeme izleme.
- `transaction_monitor.json` çıktısının e-postaya eklenmesi.
- Enflasyon ve mevsimsellik içeren aylık bütçe tahmini altyapısıyla uyumluluk.
- Local validation, cross-repository skill validation ve GitHub Actions CI.
- Immutable release artifact, protected production approval ve rollback runbook.

## 2. Test katmanları

### Yerel PR validation

```bash
PYTHON_BIN=/absolute/path/to/python bash scripts/test_pr6_local.sh
```

Bu betik shell syntax, `git diff --check`, tam pytest suite’i ve örnek JSON sözleşmesini kontrol eder.

### Cross-repository validation

```bash
PYTHON_BIN=/absolute/path/to/python \
  bash scripts/validate_finance_automation_repo.sh /absolute/path/to/other-repository
```

Bu akış, hedef repository’deki pytest projesini ve mevcut cron installer’larını genel kurallarla doğrular.

### Integration suite

`tests/test_pr6_integration.py` aşağıdakileri test eder:

- Rollback dry-run’ın seçili hata adımında güvenle durması.
- Başarılı health check’in Prometheus status metriklerini yazması.
- Başarısız health check’in failure metriği üretmesi ve webhook olmadan kontrollü hata dönmesi.
- Release workflow’un alert ve health-check scriptiyle bağlantısı.
- Prometheus rules, Grafana dashboard ve rollback runbook sözleşmesi.

Beklenen güncel sonuç: `87 passed`; Python 3.10 CI uyumluluğu için CSV/JSON’dan gelen `object`, `string` ve `category` sütunları categorical pipeline’a açıkça dahil edilir. Bu regresyonu [`tests/test_python_compatibility.py`](../tests/test_python_compatibility.py) doğrular.

## 3. Monitoring kurulumu

Health check, node_exporter textfile collector için metrik yazabilir:

```bash
METRICS_FILE=/var/lib/node_exporter/textfile_collector/finance_automation.prom \
  bash examples/monitoring/production_health_check.sh https://service.example.com
```

Dosyalar:

- `examples/monitoring/prometheus.yml`: node_exporter scrape hedefi.
- `examples/monitoring/finance-automation-alerts.yml`: failure ve latency alert kuralları.
- `examples/monitoring/grafana-finance-automation-dashboard.json`: import edilebilir dashboard başlangıç şablonu.

Metrikler:

- `finance_automation_health_status`
- `finance_automation_health_check_total`
- `finance_automation_health_check_failures_total`
- `finance_automation_health_check_duration_seconds`
- `finance_automation_health_check_timestamp_seconds`

`ALERT_WEBHOOK_URL` yalnız GitHub Environment secret veya monitoring platform secret olarak sağlanmalıdır.

## 4. Grafana panel önerileri

Mevcut dashboard’a eklenen paneller:

- Son health check yaşı.
- Son bir saatte check ve failure sayıları.
- Son bir saatte failure oranı.

Ekip kendi exporter’ını eklediğinde şu paneller önerilir:

| Panel | Önerilen metric | Amaç |
|---|---|---|
| Report freshness | `finance_automation_report_age_seconds` | Son raporun güncelliğini izlemek |
| Anomaly volume | `finance_automation_transaction_anomaly_count` | Olağandışı işlem hacmini izlemek |
| Recurring payment review | `finance_automation_recurring_review_count` | İnceleme gereken tekrar eden ödemeleri görmek |
| Email delivery | `finance_automation_email_delivery_status` | SMTP teslim durumunu izlemek |
| Cron duration | `finance_automation_cron_duration_seconds` | Rapor üretim süresindeki artışı yakalamak |
| Budget forecast drift | `finance_automation_forecast_delta_ratio` | Tahmin ile gerçekleşen harcama farkını izlemek |

Bu ek metric’ler mevcut shell script tarafından üretilmez; dashboard’a eklenmeden önce exporter sözleşmesi ve label cardinality tasarlanmalıdır.

## 5. Auto-merge güvenlik modeli

`.github/workflows/auto-merge.yml` mevcut ve opt-in çalışır. Merge’in etkinleşmesi için:

1. PR hedefi `main` olmalı.
2. PR aynı repository’den gelmeli.
3. `automerge` etiketi manuel olarak eklenmeli.
4. Required CI ve branch protection kontrolleri başarılı olmalı.
5. GitHub squash auto-merge’i uygun zamanda çalıştırmalı.

Workflow otomatik olarak her PR’ı birleştirmez. PR #6 için etiketi eklemeden önce review, test ve production release notes kontrolleri tamamlanmalıdır.

### Main branch bootstrap sırası

`pull_request_target` workflow’u yalnızca default branch’teki trusted workflow dosyasını kullanmalıdır. Bu nedenle PR #6’nın kendi head branch’indeki `auto-merge.yml` dosyası PR #6’yı kendi kendine merge edemez. Güvenli entegrasyon sırası şöyledir: önce yalnızca `.github/workflows/auto-merge.yml` içeren küçük bir bootstrap PR oluşturun veya dosyayı zaten trusted olan bir maintainer’ın `main` branch’ine eklemesini sağlayın; workflow permissions ve same-repository/main/`automerge` koşullarını inceleyin; bağımsız maintainer approval alın; required checks geçtikten sonra guarded merge helper ile bootstrap PR’ı squash merge edin; GitHub Actions sayfasında workflow’un `main` branch’ten yüklendiğini doğrulayın; branch protection ve required approvals ayarlarını değiştirmeden gelecekte review sonrası `automerge` etiketi kullanın.

PR #6 için bu bootstrap tamamlanmış sayılmaz; gerçek maintainer approval, tüm required checks ve workflow’un `main` üzerinde görünür olması birlikte sağlanmalıdır.

### Approval dry-run JSON

Gerçek review göndermeden kontrol mantığını çalıştırmak için:

```bash
python3 scripts/simulate_pr6_maintainer_approval.py \
  --pr 6 \
  --repo ifuatgucluer/my-demo-repo \
  --output docs/pr-6-maintainer-approval-dry-run.json
```

Rapor, varsayımsal approval ile gerçek GitHub approval’ı birbirinden ayırır; her CI check’in sonucunu, `automerge` etiketini, base branch’i ve `autoMergeRequest` durumunu kaydeder. Ayrıntılı alan açıklamaları [`docs/pr-6-maintainer-approval-dry-run.md`](pr-6-maintainer-approval-dry-run.md) içindedir. Rapor üretimi review, label, auto-merge veya merge işlemi yapmaz.

## 6. Production ve rollback

Örnek release workflow’u:

```bash
ACT_BIN=act bash scripts/validate_release_workflow_act.sh
```

Rollback tatbikatı:

```bash
bash scripts/simulate_production_rollback.sh --fail-at health-check
```

Gerçek rollback adımları için [`docs/runbooks/production-rollback.md`](runbooks/production-rollback.md) okunmalıdır. Sandbox doğrulaması production deployment veya gerçek SMTP teslimi anlamına gelmez.
