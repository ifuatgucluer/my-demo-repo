# Finance Automation PR Validation Skill Kullanım Kılavuzu

`finance-automation-pr-validation` skill’i; Python tabanlı finans otomasyonu PR’larını merge öncesinde yerel olarak doğrulamak için kullanılır. Bütçe tahmini, harcama raporu, işlem izleme, cron installer ve JSON çıktı sözleşmesi içeren değişikliklerde uygundur.

## Repository içinden hızlı kullanım

PR #6 için eklenen doğrulama betiğini repository kökünden çalıştırın:

```bash
PYTHON_BIN=/absolute/path/to/python \
  bash scripts/test_pr6_local.sh
```

Repository sanal ortamı `.venv` konumundaysa `PYTHON_BIN` vermek gerekmez:

```bash
bash scripts/test_pr6_local.sh
```

Coverage kontrolünü eklemek için:

```bash
RUN_COVERAGE=1 \
PYTHON_BIN=/absolute/path/to/python \
  bash scripts/test_pr6_local.sh
```

## Skill validator’ını başka repository’de kullanma

Skill dosyası Manus skill dizininde bulunur:

```text
/home/ubuntu/skills/finance-automation-pr-validation/
```

Başka bir repository’yi doğrulamak için:

```bash
PYTHON_BIN=/absolute/path/to/python \
  /home/ubuntu/skills/finance-automation-pr-validation/scripts/validate_local.sh \
  /absolute/path/to/other-repository
```

Bu repository içindeki aynı akış için `scripts/validate_finance_automation_repo.sh` wrapper’ı da kullanılabilir:

```bash
PYTHON_BIN=/absolute/path/to/python \
  bash scripts/validate_finance_automation_repo.sh /absolute/path/to/other-repository
```

Validator şunları yapar:

1. Repository’de `pytest.ini` veya `tests/` bulunduğunu kontrol eder.
2. Varsa aylık/haftalık cron installer’larının shell sözdizimini kontrol eder.
3. `git diff --check` çalıştırır.
4. `pytest -q` ile testleri çalıştırır.
5. `RUN_COVERAGE=1` verilirse ek coverage çalıştırır.

`tests/test_finance_validation_skill.py`, bu generic wrapper’ın geçici ve bağımsız bir Git repository’sinde çalıştığını otomatik olarak test eder. Böylece skill’in yalnızca `my-demo-repo` dosya düzenine bağlı kalmadığı doğrulanır.

## CI kullanımı

PR #6’nın `.github/workflows/ci.yml` dosyasında aynı doğrulama betiği CI’a eklenmiştir:

```yaml
- name: Run PR local validation script
  env:
    PYTHON_BIN: python
  run: bash scripts/test_pr6_local.sh
```

Bu adım, ana pytest/coverage adımına ek bir güvenlik katmanıdır. Test suite’i iki kez çalıştırdığı için CI süresini artırır; karşılığında yerel ve CI doğrulama yollarının aynı kalmasını sağlar.

## Beklenen sonuç

Başarılı bir çalışmada aşağıdakiler görülmelidir:

```text
81 passed
Sample contract OK; anomaly_count=1
Local PR validation passed.
```

Başka repository’lerde `transaction_monitor_sample.json` bulunmayabilir. Bu durumda repository’ye özgü script yerine skill’in genel `validate_local.sh` scripti kullanılmalıdır; bu genel script JSON örnek sözleşmesini zorunlu tutmaz.

## Güvenlik ve kapsam sınırları

- SMTP şifrelerini, `.env` dosyalarını veya gerçek finansal verileri commit etmeyin.
- Ephemeral sandbox içinde gerçek cron kurulumu veya e-posta teslimi iddia etmeyin.
- `--dry-run`, attachment ve JSON sözleşmesi kontrollerini gerçek SMTP bağlantısından önce kullanın.
- Anomali çıktıları insan incelemesi sinyalidir; fraud kararı veya kişisel finans tavsiyesi değildir.
