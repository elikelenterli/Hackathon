# PROJECT MARS — ARES-01

## Komanda: AQQ

## Komanda üzvləri
- (Eli,Ulvi,Cahid)

## İşə salma
```
python main.py --team "AQQ"
```
Giriş faylları (`sensors_dirty.csv`, `resources.csv`, `sectors.csv`, `strategies.csv`) skriptlərlə eyni qovluqda olmalıdır. Başqa qovluq üçün: `--data-dir yol`. Tədbirləri dəyişmək üçün: `--actions A1,A2,A5,A6`.
Nəticə faylları: `mission_result.json`, `report.html`, `final.csv`, `sector_summary.csv`, `resource_analysis.csv`.
Yalnız standart Python kitabxanaları istifadə olunur.

## Fayllar
- `main.py` — giriş nöqtəsi
- `data_utils.py` — oxuma, yoxlama, təmizləmə, sektor statistikası
- `models.py` — `Resource`, `Strategy`, `MissionManager`
- `build_report.py` — HTML hesabatı və JSON nəticəsi
- `test_mission.py` — testlər

## Seçilən strategiya: A1 + A3 + A5 + A6
Enerji ən az qalan saatı olan resursdur (6.67 saat, WARNING). Seçimdən sonra enerji 1500 kWh (30%), istehlak 120 kWh/saat, enerji müddəti 12.50 saat olur. Oksigen 19 saat olduğu üçün koloniya müddəti 12.50 saatdır (hədəf ≥ 10) → STABILIZED.

Səbəb: həyat təminatı sistemləri söndürülmür, yaşayışın komfortuna toxunulmur. Mənfi tərəflər: elmi fəaliyyət dayanır (A1), qida istehsalı azalır (A3), ehtiyat batareya istifadə olunur (A5), günəş panellərinin bərpası texniki müdaxilə tələb edir (A6).

## Data təmizləmə
1500 sətirdən 1400 etibarlı, 100 atılıb (hər sətir bir səbəblə sayılıb; təfsilat report.html-dədir).

## Testlərin nəticəsi (python test_mission.py)
```
[OK] test_boundary_values
[OK] test_cleaning_rules
[OK] test_duplicate_row
[OK] test_empty_file
[OK] test_full_mission_and_no_side_effects
[OK] test_invalid_action_codes
[OK] test_risk_boundaries
[OK] test_zero_consumption_and_zero_stock
8 test keçdi
```