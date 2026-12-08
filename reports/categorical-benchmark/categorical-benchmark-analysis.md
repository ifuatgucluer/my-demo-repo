# Categorical Dönüşüm Benchmark Analiz Raporu

Bu rapor `pytest-benchmark` JSON çıktısından üretilmiştir. Süreler aynı runner üzerindeki karşılaştırmalı ölçümlerdir; production SLA olarak yorumlanmamalıdır.

![Categorical pipeline benchmark](categorical-benchmark-performance.png)

## Ölçüm tablosu

| Aşama | Profil | Ortalama | Medyan | Tur |
|---|---|---:|---:|---:|
| construction | small | 0.168 ms | 0.157 ms | 1511 |
| construction | medium | 0.162 ms | 0.155 ms | 2986 |
| construction | high_cardinality | 0.160 ms | 0.154 ms | 2529 |
| fit | small | 18.442 ms | 17.855 ms | 22 |
| fit | medium | 49.793 ms | 46.857 ms | 22 |
| fit | high_cardinality | 56.655 ms | 56.223 ms | 17 |
| transform | small | 6.141 ms | 6.039 ms | 145 |
| transform | medium | 15.293 ms | 15.359 ms | 65 |
| transform | high_cardinality | 19.011 ms | 18.884 ms | 54 |

## Grafiksel yorum

Construction çubuklarının profiller arasında birbirine yakın olması, `select_dtypes` categorical seçim mantığının pipeline oluşturma maliyetini anlamlı biçimde artırmadığını gösterir. Fit ve transform çubuklarında medium ve high-cardinality profillerinin yükselmesi ise maliyetin kategori sayısı, encoded feature sayısı ve satır hacmiyle ilişkili olduğunu gösterir.

High-cardinality profilindeki artış doğrudan bir regression olarak kabul edilmemelidir. Bu profil daha fazla kategori üretir; doğru karşılaştırma aynı cardinality ile eski ve yeni implementation’ın p95 sürelerini ölçmektir. Production kararı için encoded feature sayısı, RSS peak, p95 latency ve model doğruluk metrikleri birlikte izlenmelidir.

## Önerilen karar

Measured construction overhead düşük ve test suite başarılı olduğu için categorical dtype düzeltmesi performans açısından kabul edilebilir görünür. High-cardinality kullanımında sparse encoding, cardinality sınırı ve benchmark regression alarmı korunmalıdır.
