# Categorical Pipeline Benchmark Rehberi

Benchmark dosyası: [`tests/benchmarks/test_categorical_pipeline_benchmark.py`](../tests/benchmarks/test_categorical_pipeline_benchmark.py)

Çalıştırıcı: [`scripts/run_categorical_benchmark.sh`](../scripts/run_categorical_benchmark.sh)

## Kurulum ve çalıştırma

Geliştirme bağımlılıklarını kurun:

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-dev.txt
```

Benchmark’ı çalıştırın:

```bash
PYTHON_BIN=.venv/bin/python bash scripts/run_categorical_benchmark.sh
```

Daha kısa bir smoke benchmark için minimum tekrar sayısını düşürün:

```bash
BENCHMARK_MIN_ROUNDS=2 \
  PYTHON_BIN=.venv/bin/python \
  bash scripts/run_categorical_benchmark.sh
```

Script varsayılan olarak `--benchmark-only`, `--benchmark-sort=mean` ve `min/mean/median/max/rounds` sütunlarını kullanır. Normal pytest suite’i benchmark testlerini çalıştırmaz; benchmark’lar ayrı tutulduğu için CI test süresi gereksiz yere uzamaz.

## Veri profilleri

Benchmark üç sentetik mixed-type profil üretir:

| Profil | Satır | `MerchantSegment` cardinality | Amaç |
|---|---:|---:|---|
| `small` | 1.000 | 20 | Hızlı local smoke test |
| `medium` | 10.000 | 100 | Tipik ekip geliştirme yükü |
| `high_cardinality` | 10.000 | 1.000 | Encoder ve bellek baskısını görmek |

Her profilde numeric sütunlar (`ApplicantIncome`, `Credit_History`) ve object string sütunlar (`Education`, `Property_Area`, `MerchantSegment`) bulunur. Sabit random seed kullanıldığı için profiller karşılaştırılabilir.

## Ölçülen üç aşama

1. **Pipeline construction:** `build_pipeline(frame)` çağrısının süresi ölçülür. Bu aşama `select_dtypes(include=["object", "string", "category"])` seçiminin doğrudan overhead’ini gösterir.
2. **Pipeline fit:** `SimpleImputer`, `OneHotEncoder`, `StandardScaler` ve Logistic Regression birlikte fit edilir. Bu sonuç gerçek model eğitim maliyetini gösterir.
3. **Pipeline transform:** Fit edilmiş preprocessor üzerinde yalnız `transform` ölçülür. Bu, inference sırasında encoding gecikmesini gösterir.

## Sonuçları yorumlama

`mean` ortalama tur süresini, `median` tipik koşuyu, `max` uç değeri ve `rounds` tekrar sayısını gösterir. Karşılaştırma yaparken aynı Python, pandas, scikit-learn, CPU ve profile kullanılmalıdır. Tek bir çalıştırmanın sonucuyla production SLA kararı verilmemelidir; en az 5 tekrar ve mümkünse ayrı temiz runner’lar kullanılmalıdır.

Beklenen davranış, construction overhead’inin düşük kalması; fit ve transform maliyetinin ise encoded feature sayısı ve cardinality ile artmasıdır. High-cardinality profilinde `MerchantSegment` encoded kolonlarını ve RSS kullanımını ayrıca izleyin. Sparse output korunuyorsa bellek büyümesi dense matrise göre daha kontrollü olmalıdır.

## Örnek ölçüm sonucu

Sandbox üzerinde Python 3.12.3, pytest-benchmark 5.3.1 ve minimum 2 benchmark round ile alınan örnek sonuçlar aşağıdaki gibidir. Bu değerler production SLA değildir; yalnızca regression baseline’ı olarak kullanılmalıdır.

| Ölçüm | Profil | Ortalama |
|---|---|---:|
| Construction | small | 151.3 µs |
| Construction | medium | 175.9 µs |
| Construction | high-cardinality | 167.2 µs |
| Transform | small | 5.72 ms |
| Transform | medium | 13.78 ms |
| Transform | high-cardinality | 16.10 ms |
| Fit | small | 20.25 ms |
| Fit | medium | 44.58 ms |
| Fit | high-cardinality | 55.08 ms |

Bu örnekte construction süresi üç profil arasında düşük ve birbirine yakın kalırken transform ile fit süresi cardinality ve satır sayısıyla artmıştır. High-cardinality fit, small profile’a göre yaklaşık 2.7 kat daha uzun ölçülmüştür. Bu artışın önemli bölümü 1.000 benzersiz `MerchantSegment` kategorisinin one-hot encoding ve Logistic Regression fit maliyetidir; dtype listesini genişleten `select_dtypes` çağrısının kendisi değildir.

## Baseline ile karşılaştırma

Dtype düzeltmesinin etkisini ölçmek için iki sürüm karşılaştırılabilir:

- **Fixed:** `object`, `string`, `category` categorical transformer’a gönderilir.
- **Baseline:** yalnız eski davranışı temsil eden, object sütunları yanlış numeric yola gönderen sürüm.

Baseline’ın fit aşamasında TypeError vermesi beklenir; bu nedenle “daha hızlı” olması olumlu bir sonuç değildir. Doğru kıyas, fixed pipeline’ın başarılı ve istikrarlı çalışması; fit/transform latency ile memory’nin kabul edilen sınırlar içinde kalmasıdır.

## Önerilen CI kullanımı

Benchmark’ı her PR’da zorunlu gate yapmak yerine nightly veya manuel workflow olarak çalıştırın. Pull request CI’da yalnız regression testleri çalışsın. Benchmark sonucu baseline’ın p95 süresini belirgin biçimde aşarsa artifact olarak saklanmalı ve performans incelemesi açılmalıdır.
