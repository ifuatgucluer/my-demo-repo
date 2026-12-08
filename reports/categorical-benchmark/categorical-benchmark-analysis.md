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

## Cardinality değişiminin sayısal etkisi

`small` profilinden `high_cardinality` profiline geçişte pipeline construction ortalaması 0.168 ms’den 0.160 ms’ye değişmiştir; fark yaklaşık `%4,8` azalma yönündedir ve benchmark gürültüsü içinde anlamlı bir construction penalty göstermemektedir. Buna karşılık fit süresi 18.442 ms’den 56.655 ms’ye çıkarak yaklaşık `3,07x`, transform süresi ise 6.141 ms’den 19.011 ms’ye çıkarak yaklaşık `3,10x` artmıştır.

`medium` profilinde 100 kategoriyle fit ortalaması 49.793 ms ve transform ortalaması 15.293 ms ölçülmüştür. 1.000 kategorili high-cardinality profilinde bu değerler sırasıyla 56.655 ms ve 19.011 ms olmuştur. Satır sayısı aynı kalırken cardinality’nin artması fit’te yaklaşık `%13,8`, transform’da yaklaşık `%24,3` ek maliyet oluşturmuştur. Bu fark encoder’ın ürettiği feature alanı ve modelin sparse matrisi işlemesiyle ilişkilidir.

Grafiğin doğru yorumu şudur: dtype düzeltmesi pipeline construction aşamasında anlamlı bir maliyet getirmemiş, ancak metin sütunlarını artık doğru biçimde encode ederek gerçek categorical fit/transform maliyetini görünür kılmıştır. Bu nedenle high-cardinality için kabul kriteri yalnız süre değil; encoded feature sayısı, sparse matrix memory, RSS peak ve p95 latency birlikte değerlendirilmelidir.

## Önerilen karar

Measured construction overhead düşük ve test suite başarılı olduğu için categorical dtype düzeltmesi performans açısından kabul edilebilir görünür. High-cardinality kullanımında sparse encoding, cardinality sınırı ve benchmark regression alarmı korunmalıdır.
