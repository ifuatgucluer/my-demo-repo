# Production Rollback Runbook

Bu kısa runbook, finans otomasyonu release’i production’da hata verdiğinde kullanıcıların güvenli biçimde önceki sürüme dönmesi içindir.

## Ne zaman rollback yapın?

Aşağıdakilerden biri varsa rollback başlatın:

- `/health` smoke test’i başarısızsa,
- rapor üretimi veya `transaction_monitor.json` çıktısı bozuksa,
- SMTP teslimi tekrarlı olarak başarısızsa,
- cron aynı işi çakışmalı biçimde çalıştırıyorsa,
- production gözlemlemesi beklenmeyen veri veya yüksek hata oranı gösteriyorsa.

Fraud veya finansal zarar şüphesinde önce job’ı durdurun ve sorumlu finans/operasyon ekibini bilgilendirin.

## Hızlı geri alma adımları

1. **İşi durdurun:** Yeni cron çalışmasını geçici olarak durdurun veya deployment platformunda release trafiğini önceki sürüme yönlendirin. Mevcut işlemi kesmeden önce `flock` ve job loglarını kontrol edin.
2. **Release’i belirleyin:** Son başarılı release tag’ini ve SHA-256 checksum’unu release kayıtlarından bulun.
3. **Immutable artifact’i doğrulayın:** Artifact’i indirin ve checksum kontrolü yapın:

   ```bash
   sha256sum --check finance-automation-<previous-sha>.sha256
   ```

4. **Önceki sürümü deploy edin:** Yalnız protected `production` environment onayıyla, ekip deployer’ının önceki immutable artifact komutunu çalıştırın.
5. **Sağlık kontrolü yapın:**

   ```bash
   PRODUCTION_URL=https://service.example.com \
     bash examples/monitoring/production_health_check.sh
   ```

6. **Rapor akışını doğrulayın:** Bir dry-run e-posta hazırlayın; `expense_categories.json`, `transaction_monitor.json` ve grafik eklerini kontrol edin. Gerçek alıcıya gönderim için ayrıca onay alın.
7. **Cron’u kontrollü biçimde açın:** İlk çalışmayı log ile izleyin; aynı raporun iki kez üretilmediğini ve lock dosyasının temizlendiğini kontrol edin.
8. **Olayı kaydedin:** Etkilenen release SHA’sı, başlangıç/bitiş zamanı, hata mesajı, rollback SHA’sı ve alınan aksiyonları incident kaydına ekleyin.

## Güvenli rollback tatbikatı

Runbook’u gerçek production’a dokunmadan simüle etmek için:

```bash
bash scripts/simulate_production_rollback.sh \
  --fail-at health-check \
  --audit-file /tmp/finance-rollback-drill.log
```

Script varsayılan olarak yalnızca dry-run yapar; deployment, cron, database, SMTP veya webhook çağrısı gerçekleştirmez. `--fail-at` ile `stop-job`, `verify-checksum`, `redeploy-previous`, `health-check` veya `reenable-cron` adımlarından birinde kontrollü hata simüle edilebilir. Audit dosyasını tatbikat kaydına ekleyin.

## Sonrasında

- Failed release’i yeniden etkinleştirmeyin; önce kök neden analizi ve test ekleyin.
- Alert webhook’unun çalıştığını ve gereksiz tekrar bildirim üretmediğini kontrol edin.
- Finansal verilerde tutarsızlık varsa raporları manuel olarak karşılaştırın; monitor bayraklarını fraud kararı olarak yorumlamayın.
- Rollback tamamlandıktan sonra release notes ve incident kaydını güncelleyin.

Bu runbook production erişim yetkisi, environment approval ve ekip deployer’ının var olduğunu varsayar. Sandbox ortamında gerçek rollback veya production deployment yapılmaz.
