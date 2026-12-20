# CSR, COO ve CSC karşılaştırması

Benchmark profili 10.000 satır, 1.000 kategori, 10.000 non-zero değer ve `%0,1` density içerir. Her format aynı one-hot matrisi üzerinde 100 kez matrix-vector multiplication çalıştırılarak ölçüldü. Süreler bu sandbox koşusunun ortalamalarıdır; CI kararlarında format seçimi için tek başına kullanılmamalıdır.

| Format | Toplam bellek | CSR’ye göre | Matvec ortalaması | CSR’ye göre |
|---|---:|---:|---:|---:|
| CSR | 120.004 byte | 1,00× | 0,02681 ms | 1,00× |
| COO | 120.000 byte | 1,00× | 0,02344 ms | 0,87× |
| CSC | 84.004 byte | 0,70× | 0,02020 ms | 0,75× |

## Bellek mekanizması

CSR `data`, sütun `indices` ve `rows + 1` uzunluğunda `indptr` saklar. Bu profilde `indptr` 40.004 byte’tır. COO `data`, `row` ve `col` dizilerini saklar; üç dizi de `nnz` uzunluğunda olduğu için toplamı 120.000 byte olur. CSC `data`, satır `indices` ve `categories + 1` uzunluğunda `indptr` saklar. Kategori sayısı satır sayısından küçük olduğu için CSC’nin indptr alanı yalnız 4.004 byte’tır.

Bu sonuç CSC’nin her zaman daha iyi olduğu anlamına gelmez. Matrisin satır sayısı kategori sayısından çok büyük olduğu için bu profil CSC’ye bellek avantajı veriyor. Başka bir shape’te CSR’nin indptr alanı daha küçük olabilir.

## Hız ölçümünün yorumu

Bu tek profilde COO ve CSC matvec ortalaması CSR’den daha düşük çıktı. Farklar çok küçük olduğu için işlemci, SciPy sürümü, thread ayarları ve benchmark ısınması sonucu etkileyebilir. Üretim kararı için kendi ana işlemini ölçmek gerekir.

CSR, satır dilimleme ve satır odaklı model pipeline’ları için güvenli varsayılandır. COO triplet inşası ve veri toplama için uygundur; tekrarlı aritmetik öncesinde CSR veya CSC’ye çevrilmelidir. CSC kolon dilimleme ve kolon odaklı algoritmalar için uygundur; `indptr` maliyeti kolon sayısına göre büyür.

## Önerilen seçim

- One-hot çıktıyı satır bazlı estimator’lara veriyorsanız CSR kullanın.
- Ham `(row, col, value)` kayıtlarını birleştiriyorsanız COO ile başlayıp fit öncesi CSR’ye dönüştürün.
- Kolon dilimleme veya kolon odaklı sparse algoritma baskınsa CSC’yi ölçerek seçin.
- Seçimi yalnız toplam byte’a göre yapmayın; `matvec`, row/column slicing, conversion time ve gerçek estimator fit belleğini birlikte ölçün.
- Benchmark’ı farklı `rows/categories` oranlarıyla tekrarlayın. Bu profilin CSC bellek avantajı `indptr` uzunluklarının shape’e bağlı olmasından kaynaklanır.

Çalıştırma:

```bash
python3 scripts/benchmark_sparse_formats.py \
  --rows 10000 \
  --categories 1000 \
  --repeats 100 \
  --output reports/categorical-benchmark/sparse-format-comparison.json
```
