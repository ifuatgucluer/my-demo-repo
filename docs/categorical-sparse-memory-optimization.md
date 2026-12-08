# High-Cardinality Sparse Matrix Bellek Optimizasyonu

Categorical sütunlar için önerilen encoder ayarı:

```python
from sklearn.preprocessing import OneHotEncoder
import numpy as np

encoder = OneHotEncoder(
    handle_unknown="ignore",
    sparse_output=True,
    dtype=np.float32,
)
```

## Neden bu değişiklik?

`OneHotEncoder` varsayılan olarak sparse çıktı üretse de bunu açıkça belirtmek gelecekteki bakım ve code review açısından önemlidir. `sparse_output=True`, çoğunlukla sıfırlardan oluşan one-hot matrisi dense `ndarray` yerine sparse matrix olarak tutar. `dtype=np.float32` ise non-zero değerlerin `float64` yerine yarı boyutlu float32 olarak saklanmasını sağlar.

Bu ayarlar özellikle high-cardinality sütunlarda önemlidir. Örneğin 50.000 satır ve 10.000 kategori için teorik dense matris 500 milyon hücre taşır. Sparse temsil yalnız gözlenen non-zero değerleri saklar; gerçek bellek kullanımı gözlenen kategori frekansına, index yapısına ve scipy sparse formatına bağlıdır.

## Uygulanan modüller

Ayarlar şu pipeline’lara uygulandı:

- `python/loan_prediction_model_comparison.py`
- `python/loan_prediction_inference.py`
- `python/loan_prediction_feature_engineered_solution.py`
- `python/loan_prediction_error_analysis.py`

`tests/test_python_compatibility.py` içinde encoder’ın sparse kaldığı ve dtype’ın `np.float32` olduğu doğrulanıyor.

## Dikkat edilmesi gerekenler

- `sparse_output=False` kullanmayın; dense dönüşüm high-cardinality veride memory spike oluşturabilir.
- `handle_unknown="ignore"` inference sırasında yeni kategoriler için korunmalı.
- Logistic Regression, Random Forest ve desteklenen gradient boosting modellerinin sparse input davranışı test edilmelidir.
- Model veya üçüncü parti estimator dense input istiyorsa tüm matrisi dense yapmak yerine cardinality azaltma, rare-category grouping veya uygun sparse uyumlu estimator değerlendirilmelidir.
- Float32 belleği azaltır; ancak bazı solver’lar içerde float64’e dönüştürebilir. Bu nedenle benchmark yalnız encoder output dtype’ını değil model fit RSS ve latency’yi de izlemelidir.
- High-cardinality alanlarda kategori sayısı, encoded feature sayısı, nnz, density ve peak RSS raporlanmalıdır.

## Önerilen ölçüm kodu

```python
encoded = encoder.fit_transform(frame[["MerchantSegment"]])
print({
    "shape": encoded.shape,
    "dtype": str(encoded.dtype),
    "nnz": encoded.nnz,
    "density": encoded.nnz / (encoded.shape[0] * encoded.shape[1]),
    "sparse": hasattr(encoded, "tocsr"),
})
```

`density` düşük kaldıkça sparse representation avantajı artar. Benchmark raporundaki high-cardinality fit/transform artışı, encoder’ın daha büyük feature uzayı işlemesinden kaynaklanır; construction aşamasındaki dtype seçiminin overhead’i değildir.
