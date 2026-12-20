# PR #6 Maintainer Approval Dry-Run Raporu

Kaynak JSON: [`pr-6-maintainer-approval-dry-run.json`](pr-6-maintainer-approval-dry-run.json)

Üretim betiği: [`simulate_pr6_maintainer_approval.py`](../scripts/simulate_pr6_maintainer_approval.py)

## Güvenlik sınırı

Bu rapor read-only dry-run sonucudur. GitHub’a review göndermez, gerçek approval oluşturmaz, label değiştirmez, auto-merge request açmaz ve merge yapmaz. `simulated_review` alanı yalnızca karar mantığını test etmek için varsayımsal bağımsız maintainer onayını temsil eder.

## Alanların anlamı

- `mode`: Raporun salt-okunur simülasyon olduğunu belirtir.
- `pull_request`: PR numarası, açık/kapalı durumu, base/head branch ve GitHub merge state bilgisi.
- `simulated_review`: Varsayımsal maintainer kimliği ve approval durumu. `submitted_to_github: false` değişmez güvenlik göstergesidir.
- `prerequisites.independent_maintainer_approval`: Simülasyonda approval önkoşulunun sağlandığını gösterir; gerçek GitHub review’u değildir.
- `actual_github_approval_present`: GitHub metadata’sında gerçekten APPROVED review olup olmadığını gösterir.
- `all_required_checks_passed`: Okunan tüm check sonuçlarının başarılı olup olmadığını belirtir.
- `automerge_label_present`: `automerge` etiketinin mevcut olup olmadığını gösterir.
- `target_is_main`: PR’ın `main` branch’ini hedefleyip hedeflemediğini belirtir.
- `auto_merge_request_present`: GitHub auto-merge isteğinin gerçekten oluşturulup oluşturulmadığını gösterir.
- `checks`: Her CI kontrolünün adı, durumu, sonucu ve passed değerini listeler.
- `merge_ready_in_simulation`: Varsayımsal approval dahil tüm simülasyon önkoşullarının sonucu.
- `next_action`: Eksik gerçek approval veya başarısız check varsa önerilen güvenli sonraki adım.

## Mevcut PR #6 sonucu

Raporun üretildiği kontrolde:

- PR açık ve `main` hedefli.
- `automerge` etiketi mevcut.
- Gerçek GitHub approval mevcut değil.
- Python 3.10 kontrolü başarısız.
- Python 3.11 ve 3.12 kontrolleri başarılı.
- `autoMergeRequest` mevcut değil.
- Simülasyon sonucu `merge_ready_in_simulation: false`.

Python 3.10 düzeltmesi ve yeni uyumluluk testleri push edildikten sonra CI yeniden çalıştırılmalı; gerçek merge ancak bağımsız maintainer approval ve tüm required checks başarıyla tamamlandıktan sonra değerlendirilebilir.
