# Sparse conversion coverage ve edge-case incelemesi

## Mevcut test kapsamı

`tests/test_sparse_memory_budget.py` gate’in 10 senaryosunu kapsıyor: başarılı rapor, eşik altı oran, eksik alan, geçersiz density değerleri, byte oranı tutarsızlığı, bozuk JSON, sonlu olmayan oran ve CSR component toplamı tutarsızlığı.

`tests/test_python_compatibility.py` categorical sütun seçimini, mixed-type pipeline fit işlemini, model karşılaştırma pipeline’larını ve inference encoder’ın `sparse_output=True` ile `np.float32` sözleşmesini kontrol ediyor.

Yerel seçili coverage koşusunda `16 passed` alındı. Bu koşu yalnız sparse gate ve Python compatibility testlerini topladı. `python/loan_prediction_error_analysis.py` için kapsama `%33`, `python/loan_prediction_inference.py` için `%31`, `python/loan_prediction_model_comparison.py` için `%49` oldu. Tüm repository modülleri aynı dar koşuda toplandığında toplam coverage `%4` göründü; bu sayı tüm modüller için kapsamlı suite coverage’ı değil, seçili test kapsamının tüm modüllere bölünmüş değerini ifade eder.

CI’nin gerçek workflow’u (`.github/workflows/ci.yml`) tam pytest suite’ini üç Python sürümünde ve coverage bayraklarıyla çalıştırır. Bu nedenle yerel seçili coverage sonucu, e6de22f CI raporundaki tüm suite sonucuyla karıştırılmamalıdır.

## High-sparsity dönüşüm edge case’leri

**Boş matris ve sıfır nnz:** `rows > 0` fakat bütün değerlerin sıfır olduğu bir matris, `data` ve index dizilerinin boş olmasını gerektirir. Gate şu anda `nnz > 0` bekliyor; bu tercih mevcut one-hot profilini korur ama genel amaçlı reusable skill için ayrı bir `allow_empty` modu düşünülmelidir.

**Tek satır veya tek kategori:** `indptr` uzunluğu her zaman `rows + 1` olmalıdır. Tek satırda off-by-one hatası, toplam CSR byte formülünü yanlış çıkarabilir.

**Kategori sayısının satır sayısından büyük olması:** CSR `indptr` satır sayısıyla, CSC `indptr` kategori sayısıyla büyür. Shape oranı değiştiğinde CSC’nin mevcut bellek avantajı kaybolabilir veya CSR avantajına dönüşebilir.

**Duplicate COO koordinatları:** COO aynı `(row, col)` çiftini birden fazla kez taşıyabilir. `tocsr()` veya `tocsc()` toplam yaparak `nnz` değerini değiştirebilir. Benchmark dönüşüm öncesi ve sonrası `nnz` değerlerini kontrol etmelidir.

**İndeks dtype değişimi:** SciPy bazı boyutlarda `int32`, daha büyük boyutlarda `int64` indeks kullanabilir. Metadata byte’ı iki katına çıkabilir; bu nedenle yalnız `data.dtype` değil `indices.dtype` ve `indptr.dtype` da raporlanmalıdır.

**NaN, sonsuz ve yanlış dtype:** Numeric değerlerde NaN veya sonsuz değerler sparse byte hesabını bozmaz, fakat estimator fit’ini bozabilir. Encoder çıktısının `float32` olduğu ve ratio alanlarının finite olduğu ayrı kontrol edilmelidir.

**Unknown category:** `handle_unknown="ignore"` bilinmeyen kategoriyi yeni kolon açmadan all-zero block olarak kodlayabilir. Bu durum density’yi düşürebilir ve inference shape’ini sabit tutar.

**Densification:** `toarray()`, `todense()` veya `sparse_output=False` çağrıları high-cardinality matrisi dense’e çevirebilir. Bu, encoder byte gate’inden geçse bile estimator katmanında RSS sıçraması yaratabilir; kod taraması ve RSS benchmark gerekir.

**Empty slice ve format dönüşümü:** Boş satır/kolon dilimleri CSR, COO ve CSC’de farklı shape metadata’sı taşıyabilir. `shape`, `nnz`, dtype ve matvec sonucunun birlikte test edilmesi gerekir.

## Sonraki test önerileri

1. `nnz=0` için açıkça kabul veya reddetme politikası ekleyin.
2. `rows=1`, `categories=1` ve `categories >> rows` profillerini benchmark matrise ekleyin.
3. Duplicate COO kayıtlarını CSR/CSC dönüşümü öncesi ve sonrası karşılaştırın.
4. `int64` indeks kullanan büyük shape için metadata maliyetini ölçün.
5. CSR/COO/CSC row slicing, column slicing, conversion ve matvec işlemlerini aynı tekrar sayısıyla ölçün.
6. Encoder → estimator zincirinde process RSS peak ve fit süresini artifact’e ekleyin.
