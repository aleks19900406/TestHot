# ConnectionRefusedError - Popravka in Izboljšave

## Problem
Testi so bili prekinjeni s `ConnectionRefusedError: [WinError 10061]` napako, ko naprava ni bila dostopna. Testni sistem ni imel mehanizma za ponavljanje poskusov in nadaljevanje testov.

## Rešitev

### 1. **Nova Helper Metoda: `retry_connection()`**
Dodana je nova metoda za varno ponovno povezovanje z eksponencialno zakasnjo:

```python
def retry_connection(self, max_retries=3, initial_delay=1):
    """Helper method to safely reconnect with exponential backoff"""
```

**Lastnosti:**
- Avtomatični retry do 3-krat (nastavljivo)
- Eksponencialna zakasnjenja (1s, 2s, 3s)
- Prijava napak v konzolo
- Vraća True/False glede na uspeh

**Uporaba:**
```python
if not self.retry_connection(max_retries=3, initial_delay=1):
    self.recover_dut_services()
```

---

### 2. **Posodobljena Metoda: `standby_mode()`**
Dodana je retry logika pri resetiranju povezave:

```python
if not self.retry_connection(max_retries=3, initial_delay=1):
    self.recover_dut_services()
```

Če retry ne uspe, sistem avtomatsko pokliče `recover_dut_services()` za ponovno inicijalizacijo.

---

### 3. **Ojačana Metoda: `find_auto_menu()`**
Dodana je kompletna retry logika za iskanje nastavkov:

**Spremembe:**
- Retry do 3-krat pri napakih
- Eksponencialna zakasnjenja
- Bolje logiranje napak
- Vrnitev iz metode ob uspehu

```python
while retry_count < max_retries:
    try:
        # Povezovanje in procesiranje
        return  # Uspešno
    except (ConnectionRefusedError, ConnectionResetError, ConnectionError):
        retry_count += 1
        sleep(1 + retry_count)  # Eksponencialna zakasnjenja
```

---

### 4. **Razširjeno Error Handling v `walkRunning()`**
Sedaj metoda loči med različnimi vrstami napak:

**Prejšnje:**
```python
except ConnectionResetError:
    self.find_auto_menu(node)
```

**Novo:**
```python
except (ConnectionRefusedError, ConnectionResetError, ConnectionError) as ex:
    print(f'Connection refused/error: {type(ex).__name__}')
    self.find_auto_menu(node)
```

---

## Tok Izvajanja

```
1. Naprava ni dostopna (ConnectionRefusedError)
        ↓
2. retry_connection() poskuša 3-krat
        ↓
3. Če uspe → nadaljuj test
   Če ne uspe → recover_dut_services() → obnovljena inicijalizacija
        ↓
4. Test se nadaljuje avtomatsko
```

---

## Naprave, ki so Popravljene

✅ `find_auto_menu()` - Avtomatski retry + exponential backoff  
✅ `walkRunning()` - Boljši error handling za vse vrste Connection napak  
✅ `standby_mode()` - Retry + fallback na recover_dut_services()  
✅ `retry_connection()` - Nova helper metoda za splošno uporabo  

---

## Testiranje

Spremembe so kompatibilne z obstoječim kodom in ne spremenijo obstoječih funkcionalnosti.

**Kako testirati:**
1. Zavestno prekini povezavo med testom
2. Opazuj logiranje v konzoli
3. Test bi se moral avtomatsko nadaljevati

---

## Dodatne Napomene

- **Zakasnjenja:** Prilagodljive prek `initial_delay` parametra
- **Retry Poskusi:** Prilagodljivi prek `max_retries` parametra
- **Logiranje:** Vse napake so natisnjene v konzolo za debugging
- **Fallback:** `recover_dut_services()` je le zadnja možnost za rešitev

---

**Avtor:** Copilot  
**Datum:** 2026-12-02  
**Različica:** 1.0
