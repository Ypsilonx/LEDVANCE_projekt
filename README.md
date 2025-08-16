# 🏠 LEDVANCE SMART+WIFI Univerzální Manager

Univerzální Python aplikace pro správu a ovládání LEDVANCE SMART+WIFI zařízení pomocí Tuya protokolu s automatickým hledáním IP adres podle MAC adres.

## ✨ Klíčové funkce

- **📱 Automatické načítání zařízení** ze souboru `devices.json`
- **🔍 Inteligentní hledání IP adres** podle MAC adres pomocí ARP tabulky
- **💾 Cache IP adres** pro rychlé připojení při dalším spuštění
- **🔄 Automatické přehledání** IP adres při nedostupnosti zařízení
- **📡 Network discovery** pro aktualizaci ARP tabulky
- **⚡ Real-time monitoring** spotřeby energie
- **🎛️ Interaktivní ovládání** zařízení (zapnout/vypnout/přepnout)
- **📊 Detailní statistiky** všech DPS parametrů

## 🚀 Rychlý start

### 1. Instalace závislostí
```powershell
# Aktivace virtuálního prostředí (Windows)
.venv\Scripts\Activate.ps1

# Instalace závislostí
pip install -r requirements.txt
```

### 2. Spuštění aplikace
```powershell
python main.py
```

## 📁 Struktura projektu

```
LEDVANCE_projekt/
├── 📄 main.py              # Hlavní univerzální aplikace
├── 📄 devices.json         # Databáze zařízení (ID, MAC, klíče)
├── 📄 device_ips.json      # Cache IP adres zařízení
├── 📄 tinytuya.json        # Tuya Cloud konfigurace
├── 📄 requirements.txt     # Python závislosti
├── 📄 README.md           # Tato dokumentace
└── 📂 .venv/              # Virtuální Python prostředí
```

## 🎛️ Funkce aplikace

### 1. 📋 Seznam zařízení
- Zobrazuje všechna zařízení z `devices.json`
- Ukazuje ID, MAC adresy a cached IP adresy

### 2. 🔍 Hledání IP adres
- **ARP tabulka**: Nejdříve hledá v systémové ARP tabulce
- **Network discovery**: Ping sweep pro aktualizaci ARP
- **Full scan**: Kompletní Tuya scan sítě jako poslední možnost
- **Automatické ukládání**: Nalezené IP se ukládají do cache

### 3. 🔌 Připojení a ovládání
- Automatické připojení k vybraným zařízením
- Interaktivní menu pro ovládání:
  - 🟢 Zapnout / 🔴 Vypnout
  - 🔄 Přepnout stav
  - 📊 Zobrazit aktuální stav
  - ⚡ Detailní informace (všechny DPS)
  - 📈 30s monitoring spotřeby

### 4. 📡 Správa sítě
- Obnovení ARP tabulky
- Zobrazení IP cache
- Vyčištění IP cache

## 🔧 Technické detaily

### Podporovaná zařízení
- **LEDVANCE SMART+WIFI** (všechny typy)
- **Tuya protokol verze 3.3**
- Obecné Tuya zařízení s DPS ovládáním

### Komunikace
- **Lokální síť**: Přímé připojení přes IP (rychlé, bez internetu)
- **ARP monitoring**: Sledování MAC → IP mapování
- **Paralelní skenování**: Až 100 současných připojení

### Data Points (DPS)
- **DPS 1**: Hlavní spínač (True/False)
- **DPS 18**: Proud v mA
- **DPS 19**: Výkon ve W
- **DPS 20**: Napětí (hodnota/10 = skutečné V)
- **DPS 38**: Textový stav ("on"/"off")

## 📊 Monitoring a statistiky

### Real-time data
```
15:30:25 | 🟢 | 150W | 625mA | 240.6V
15:30:28 | 🟢 | 152W | 631mA | 240.5V
15:30:31 | 🔴 |   0W |   0mA | 240.6V
```

### Automatické statistiky
- 📈 Průměrný výkon
- ⬆️ Maximální výkon  
- ⬇️ Minimální výkon

## 🛠️ Konfigurace

### devices.json struktura
```json
{
  "device_id": {
    "name": "Název zařízení",
    "id": "device_id", 
    "key": "lokální_klíč",
    "mac": "aa:bb:cc:dd:ee:ff",
    "product_name": "LEDVANCE WIFI PLUG"
  }
}
```

### device_ips.json cache
```json
{
  "device_id": "192.168.1.100"
}
```

## 🔍 Řešení problémů

### Zařízení není nalezeno
1. Zkontrolujte MAC adresu v `devices.json`
2. Spusťte "Obnovit ARP tabulku" 
3. Použijte "Najít IP adresy" pro full scan

### Připojení selhává
1. Ověřte lokální klíč (`key`) v `devices.json`
2. Zkontrolujte, zda je zařízení online
3. Vyprázdněte IP cache a nechte znovu najít IP

### Pomalé hledání
- ARP tabulka: ~1s (nejrychlejší)
- Network discovery: ~10s
- Full scan: ~60s (nejpomalejší, ale nejspolehlivější)

## 📋 Požadavky

- **Python 3.7+**
- **Windows** (pro ARP tabulku)
- **tinytuya** knihovna
- Zařízení v **stejné síti**

## 🎯 Výhody oproti cloud řešení

- ⚡ **Okamžitá odezva** (bez internet latence)
- 🔒 **Soukromí** (vše lokálně)  
- 🌐 **Nezávislost na internetu**
- 📡 **Automatické IP hledání**
- 💾 **Persistentní cache**

---

**Autor**: GitHub Copilot  
**Verze**: 2.0 - Univerzální Manager  
**Datum**: 16. srpna 2025
