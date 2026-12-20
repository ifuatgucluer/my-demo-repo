# Sparse bellek analizi, optimizasyon önerileri ve CI incelemesi

Bu belge üç soruyu yanıtlar: ölçülen JSON ne söylüyor, hangi optimizasyonlar gerçekten kazanç sağlar ve CI raporu ile gerçek workflow tanımı birbirini tutuyor mu.

## Ölçümün okunması

`sparse-memory-comparison.json` tek bir profili kaydeder: 10.000 satır, 1.000 kategori, 10.000 non-zero değer ve `%0,1` density. Encoded matris `10.000 × 1.000` boyutundadır.

| Çıktı | Byte | MiB |
|---|---:|---:|
| Sparse `float32` CSR | 120.004 | 0,11 |
| Dense `float64` | 80.000.000 | 76,29 |
| Dense `float32` teorik değer alanı | 40.000.000 | 38,15 |

Sparse çıktı dense `float64` çıktısının `%0,15`’i kadardır; azaltma oranı `666,64×` ölçüldü. Dense `float32` yalnız değer alanını yarıya indirir, sıfır hücreleri saklamaya devam eder. Bu profilde dense `float32` bile sparse çıktının yaklaşık 333 katı bellek ister.

Sparse CSR boyutu üç diziden oluşur: `data` non-zero değerleri, `indices` sütun konumlarını, `indptr` satır başlangıçlarını tutar. `nnz` satır sayısına eşit olduğu için satır başına tek non-zero değer vardır; kazanç bu seyreklikten gelir.

Ölçüm yalnız matris belleğini kapsar. pandas DataFrame, Python nesne yükü, estimator iç kopyaları ve süreç RSS peak değeri bu sayılara dahil değildir. Gerçek bellek baskısı bu katmanlarda oluşabilir.

## Optimizasyon önerileri

**Sparse float32 sözleşmesini koruyun.** `sparse_output=True` ve `dtype=np.float32` ayarları `loan_prediction_error_analysis.py`, `loan_prediction_inference.py`, `loan_prediction_model_comparison.py` ve `loan_prediction_feature_engineered_solution.py` içinde aynı olmalıdır. Train ve predict arasında farklı encoder ayarı kullanmak, sessizce dense dönüşüme ve bellek artışına yol açar.

**Bilinmeyen kategori davranışını sabitleyin.** `handle_unknown="ignore"` inference sırasında görülmeyen kategori geldiğinde pipeline’ın kırılmasını önler. Bu davranışı regression testiyle korumak, ileride yapılacak bir encoder değişikliğinin üretimde hata vermesini engeller.

**Estimator uyumluluğunu doğrulayın.** Sparse girdi her estimator tarafından aynı verimlilikle işlenmez. Seçilen modelin sparse matrisi dense’e çevirmeden fit ve predict edebildiği ölçülmelidir; aksi halde encoder kazancı model katmanında kaybolur.

**RSS peak ve fit belleğini ölçün.** Mevcut benchmark encoder çıktısını ölçer. `resource.getrusage` veya `tracemalloc` ile süreç seviyesinde tepe bellek eklenmeli, fit süresiyle birlikte kaydedilmelidir. Bu, gerçek üretim maliyetine en yakın metriktir.

**Dense dönüşümü engelleyin.** `toarray()` çağrısı veya `sparse_output=False` kullanımı high-cardinality veride ani bellek sıçraması üretir. Kod taraması ve CI kontrolü bu tür bir geri dönüşü yakalamalıdır.

## CI raporunun doğrulanması

`docs/e6de22f-ci-and-memory-report.md` üç job’u ve `102 passed` yerel sonucu kaydeder. `.github/workflows/ci.yml` bu iddiayı destekler: `Python Tests and Coverage` workflow’u `3.10`, `3.11` ve `3.12` matrisini çalıştırır, `requirements-dev.txt` kurar, `pytest` komutunu coverage bayraklarıyla çalıştırır ve `scripts/test_pr6_local.sh` adımını ekler.

Rapordaki ifadeler workflow tanımıyla tutarlıdır. İki sınır vardır. Birincisi, rapor e6de22f için job kimliklerini ve sonuçlarını kaydeder; sonraki commit’ler için otomatik olarak güncellenmez. İkincisi, rapor CI’ın geçtiğini gösterir, branch protection veya deployment ayarlarının uygulandığını göstermez. Bu ayrım raporda açıkça yazılmıştır.

## GitHub Actions kalite kapısı

`scripts/check_sparse_memory_budget.py` benchmark JSON’unu şema ve eşik açısından doğrular. Zorunlu alanları, pozitif değerleri, `0 < density <= 1` aralığını, dense çıktının sparse çıktıdan büyük olmasını ve azaltma oranının eşiği aşmasını kontrol eder.

`.github/workflows/sparse-memory-benchmark.yml` bu kontrolü her pull request, `main` push ve manuel çalıştırmada uygular. Workflow benchmark’ı çalıştırır, eşiği `100×` olarak uygular, sonucu job summary’ye yazar ve JSON’u artifact olarak yükler.

Eşik `100×` seçildi çünkü ölçülen `666,64×` değerin altında geniş bir güvenlik payı bırakır; aynı zamanda dense’e geri dönüş gibi büyük bir regresyonu yakalar. Ekip kendi veri profiline göre bu değeri yükseltebilir.

Doğrulama:

```bash
python3 scripts/benchmark_sparse_memory.py \
  --rows 10000 \
  --categories 1000 \
  --output reports/categorical-benchmark/sparse-memory-comparison.json

python3 scripts/check_sparse_memory_budget.py \
  --report reports/categorical-benchmark/sparse-memory-comparison.json \
  --minimum-reduction-ratio 100
```

Ölçülen rapor `666,64x` ile geçer. Azaltma oranı `1,20x` olarak değiştirilmiş bir kopya `exit 1` ile reddedilir; böylece eşik kontrolünün gerçekten çalıştığı doğrulanmıştır.

## Sunum

PR #6 benchmark sonuçlarını özetleyen sekiz sayfalık sunum Slides projesi olarak hazırlandı: CI matrisi, ölçüm profili, bellek karşılaştırması, kazancın kaynağı, beş optimizasyon önerisi, GitHub Actions akışı ve karar sayfası.
