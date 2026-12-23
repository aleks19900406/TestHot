# TODO: optimizacije in popravki v mapi tests

Nastalo iz statičnega pregleda cele mape (4 agenti, brez zagona testov). Številke vrstic so iz pregleda, pred popravkom jih preveri.
Ko začneš novo sejo, reci: "izvedi korak 1 iz TODO_optimizacije.md".

Stanje: 196 py datotek, ~70.000 vrstic. Mape: bio21, bio21Prem, bio24, bio25, lib, pb_logging.

---

## Stanje izvedbe (2026-12-01)

Narejeno (vse nepotrjeno v gitu, nič ni bilo zagnano na napravi, vse datoteke se prevedejo):
- Korak 1 (napake): izvedeno za bio21, bio21Prem, bio24, bio25 in lib (stall_guard, helpers). Agenti so vsako točko najprej preverili v trenutni kodi.
- Korak 4 (hitrost), samo: `bio25` `digital_box_output()` (cache preklopne tabele), `auto_recipes.py` en `TesseractReader` in `child_menu_start` izračunan enkrat.

Preskočeno namenoma (potrebuje napravo ali odločitev):
- G650_ph1 `PHASE_1` bere `System_phase2`, `check_program_end`, G650_ph2 `test_000_other_test.py:378-432`, `t_proposed_convert`
- BBT: `exit(1)` v bio21 in bio25, `command == " "`, filter imen listov, `set_up_test_classes()` v bio25 in bio24/A800
- bio25: CraftG `test_13:266` proti `:113`, `device_disconnect`, `auto_recipes.py:42` in `:1021`, `setLevel(WARNING)`
- bio24/bio21Prem: `dish_parameters('normal')`, `cropImage`/`on_off_state` v `test_06`, `display_config`, `digital_out[1]` proti `[6]` pri bio21Prem `open_door`/`close_door`, `PYSA_60` v `PYRO_MODEL`, `T3IN1_45` v G800
- Korak 2 (ruff): ruff ni nameščen, "neuporabljeni" importi v `__init__.py` so ponovni izvozi (zlomili bi teste).
- Koraki 3 (preimenovanje `exaples`, RPC podatki, UNC pot, git ignore), 4 (ostalo) in 5 (refaktoringi) niso narejeni.

Opombe z izvedbe:
- `check_error_14` in `max_time_*_G650` zdaj lahko padeta (prej tiho prešla).
- bio25 `info_door_lock` uporablja `self.switch('DOOR_LOCK')`. Polariteto na CraftG preveri na napravi.

---

## Korak 1: napake (~1 h, nizko tveganje) — IZVEDENO, glej zgoraj

### bio25
- [ ] `if 'MF' and 'MW' in name` preverja samo `'MW'`. Popravi v `'MF' in n and 'MW' in n`.
  - `Elements/automatic_tests/test_00_special_test.py:243`
  - `Elements/automatic_tests/test_01_max_min_temp_and_time.py:231`
  - `Elements/automatic_tests/test_02_system_running_check_heaters.py:378`
  - `Elements/automatic_tests/test_03_menu_translation.py:634`
- [ ] `test_02_system_running_check_heaters.py:79` kliče `time.sleep`, vendar je `time` funkcija. Uporabi `sleep`.
- [ ] `test_02_...py:134-155`: `read_power='10'` je niz, `freq` postane `None`, odštevanje sproži TypeError.
- [ ] `test_03_menu_translation.py:250`: `menu_string` ni definiran v `else` veji (NameError).
- [ ] `CraftG/.../test_13:266` ima `-int(x/step - 3)`, vrstica 113 pa `-int(x/step) - 3`. Preveri, kateri je pravi.
- [ ] `Elements/automatic_tests/auto_recipes.py`:
  - `:351` in `:450`: `list(dict_string.values())[-1]` pade pri praznem slovarju.
  - `:680`: `.index('G1_4')` sproži ValueError, docstring obljublja privzeto vrednost 1.
  - `:1013`: UnboundLocalError pri praznem seznamu receptov.
  - `:34`: `check_auto_recipes = ''` brez tipa je atribut razreda, ne polje dataclass.
  - `:854`, `:914`: nastavita `flag_check_child_text` in `flag_check_child_child_text`, ki nista deklarirani (deklarirana sta `..._childe_...`).
  - `:150`: `not in ['PS','S']` je vedno resničen znotraj `in ['CSM','CSL','CSH','ULH']`.
  - `:1018`: `self.title_en = lang` je verjetno spodrsljaj pri kopiranju.
  - `:42`: `button_press-1` je lahko -1.
  - `:7`: `from numpy import number` je neuporabljen in prekrit v `:220`.
- [ ] `bio25/__init__.py`:
  - `:4172-4209` `info_door_lock` ima trdo vpisan `digital_out[1]` (na G je to rezervoar). Uporabi `self.switch('DOOR_LOCK')`.
  - `:2709` `str(MAX_TEMP) > model_temp_max()` primerja leksikografsko ("90" > "250").
  - `:808-835` `repeat_index` se ne ponastavi med sestavinami in opisom.
  - `:2267` `find_menu_elements` ob vsakem klicu nastavi root logger na WARNING.
  - `:1852` `node_name = x = x` (tipkarska napaka).
- [ ] Preveri API teardown: `device.device_disconnect()` (`CraftF/__init__.py:59`, `CraftG/__init__.py:60`, `Elements/__init__.py:58`), osnova uporablja `device.disconnect()`.

### bio21Prem + bio24
- [ ] `self.digital_box_heaters_G800()` ne obstaja (9 klicev v `bio24/G800/.../test_06_production.py`, npr. vrstici 247 in 350, enako v `bio21Prem/G800`). Dodaj skupen `digital_box_heaters(sheet)` v osnovo.
- [ ] `bio24/__init__.py:1354`: `Intensity_EN` bere iz `[lang]`, mora biti `['EN']`.
- [ ] Imena modelov `PYRO_60`, `PYROSA_60` v `test_06:97,124,156`, `test_03:54`, `test_04:672,734`, medtem ko `bio24/data.py:14-15` uporablja `PY_60`, `PYSA_60`. (Sklep iz imen, ni zagnano. Preveri.)
- [ ] `bio24/__init__.py:1294` uporablja `dish_parameters('normal')`, okoliške vrstice pa `SetLevel`.
- [ ] `test_06_production.py:162-218`: `cropImage` in `on_off_state` sta dodeljena samo v `if` vejah.
- [ ] `bio24/__init__.py:1064-1071`, `bio21Prem/__init__.py:1084-1091`: `display_config` je nedefiniran za neznan tip.
- [ ] `bio24/__init__.py:1389-1419`, `1615-1632`: `heaterON == [""]` da `results = None`, `compare_heaters` kliče `int('')`.
- [ ] `bio21Prem/__init__.py:829-837` uporablja `digital_out[1]` za vrata, bio24 pa `[6]`. Preveri, ali je razlika namerna.
- [ ] Sporočilo ob teardown pravi "TestBaseBio25" v bio24 (`G800/__init__.py:35,78`).
- [ ] `ImageCalibration.py:65`: IndexError pri praznem `currentPoint`, skript se zažene ob uvozu.

### bio21
- [ ] Pokvarjeni importi (ImportError ob zbiranju testov):
  - `G650_ph2/automatic_tests/test_05_settings.py:14`: `automatic_tests_PHASE2.test_00_probake`.
  - `IconLedPlus_ph2/enhancement/test_05_enhancement_settings.py:14`
  - `.../test_06_enhancement_adaptive_sense.py:2`
  - `.../test_08_enhancement_step_bake.py:20`: kažejo na `automatic_tests`, mapa se zdaj imenuje `enhancement`.
- [ ] `sett_temp_PT1000` ne obstaja, pravilno je `set_temp_PT1000`. Napaka je tiha, ker teče v niti časovnika:
  - `G650_ph1/.../test_02_auto_recipes.py:335`
  - `test_02_1_auto_recipes_pizza_oven.py:350`
  - `G650_ph2/.../test_02_auto_recipes.py:362`
  - recepti IconLedPlus ph1 in ph2 (vrstice 346, 349, 353)
- [ ] `test_02_auto_recipes.py:779` (in pizza različica): `system` bi moral biti `system1`.
- [ ] `test_08_enhancement_step_bake.py:304`: `>= 10` znotraj `range(10)` ne more biti resničen (vrstica 280 ima pravilno `>= 9`).
- [ ] Testi, ki ne morejo pasti: `check_error_14` (`G650_ph1/test_000_device_reset.py:156-170`), `max_time_*_G650` (`test_01_auto_bake.py:95-123`), `check_program_end` (`test_000_device_reset.py:28-37`).
- [ ] `G650_ph1/test_000_device_reset.py:46`: ime `PHASE_1`, bere list `System_phase2`.
- [ ] `G650_ph2/test_000_other_test.py:378-432`: razveji po `repeat` namesto po `workingMode`.
- [ ] `IconLedPyro/test_01_error.py:158`: manjka f-predpona.
- [ ] `test_00_probake.py:346,357` (in ekvivalenti): `t_proposed_convert` izračunan, nikoli uporabljen.

### BBT (`test_BBT_automatic.py`, 4 kopije v bio21 + po ena v bio24/bio25)
- [ ] `ExcelExecutor` definiran dvakrat.
- [ ] `run_test` ujame `NameError`, `getattr` pa sproži `AttributeError`; goli `except:` je nato sledi `fn(**kwargs)` (UnboundLocalError).
- [ ] `exit(1)` v knjižničnem kodi.
- [ ] `command == " "` po `.strip()` ne more biti resničen.
- [ ] Filter imen listov z `continue` ne izloči neveljavnih listov (`sheet_names` se uporabi nespremenjen).
- [ ] `countLoop` nedefiniran pri 0 ponovitvah.
- [ ] `bio25` različica: `set_up_test_classes()` je zakomentiran (`:145`), zato modul ne registrira nobenega testa.

### lib
- [ ] `lib/helpers.py` `type_excel_convert(self, ...)`: neuporabljen `self`, `number` in `state` nedefinirana pri nepodprtem tipu.
- [ ] `lib/stall_guard.py`: dodaj atribute razreda `_ocr_fail_streak = 0` in `_stall_recovery = False` (odpade `getattr`), naj bo `stall_ocr_limit` nastavljiv, `print` zamenjaj z `logging`. Preveri še, ali je po resetu treba ponoviti `setUp`, in dodaj `skipped`/`expectedFailures` v `_report_snapshot`.

---

## Korak 2: samodejno čiščenje (~15 min, zelo nizko tveganje)
- [ ] `ruff check --select F --fix` (neuporabljeni importi: 189 v bio21, 434 v bio21Prem/bio24, 587 v bio25).
- [ ] f-stringi brez parametrov (~440).
- [ ] `from random import *` (4 datoteke), `from re import S`.
- [ ] Neveljavni escape zaporedji `"image_recipes\OCR..."` v 5 `test_00` datotekah in `"lib\PATH TO JSON "` (`bio21Prem/__init__.py:1654`, `bio24/__init__.py:1635`). Placeholder `GOOGLE_APPLICATION_CREDENTIALS` odstrani ali beri iz okolja.
- [ ] Odstrani mrtvo kodo: triple-quote bloki (`bio25/__init__.py:446-494`, `1623-1633`, `4083-4111`; razredi M2, M4 v `test_06`), zakomentirane vrstice, neuporabljene metode (`saveImage_and_createExcel`, `start_up_screen`, `grab_dryness`, `clamp_child_menu`, `sort_and_join_node_and_method`).
  - POZOR: `lib/BBT_command.py` kliče `set_temp_meat_probe`, `saveImage_BBT`, `image_calibration`, ta imena ohrani.

## Korak 3: higiena (~0,5 dneva)
- [ ] Preimenuj `test_00_exaples.py` v `test_00_examples.py` (5 mest: bio21Prem/G800, H800, bio24/A800, G800, H800). Pred tem preveri skripte, ki jih kličejo po imenu (`test_runner_app.py:224` samo pretvori pot v modul).
- [ ] V G800/H800 sta `test_00_specific_test.py` in `test_00_exaples.py` zamenjani po vsebini. Uskladi imena z vsebino.
- [ ] RPC podatki za prijavo v URL-ju: `bio21Prem/__init__.py:342` (`http://user:pass@...:9001/RPC2`), prestavi v konfiguracijo.
- [ ] UNC pot `\\rndapp.ad.gorenje.si\OvenLogJSONs` je v `pb_logging/logger.py:30` in `pb_logging/settings.json:9`. Naj bo en vir.
- [ ] `pb_logging/config/` (128 sledenih JSON, ~11,7 MB, vključno z `Backup/`), `log_800.docx`, `Test_relay_4_6.txt`: razmisli o `.gitignore`.
- [ ] Korenski `requirements.txt`, ni `conftest.py`/`pytest.ini`.
- [ ] `UI_VERSION`/`PB_VERSION` iz `test_06_production.py` v `data.py` posamezne platforme.
- [ ] Prazne `__init__.py` (25) NE briši, `test_runner_app.py:224` uporablja `python -m unittest <modul>`.

## Korak 4: hitrost (~0,5 dneva, nizko tveganje)
- [ ] `self.switch()` (66 klicev) znova odpre Excel pri vsakem klicu (`bio25/__init__.py:2625-2644`). Dodaj `lru_cache` po `type_str`.
- [ ] `set_temp_PT1000` bere txt ob vsakem klicu in ne zapira datotek (`bio25` `:1193`, `1251`, `1308`; enako `bio24` `:707`, `782`, `839`).
- [ ] `TesseractReader` se ustvari ob vsakem klicu (`auto_recipes.py:64`, klican do 10-krat na vozlišče, `Elements test_00:17`, `test_02:107`, `CraftF test_00:17`). Uporabi singleton `_get_tesseract_reader()` (`bio25/__init__.py:71`) oz. `self.image_to_text`.
- [ ] `child_menu_start` se računa za vsakega otroka (`auto_recipes.py:656`, klic `:858`). Izračunaj enkrat pri `:974` in shrani v `MenuState`.
- [ ] `dish_parameters(...)` (~49-krat v `bio25/__init__.py`, ~49-krat v `auto_recipes.py`, ~39-krat v `bio24/__init__.py`) in `system_parameters()` (64-krat): dvigni v lokalno spremenljivko, v `running_menu` (`auto_recipes.py:89-208`) je ~25 klicev.
- [ ] `icon[7].grab() == [] or icon[7].grab() == 0` kliče napravo dvakrat (bio24 `:443`, `883`, `904`, `908`, `936`). En pomožen klic.
- [ ] Dvojni OCR na istem izrezu (`bio24/G800/test_03:126-127`, `173`, `175`, `226-230`; `bio25/__init__.py:1353`, `3080-3081`, `3140-3141`).
- [ ] `wait()` v `test_06` je kopiran 18-krat in dela vrteč se čakalni cikel (busy-wait).
- [ ] Modulska `doc = Bio24(...)` + `doc.configure(DATA_ROOT)` ob uvozu v 32 datotekah: ustvari leno ali v fixture.

## Korak 5: večji refaktoringi (po korakih, ena datoteka naenkrat, na pravi napravi)
Vrstni red po vrednosti/tveganju:
1. [ ] `test_06_production.py` (bio21Prem + bio24): razredi M1..M9 v tabelo podatkov (~5000 vrstic manj, tveganje nizko).
2. [ ] BBT: ena skupna datoteka s tovarno (`dt`, `EXCEL_PATH`) (~400 vrstic).
3. [ ] `lib/common/`: identične funkcije iz štirih `__init__.py` (`recover_*`, `_device_healthcheck`, `_ensure_das_ready`, `_reconnect_device`, `compare_string`, `saveImage*`, `transform_image`, `rotate_*`, `find_all_indexes`, `replace_on_index` ...) (~450 vrstic). `lib/stall_guard.py` je že tak vzorec. Nato `lib/paths.py` (blok `DATA_ROOT` iz 4 `data.py`) in `lib/constants.py` (`SLEEP_*`).
4. [ ] Združi bazi bio21Prem in bio24 (~90 % enaki, 41 identičnih metod) (~900 vrstic).
5. [ ] bio21: skupni pomožni moduli (`check_system` 27x, `digital_box_heaters_PHASE_1` 23x, `random_parameter` 18x, `check_icon_temp` 16x), osnovni razred jih že ima (`bio21/__init__.py:271-300`) (~1500-2000 vrstic). 65 ovojnih razredov (`_pyro`, `_steam_assist`) zamenjaj z zanko/mixinom (~800).
6. [ ] bio25: opis družine (tip, enum modela, seznam preskočenih, privzeti model, preslikava izhodov) + skupen generator testov za CraftF/CraftG (~2000-2300 vrstic). Imena generiranih testov ohrani stabilna zaradi poročil.
7. [ ] `auto_recipes.py`: združi `compere_node_string` in `prerunning_node_menu` (iterator + callback), zamenjaj `if/elif` po `recipes_name` s slovarjem, združi veji `len==3`/`else` v `check_prerunning_info`.
8. [ ] bio25 `__init__.py` (4470 vrstic v enem razredu): razdeli na mixine, tabelaričen `info_*`, `set_temp_PT1000`/`set_temp_meat_probe` in `check_*_min/max` (~1200 vrstic). Visoko tveganje, majhni commiti, imena metod ohrani.
9. [ ] bio21: parametriziraj recepte/bake teste po napravah (G650 ph1/ph2, IconLedPlus ph1/ph2) (~3000 vrstic, srednje tveganje).
10. [ ] Elements: konstante za ID-je touch (29, 30, 90, 92, 46, 59, 51, 40), tabelaričen `check_plus_menu_translation` (~300 vrstic), `eval(f'..ModelF.{model}')` (64 mest v 32 datotekah) zamenjaj z `getattr`.

## Opombe
- Testi niso bili zagnani, ker potrebujejo napravo. Pred večjimi refaktoringi preveri, ali obstaja referenčni zagon.
- Najbolj vroče sklepe (modelna imena `PYRO_60` proti `PY_60`, `device_disconnect` proti `disconnect`, `digital_out[1]` proti `[6]`) preveri na kodi/napravi, preden jih "popraviš".
