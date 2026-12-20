# PR #6 Production Release Notes

**Release candidate:** PR #6 — `feature/weekly-expense-report-automation`

**Release status:** Production adayı; bu sandbox ortamında production deployment veya gerçek SMTP teslimi yapılmamıştır.

## Özet

Bu sürüm haftalık finans raporlamasını ve işlem izleme çıktısını otomatikleştirir. Her Pazartesi 08:00’de harcama kategorileri, işlem anomalileri ve tekrarlayan ödemeler üretilir; `transaction_monitor.json` haftalık e-posta raporuna eklenir.

## Dahil edilen değişiklikler

- Haftalık cron şablonu ve kalıcı host installer’ı.
- Ayrı weekly lock, log ve `reports/weekly/` çıktı dizini.
- Tutar anomalileri ve tekrarlayan ödeme analizi.
- E-posta betiğinde tekrarlanabilir `--attachment` desteği.
- Örnek `transaction_monitor.json` çıktısı.
- PR #6 yerel validation betiği.
- `finance-automation-pr-validation` skill’i ve cross-repository unit testi.
- Opt-in, `automerge` etiketli PR’lar için squash auto-merge workflow’u.
- Yerel `act` doğrulama scripti ve yalnız validation job’ını çalıştıran örnek komut.
- Production health check ve opsiyonel failure webhook alert entegrasyonu.
- Kullanıcı odaklı [production rollback runbook](../runbooks/production-rollback.md).
- Dry-run rollback tatbikatı ve Prometheus/Grafana metrik örnekleri.
- PR #6 değişikliklerini uçtan uca doğrulayan integration test suite’i.

## Doğrulama

- `86 passed`.
- `bash -n scripts/install_weekly_expense_cron.sh`.
- `git diff --check`.
- Bağımsız fixture repository’de generic validator: `1 passed`.
- Skill validation: `Skill is valid!`.
- Örnek monitor JSON sözleşmesi doğrulandı.
- Rollback dry-run, health success/failure metrics, alert wiring, dashboard ve runbook entegrasyonu test edildi.

Health check, `METRICS_FILE` verildiğinde Prometheus textfile collector formatında status, duration, failure ve timestamp metrikleri üretir. `examples/monitoring/prometheus.yml`, `finance-automation-alerts.yml` ve Grafana dashboard örneği bu metrikleri izlemek için eklenmiştir.

Rollback adımlarını production’a dokunmadan simüle etmek için:

```bash
bash scripts/simulate_production_rollback.sh --fail-at health-check
```

Bu tatbikat yalnızca audit log üretir; deployment, cron, database, SMTP veya webhook işlemi yapmaz.

Örnek release workflow’unu production deploy etmeden yerelde doğrulamak için Docker ve `act` kurulu bir makinede:

```bash
ACT_BIN=act bash scripts/validate_release_workflow_act.sh
```

Bu komut yalnızca `validate` job’ını çalıştırır. Production deploy job’ı ve failure webhook’u gerçek endpoint olmadan çalıştırılmaz.

## Production ön koşulları

1. PR #6’yı `main` branch’ine merge etmeden önce tüm required CI kontrollerini ve review onaylarını tamamlayın.
2. Hedef ekip repository’sine `examples/ci/finance-automation-release.yml` dosyasını uyarlayarak `.github/workflows/` altına taşıyın.
3. GitHub’da `production` environment oluşturun ve en az bir required reviewer approval kuralı ekleyin.
4. Deploy yetkisini uzun ömürlü anahtar yerine OIDC ve cloud provider role trust policy ile verin.
5. `PRODUCTION_URL` ve deploy role bilgisini environment variable olarak tutun; SMTP şifreleri, `.env` ve finansal sırları Git’e koymayın.
6. Kalıcı hostta `.env` dosyasını yalnız cron kullanıcısının okuyabileceği izinlerle oluşturun.
7. İlk çalıştırmada e-posta betiğini `--dry-run` ile ve sınırlı test alıcısıyla doğrulayın.
8. Cron timezone, SMTP TLS/SSL ayarı, disk alanı, log rotation ve rapor retention politikasını doğrulayın.

## Kontrollü deployment akışı

- Sürüm tag’i oluşturun: `vMAJOR.MINOR.PATCH`.
- CI test, coverage, artifact üretimi ve SHA-256 checksum adımlarını tamamlasın.
- `production` environment approval kapısından geçmeden deploy başlamasın.
- Deploy yalnız immutable artifact checksum doğrulamasından sonra çalışsın.
- Deploy sonrasında `/health` smoke test’i çalışsın.
- Smoke test başarısızsa trafiği eski release’e yönlendirin veya önceki immutable artifact’i yeniden deploy edin.

## Rollback planı

1. Son başarılı release tag’ini ve artifact checksum’unu belirleyin.
2. Yeni cron sürümünü durdurun veya ilgili lock/job kaydını geçici olarak devre dışı bırakın.
3. Önceki immutable artifact’i production environment onayıyla yeniden deploy edin.
4. SMTP bağlantısını `--dry-run` ile, ardından sınırlı alıcıyla doğrulayın.
5. Eski rapor ve log dosyalarını silmeden olay zamanını, release SHA’sını ve hata çıktısını kaydedin.
6. Sonraki cron çalışmasından sonra rapor, monitor JSON ve e-posta eklerini manuel olarak kontrol edin.

## Bilinen sınırlamalar ve riskler

- Sandbox kalıcı cron daemon’ı veya gerçek SMTP teslimi sağlamaz.
- Monitor sonuçları kural tabanlı inceleme sinyalidir; fraud tespiti değildir.
- Örnek release workflow’undaki deploy komutu hedef ekibin platformuna göre doldurulmalıdır; örnek dosya tek başına deployment yapmaz.
- Alert webhook’u opsiyoneldir; `ALERT_WEBHOOK_URL` GitHub Environment secret olarak sağlanmadan dış bildirim gönderilmez.
- Production’da aylık gelir, enflasyon ve mevsimsellik varsayımları finans sorumlusu tarafından onaylanmalıdır.
