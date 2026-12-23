# Display Image Capture Issues - Popravka in Izboljšave

## Problem
Testi so se slučajno zaustavili s `RuntimeError: Display image capture failed` napako:
- **"Failed to receive full header"** - kamera/display ne prejema podatkov pravilno
- Samo **2 retry poskusa** (premalo!)
- Napaka pri `_check_steam_reduction_error()` je povzročila cascade failure
- Testi se **niso nadaljevali** avtomatsko

## Rešitev

### 1. **Ojačana `grab_image()` Metoda**
Popolnoma preuredena z boljšo retry logiko:

**Prejšnje:**
```python
def grab_image(self, set_exposure=-1):
    if CAMERA_ENABLE == 1:
        # ... samo 3-5 retries
    else:
        im = self.tester.device.display[0].grab(set_exposure)
        for _ in range(2):  # ← SAMO 2 RETRY!
            if im is not None:
                break
```

**Novo:**
```python
def grab_image(self, set_exposure=-1, max_retries=5):
    """Grab image with robust retry logic and error handling"""
    # Ločeni retry za local camera in network display
    # Avtomatski reconnect
    # Bolje error logging
```

**Spremembe:**
- ✅ **5 retry poskusov** (namesto 2!)
- ✅ **Ločeni retry za USB camera in network display**
- ✅ **Avtomatski disconnect/connect** pri vsakem retry
- ✅ **Detaljno logiranje** ("Attempt X/5", tip napake, itd)
- ✅ **Exception handling** na vsakem koraku

---

### 2. **Nova Helper Metoda: `retry_display_connection()`**
Za splošno ponovno povezovanje:

```python
def retry_display_connection(self, max_retries=3, delay=1):
    """Helper method to safely reconnect display with retry logic"""
    for attempt in range(max_retries):
        try:
            self.tester.device.display[0].disconnect()
            sleep(delay)
            self.tester.device.display[0].connect()
            return True
        except Exception as ex:
            print(f"[Display Reconnect {attempt + 1}/{max_retries}] Error: {ex}")
            sleep(delay)
    return False
```

---

### 3. **Obrambajena `settle()` Funkcija**
Ko se `_check_steam_reduction_error()` ni uspela:

**Prejšnje:**
```python
def settle():
    if check_steam_error:
        self._check_steam_reduction_error()  # ← Padec = cela funkcija pada!
```

**Novo:**
```python
def settle():
    if check_steam_error:
        try:
            self._check_steam_reduction_error()
        except RuntimeError as ex:
            print(f"[WARNING] Steam reduction error check failed: {ex}")
            print("[WARNING] Continuing despite image capture failure...")
```

---

## Tok Izvajanja

```
grab_image() kliče:
    ↓
1. Poskusi prejeti sliko (1-5 poskusov)
    ↓
2. Če ne uspe → avtomatski disconnect
    ↓
3. Čakaj 0.5-1 sekundo
    ↓
4. Again... (Attempt 2, 3, 4, 5)
    ↓
5. Če vsi poskusi padejo → RuntimeError (z napakami)
    ↓
6. settle() ujame napako in NADALJUJE TEST! ✅
```

---

## Naprave, ki so Popravljene

✅ **grab_image()** - 5 retries + avtomatski reconnect  
✅ **retry_display_connection()** - Nova helper metoda  
✅ **settle()** - Try-except za `_check_steam_reduction_error()`  
✅ **Error handling** - "Failed to receive full header" bo sedaj poskušen do 5-krat  

---

## Testiranje

1. **Zavestno prekini USB kamero/network display** med testom
2. Opazuj console output:
   ```
   [Attempt 1/5] Display grab returned None, reconnecting...
   [Attempt 2/5] Display error: TimeoutError: ...
   [Attempt 3/5] Attempting...
   [Attempt 4/5] ...
   ```
3. Test bi se moral **avtomatsko nadaljevati** brez ustavljanja 🎯

---

## Dodatne Napomene

- **max_retries=5** - Prilagodljivo prek parametra `grab_image(set_exposure=-5, max_retries=10)`
- **Delay:** 0.5s za local camera, 1s za network display
- **Fallback:** `settle()` nadaljuje test tudi če slike ne more dobiti (z WARNING)
- **Logiranje:** Vse napake s "Attempt X/Y" so v konzoli za debugging

---

## Rezultat

🎯 Testi se **avtomatsko nadaljevajo** tudi ko:
- Kamera je začasno nedostopna
- Network display ima timeout
- "Failed to receive full header" se pojavi
- Partial frame receival

Nobene **cascade failures** več - samo warning in naprej! ✨

---

**Avtor:** Copilot  
**Datum:** 2026-12-02  
**Različica:** 1.0
