# Finans Otomasyonu Mimarisi — Sunum Scripti

## Slayt 1 — Amaç ve kapsam

**Ekran metni:** Günlük finans verisinden güvenli haftalık rapor ve gelecek ay bütçe tahmini.

**Konuşmacı notu:** Bu mimari, günlük harcama kayıtlarını kategorilere ayırır, olağandışı ve tekrarlayan işlemleri izler, aylık bütçe tahmini üretir ve haftalık raporları e-posta ile paylaşır. Amaç finansal kararları otomatikleştirmek değil, inceleme ve planlama sürecini şeffaflaştırmaktır.

## Slayt 2 — Veri akışı

**Ekran metni:** Transactions → Categorization → Monitoring → Forecast → Report → Email.

**Konuşmacı notu:** Girdi işlemleri tarih, merchant, açıklama ve tutar alanlarını taşır. Kategorilendirme raporu `expense_categories.json`, işlem izleme raporu `transaction_monitor.json`, grafik ve bütçe tahmini ise ayrı artifact’ler olarak saklanır.

## Slayt 3 — Haftalık cron operasyonu

**Ekran metni:** Pazartesi 08:00 · flock · isolated reports/weekly · SMTP dry-run.

**Konuşmacı notu:** Haftalık cron şablonu ayrı bir lock ve log kullanır. Böylece aylık forecast işiyle çakışma azaltılır. Gerçek cron yalnız kalıcı hostta, güvenli `.env` ve SMTP ayarlarıyla etkinleştirilmelidir; sandbox’ta gerçek teslim iddia edilmez.

## Slayt 4 — Bütçe tahmini

**Ekran metni:** Trend + volatilite tamponu + enflasyon + mevsimsellik.

**Konuşmacı notu:** Model son aylara ağırlık veren trendi, volatilite tamponunu ve kullanıcının açıkça verdiği yıllık enflasyon ile gelecek ay mevsimsellik katsayısını birleştirir. Çıktı bir karar desteği aracıdır; resmi enflasyon verisi veya garanti edilmiş harcama tahmini değildir.

## Slayt 5 — İşlem izleme

**Ekran metni:** Merchant-level anomalies · recurring payments · human review.

**Konuşmacı notu:** `daily_transaction_monitor.py` merchant bazında tutar sapmalarını ve yaklaşık aylık tekrarları bulur. `review_required` alanı yalnızca insan incelemesi sinyalidir; fraud tespiti değildir.

## Slayt 6 — CI ve reusable skill

**Ekran metni:** Local validation → pytest → shell checks → JSON contract → coverage.

**Konuşmacı notu:** `finance-automation-pr-validation` skill’i aynı doğrulama sürecini farklı ekip repository’lerine taşır. PR #6 için özel betik tam suite’i ve örnek JSON’u kontrol eder; generic wrapper başka pytest repository’lerinde de çalışır.

## Slayt 7 — Release pipeline

**Ekran metni:** Validate → Coverage → Immutable artifact → Approval → Deploy → Smoke test.

**Konuşmacı notu:** Örnek release workflow’u önce test ve coverage çalıştırır, sonra checksum’li immutable artifact üretir. Production deploy protected environment onayından sonra başlar. OIDC veya environment secret kullanılır; kimlik bilgileri Git’e yazılmaz.

## Slayt 8 — Monitoring ve alert

**Ekran metni:** Prometheus textfile metrics · Grafana · failure webhook.

**Konuşmacı notu:** Health check status, duration, failure count ve timestamp metrikleri üretebilir. Prometheus alert kuralları başarısız veya yavaş health check’leri işaretler. Grafana dashboard operasyon ekibine durum, son check yaşı, failure trendi ve failure oranını gösterir.

## Slayt 9 — Rollback ve chaos dry-run

**Ekran metni:** Stop job → Verify checksum → Redeploy previous → Health check → Re-enable.

**Konuşmacı notu:** Rollback runbook’u önce işi durdurur, önceki immutable artifact’i checksum ile doğrular ve production approval ile yeniden deploy eder. `simulate_production_rollback.sh` aynı adımları production’a dokunmadan simüle eder. Böylece ekip gerçek incident öncesinde görev paylaşımını prova eder.

## Slayt 10 — Auto-merge güvenlik modeli

**Ekran metni:** Opt-in label + same repository + main + required checks.

**Konuşmacı notu:** Auto-merge workflow’u tüm PR’ları otomatik birleştirmez. Aynı repository’den gelen, `main` hedefli ve manuel `automerge` etiketi verilen PR’larda GitHub’ın required checks ve branch protection kuralları geçildikten sonra squash merge’i etkinleştirir. Workflow’un önce default `main` branch’ine ulaşması gerekir; PR kendi head branch’indeki workflow ile kendisini merge edemez. PR yazarı kendi PR’ını approve edemediği için bağımsız maintainer onayı gerekir. Acil olmayan manuel alternatif, checks doğrulandıktan sonra `scripts/prepare_pr6_merge.sh` aracını açık confirmation değişkeniyle çalıştırmaktır.

## Slayt 11 — Test ve kanıt

**Ekran metni:** Integration suite · 87 passed · act validation · audit logs.

**Konuşmacı notu:** Entegrasyon suite’i rollback failure path’i, health success/failure metrikleri, alert wiring, Grafana dosyası ve runbook bağlantılarını kontrol eder. Yerel `act` komutu yalnız validation job’ını çalıştırır; production deployment yapmaz.

## Slayt 12 — Sorumlu kullanım ve sonraki adımlar

**Ekran metni:** Secrets outside Git · human review · protected production · rollback ready.

**Konuşmacı notu:** Production’a geçmeden önce SMTP, cron timezone, log rotation, retention, alert routing ve finans varsayımları ekip tarafından onaylanmalıdır. Bu sistem eğitimsel ve operasyonel karar desteğidir; kişisel finans, kredi, fraud veya yatırım kararlarında tek kaynak olarak kullanılmamalıdır.
