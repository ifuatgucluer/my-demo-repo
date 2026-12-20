# PR #6 CI ve sparse bellek raporu

## e6de22f CI sonucu

`e6de22fb0b86fdaa2ce64618125c1a503830ef3d` commit’i için GitHub Actions `Python Tests and Coverage` çalışması `48128172711` başarıyla tamamlandı. Üç Python matrisi işi de `SUCCESS` durumundadır.

| İş | Sonuç | GitHub bağlantısı |
|---|---|---|
| Python 3.10 | SUCCESS | [job 147696785547](https://github.com/ifuatgucluer/my-demo-repo/actions/runs/48128172711/job/147696785547) |
| Python 3.11 | SUCCESS | [job 147696785393](https://github.com/ifuatgucluer/my-demo-repo/actions/runs/48128172711/job/147696785393) |
| Python 3.12 | SUCCESS | [job 147696784832](https://github.com/ifuatgucluer/my-demo-repo/actions/runs/48128172711/job/147696784832) |

[Workflow run 48128172711](https://github.com/ifuatgucluer/my-demo-repo/actions/runs/48128172711) tüm test matrisinin tamamlandığı kayıttır. Bu sonuç CI testlerinin geçtiğini gösterir. Branch protection, Environment, secret, production deployment ve auto-merge ayarlarının uygulandığını göstermez.

## Sparse ve dense bellek karşılaştırması

Karşılaştırma [`scripts/benchmark_sparse_memory.py`](../scripts/benchmark_sparse_memory.py) ile aynı veri profili üzerinde yapıldı:

- 10.000 satır
- 1.000 kategori
- 10.000 non-zero değer
- encoded shape: `10,000 x 1,000`
- density: `0.001` yani `%0,1`

Ölçülen çıktı [`sparse-memory-comparison.json`](../reports/categorical-benchmark/sparse-memory-comparison.json) dosyasındadır.

| Çıktı | Bellek |
|---|---:|
| Sparse `float32` CSR (`data + indices + indptr`) | 120.004 byte, yaklaşık 117,2 KiB |
| Dense `float64` | 80.000.000 byte, yaklaşık 76,3 MiB |
| Dense `float32` teorik değer alanı | 40.000.000 byte, yaklaşık 38,1 MiB |

Sparse `float32` temsil, bu profilde dense `float64` çıktının yaklaşık `0,15%`’i kadar bellek kullanır. Dense `float64` çıktıya göre ölçülen azaltma oranı yaklaşık `666,6x`’tir. Dense `float32` yalnız değer alanını yarıya indirir; sıfır değerlerin tamamını sakladığı için sparse yapının avantajını ortadan kaldırmaz.

Bu ölçüm encoder çıktısının temel matris belleğidir. Python nesneleri, pandas DataFrame, estimator iç kopyaları ve süreç RSS peak değeri bu sayılara dahil değildir. Production kabul kriterlerinde ayrıca RSS peak ve model fit belleği ölçülmelidir.

## Validation artifact şeması

Gerçek dry-run çıktısı [`finance-skill-validation-report.json`](../reports/finance-skill-validation-report.json) dosyasında tutulur. Alanların anlamı şöyledir:

| Alan | Tip | Açıklama |
|---|---|---|
| `validation` | string | Çalıştırılan reusable skill adı |
| `mode` | string | Mutasyon yapılmadığını belirten `read-only-dry-run` değeri |
| `timestamp_utc` | string | ISO-8601 UTC validation zamanı |
| `skill_path` | string | Skill kurulum yolu |
| `payload_path` | string | Invocation payload yolu |
| `checks` | object | Yapısal ve dokümantasyon kontrolleri; beklenen değerlerin tamamı `true` |
| `side_effects` | object | GitHub ayarı, Environment, secret, deployment ve auto-merge değişikliklerinin yapılmadığını gösteren bayraklar |
| `result` | string | Tüm read-only kontroller geçtiğinde `passed` |

Validation kaydındaki beş `side_effects` bayrağı da `false`’tur. Bu nedenle rapor, gerçek branch protection değişikliği, secret yazımı, production deployment veya merge işlemi kanıtı değildir.

## Tekrarlanabilir komutlar

```bash
bash scripts/validate_finance_skill_dry_run.sh \
  examples/skill/finance-automation-pr-validation-invocation.json

python3 scripts/benchmark_sparse_memory.py \
  --rows 10000 \
  --categories 1000 \
  --output reports/categorical-benchmark/sparse-memory-comparison.json
```
