#!/usr/bin/env python3
"""
Univerzální LEDVANCE SMART+WIFI Manager
- Načítá zařízení z devices.json
- Automaticky hledá IP adresy podle MAC adres
- Ukládá IP adresy pro budoucí použití
- Automaticky přehledává IP při nedostupnosti
"""

import json
import subprocess
import socket
import threading
import time
import tinytuya
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

class LEDVANCEUniversalManager:
    def __init__(self):
        self.devices = {}
        self.device_ips = {}  # Cache IP adres
        self.load_devices()
        self.load_ip_cache()
    
    def load_devices(self):
        """Načte zařízení ze souboru devices.json"""
        try:
            with open('devices.json', 'r', encoding='utf-8') as f:
                self.devices = json.load(f)
            print(f"✅ Načteno {len(self.devices)} zařízení")
            for device_id, info in self.devices.items():
                name = info.get('name', 'Neznámé')
                mac = info.get('mac', 'Neznámé')
                print(f"  📱 {name} (MAC: {mac})")
        except FileNotFoundError:
            print("❌ Soubor devices.json nenalezen!")
            self.devices = {}
        except json.JSONDecodeError as e:
            print(f"❌ Chyba při čtení devices.json: {e}")
            self.devices = {}
    
    def load_ip_cache(self):
        """Načte cache IP adres"""
        try:
            with open('device_ips.json', 'r', encoding='utf-8') as f:
                self.device_ips = json.load(f)
            print(f"📋 Načteno {len(self.device_ips)} IP adres z cache")
        except FileNotFoundError:
            self.device_ips = {}
            print("💾 Vytvořím nový IP cache")
        except json.JSONDecodeError:
            self.device_ips = {}
            print("⚠️ IP cache poškozen, vytvořím nový")
    
    def save_ip_cache(self):
        """Uloží cache IP adres"""
        try:
            with open('device_ips.json', 'w', encoding='utf-8') as f:
                json.dump(self.device_ips, f, indent=2, ensure_ascii=False)
            print("💾 IP cache uložen")
        except Exception as e:
            print(f"❌ Chyba při ukládání IP cache: {e}")
    
    def get_arp_table(self):
        """Získá ARP tabulku pro mapování MAC -> IP"""
        arp_table = {}
        try:
            # Windows ARP tabulka
            result = subprocess.run(['arp', '-a'], capture_output=True, text=True)
            if result.returncode == 0:
                lines = result.stdout.split('\n')
                for line in lines:
                    # Formát: IP adresa MAC adresa typ
                    match = re.search(r'(\d+\.\d+\.\d+\.\d+)\s+([0-9a-fA-F]{2}[:-][0-9a-fA-F]{2}[:-][0-9a-fA-F]{2}[:-][0-9a-fA-F]{2}[:-][0-9a-fA-F]{2}[:-][0-9a-fA-F]{2})', line)
                    if match:
                        ip = match.group(1)
                        mac = match.group(2).lower().replace('-', ':')
                        arp_table[mac] = ip
                        
                print(f"📡 Načteno {len(arp_table)} záznamů z ARP tabulky")
        except Exception as e:
            print(f"⚠️ Nepodařilo se načíst ARP tabulku: {e}")
        
        return arp_table
    
    def find_device_by_mac(self, target_mac):
        """Najde IP adresu zařízení podle MAC adresy"""
        print(f"🔍 Hledám zařízení s MAC {target_mac}")
        
        # 1. Nejdříve zkusí ARP tabulku
        arp_table = self.get_arp_table()
        target_mac_clean = target_mac.lower().replace('-', ':')
        
        if target_mac_clean in arp_table:
            ip = arp_table[target_mac_clean]
            print(f"✅ Nalezeno v ARP tabulce: {ip}")
            return ip
        
        # 2. Pokud není v ARP, zkusí ping sweep + ARP
        print("🔍 Zařízení není v ARP tabulce, spouštím network discovery...")
        self.network_discovery()
        
        # Znovu zkusí ARP tabulku
        arp_table = self.get_arp_table()
        if target_mac_clean in arp_table:
            ip = arp_table[target_mac_clean]
            print(f"✅ Nalezeno po network discovery: {ip}")
            return ip
        
        print(f"❌ Zařízení s MAC {target_mac} nebylo nalezeno")
        return None
    
    def network_discovery(self):
        """Provede rychlé network discovery pro naplnění ARP tabulky"""
        print("🌐 Spouštím network discovery...")
        
        # Získání lokální IP a sítě
        try:
            hostname = socket.gethostname()
            local_ip = socket.gethostbyname(hostname)
            network_base = '.'.join(local_ip.split('.')[:-1])
            print(f"📍 Lokální síť: {network_base}.x")
            
            def ping_ip(ip):
                try:
                    subprocess.run(['ping', '-n', '1', '-w', '1000', ip], 
                                 capture_output=True, timeout=2)
                except:
                    pass
            
            # Paralelní ping celé podsítě
            with ThreadPoolExecutor(max_workers=100) as executor:
                futures = []
                for i in range(1, 255):
                    ip = f"{network_base}.{i}"
                    futures.append(executor.submit(ping_ip, ip))
                
                # Čeká na dokončení
                for future in futures:
                    try:
                        future.result(timeout=3)
                    except:
                        continue
            
            print("✅ Network discovery dokončen")
            
        except Exception as e:
            print(f"❌ Chyba při network discovery: {e}")
    
    def test_device_connection(self, device_id, ip, key, timeout=3):
        """Test připojení k zařízení"""
        try:
            device = tinytuya.OutletDevice(
                dev_id=device_id,
                address=ip,
                local_key=key,
                version=3.3
            )
            
            data = device.status()
            if data and isinstance(data, dict) and 'dps' in data:
                return True, device
            return False, None
        except Exception as e:
            return False, None
    
    def update_device_ip(self, device_id):
        """Najde a aktualizuje IP adresu zařízení"""
        if device_id not in self.devices:
            print(f"❌ Zařízení {device_id} není v databázi!")
            return None
        
        device_info = self.devices[device_id]
        device_name = device_info.get('name', 'Neznámé')
        device_mac = device_info.get('mac', '')
        device_key = device_info.get('key', '')
        
        print(f"\n🔍 Hledám IP pro {device_name}...")
        
        # 1. Zkusí cached IP
        if device_id in self.device_ips:
            cached_ip = self.device_ips[device_id]
            print(f"💾 Zkouším cached IP: {cached_ip}")
            success, device = self.test_device_connection(device_id, cached_ip, device_key)
            if success:
                print(f"✅ Cached IP funguje: {cached_ip}")
                return cached_ip, device
            else:
                print(f"❌ Cached IP nefunguje, hledám novou...")
        
        # 2. Hledání podle MAC adresy
        if device_mac:
            found_ip = self.find_device_by_mac(device_mac)
            if found_ip:
                print(f"🧪 Testuji IP z MAC adresy: {found_ip}")
                success, device = self.test_device_connection(device_id, found_ip, device_key)
                if success:
                    print(f"✅ IP z MAC adresy funguje: {found_ip}")
                    # Uloží do cache
                    self.device_ips[device_id] = found_ip
                    self.save_ip_cache()
                    return found_ip, device
                else:
                    print(f"❌ IP {found_ip} neodpovídá jako Tuya zařízení")
        
        # 3. Poslední možnost - full scan
        print("🔍 Spouštím full network scan...")
        found_ip = self.full_network_scan(device_id, device_key)
        if found_ip:
            print(f"✅ Nalezeno full scanem: {found_ip}")
            self.device_ips[device_id] = found_ip
            self.save_ip_cache()
            return found_ip, None
        
        print(f"❌ IP adresa pro {device_name} nebyla nalezena!")
        return None, None
    
    def full_network_scan(self, device_id, device_key):
        """Full scan sítě pro nalezení Tuya zařízení"""
        print("⏳ Skenuji síť pro Tuya zařízení...")
        
        try:
            hostname = socket.gethostname()
            local_ip = socket.gethostbyname(hostname)
            network_base = '.'.join(local_ip.split('.')[:-1])
            
            def test_ip(ip):
                success, _ = self.test_device_connection(device_id, ip, device_key, timeout=2)
                if success:
                    return ip
                return None
            
            found_ips = []
            with ThreadPoolExecutor(max_workers=50) as executor:
                futures = {}
                for i in range(1, 255):
                    ip = f"{network_base}.{i}"
                    future = executor.submit(test_ip, ip)
                    futures[future] = ip
                
                completed = 0
                for future in futures:
                    try:
                        result = future.result(timeout=3)
                        if result:
                            found_ips.append(result)
                        completed += 1
                        
                        if completed % 50 == 0:
                            print(f"⏳ Progres: {completed}/254")
                    except:
                        continue
            
            return found_ips[0] if found_ips else None
            
        except Exception as e:
            print(f"❌ Chyba při full scan: {e}")
            return None
    
    def list_devices(self):
        """Vypíše seznam zařízení s IP adresami"""
        print("\n📋 === SEZNAM ZAŘÍZENÍ ===")
        print("-" * 50)
        
        for device_id, info in self.devices.items():
            name = info.get('name', 'Neznámé')
            mac = info.get('mac', 'Neznámé')
            cached_ip = self.device_ips.get(device_id, 'Neznámá')
            
            print(f"📱 {name}")
            print(f"  🆔 ID: {device_id}")
            print(f"  📡 MAC: {mac}")
            print(f"  🌐 IP: {cached_ip}")
            print("-" * 30)
    
    def connect_to_device(self, device_id):
        """Připojí se k zařízení a vrátí připojený objekt"""
        if device_id not in self.devices:
            print(f"❌ Zařízení {device_id} není v databázi!")
            return None
        
        device_info = self.devices[device_id]
        device_name = device_info.get('name', 'Neznámé')
        device_key = device_info.get('key', '')
        
        print(f"\n🔌 Připojuji se k {device_name}...")
        
        ip, device = self.update_device_ip(device_id)
        if ip and device:
            print(f"✅ Úspěšně připojeno k {device_name} na {ip}")
            return device, ip
        elif ip:
            # Vytvoří nové připojení
            device = tinytuya.OutletDevice(
                dev_id=device_id,
                address=ip,
                local_key=device_key,
                version=3.3
            )
            print(f"✅ Úspěšně připojeno k {device_name} na {ip}")
            return device, ip
        else:
            print(f"❌ Nepodařilo se připojit k {device_name}")
            return None, None
    
    def control_device_interactive(self, device, device_name, ip):
        """Interaktivní ovládání zařízení"""
        print(f"\n🎛️  === OVLÁDÁNÍ {device_name} ===")
        
        while True:
            # Aktuální stav
            try:
                data = device.status()
                if data and 'dps' in data:
                    dps = data['dps']
                    switch_state = dps.get('1', False)
                    power = dps.get('19', 0)
                    voltage = dps.get('20', 0)
                    current = dps.get('18', 0)
                    
                    print(f"\n📊 Aktuální stav ({ip}):")
                    print(f"🔌 Spínač: {'🟢 ZAPNUTO' if switch_state else '🔴 VYPNUTO'}")
                    print(f"⚡ Výkon: {power} W")
                    print(f"🔋 Napětí: {voltage/10:.1f} V")
                    print(f"⚡ Proud: {current} mA")
                else:
                    print("❌ Nelze získat stav zařízení")
            except Exception as e:
                print(f"❌ Chyba při čtení stavu: {e}")
            
            print(f"\n🎛️  Možnosti:")
            print("1. 🟢 Zapnout")
            print("2. 🔴 Vypnout") 
            print("3. 🔄 Přepnout")
            print("4. 📊 Aktualizovat stav")
            print("5. ⚡ Detailní informace")
            print("6. 📈 Monitorovat spotřebu (30s)")
            print("0. ⬅️  Zpět do menu")
            
            choice = input("\nVaše volba: ").strip()
            
            if choice == "0":
                break
            elif choice == "1":
                self.device_command(device, "zapnout", {'1': True})
            elif choice == "2":
                self.device_command(device, "vypnout", {'1': False})
            elif choice == "3":
                self.toggle_device(device)
            elif choice == "4":
                print("⏳ Aktualizuji...")
                continue
            elif choice == "5":
                self.show_device_details(device)
            elif choice == "6":
                self.monitor_device_power(device, 30, 3)
            else:
                print("❌ Neplatná volba!")
    
    def device_command(self, device, action_name, command):
        """Pošle příkaz zařízení"""
        try:
            print(f"⏳ {action_name.capitalize()}...")
            result = device.set_multiple_values(command)
            if result:
                print(f"✅ {action_name.capitalize()} úspěšné!")
            else:
                print(f"❌ Chyba při {action_name}!")
        except Exception as e:
            print(f"❌ Chyba při {action_name}: {e}")
    
    def toggle_device(self, device):
        """Přepne stav zařízení"""
        try:
            data = device.status()
            if data and 'dps' in data:
                current_state = data['dps'].get('1', False)
                new_state = not current_state
                action = "zapínám" if new_state else "vypínám"
                print(f"⏳ Přepínám - {action}...")
                
                result = device.set_multiple_values({'1': new_state})
                if result:
                    print(f"✅ Přepnuto na {'ZAPNUTO' if new_state else 'VYPNUTO'}!")
                else:
                    print("❌ Chyba při přepínání!")
        except Exception as e:
            print(f"❌ Chyba při přepínání: {e}")
    
    def show_device_details(self, device):
        """Zobrazí detailní informace o zařízení"""
        try:
            data = device.status()
            if data and 'dps' in data:
                print(f"\n⚡ === DETAILNÍ INFORMACE ===")
                print(f"🕐 {datetime.now().strftime('%H:%M:%S')}")
                print("-" * 40)
                
                dps = data['dps']
                for key, value in sorted(dps.items()):
                    if key == '1':
                        print(f"🔌 Hlavní spínač (DPS 1): {'ZAP' if value else 'VYP'}")
                    elif key == '18':
                        print(f"⚡ Proud (DPS 18): {value} mA ({value/1000:.3f} A)")
                    elif key == '19':
                        print(f"🔋 Výkon (DPS 19): {value} W")
                    elif key == '20':
                        print(f"⚡ Napětí (DPS 20): {value/10:.1f} V")
                    elif key == '38':
                        print(f"📝 Status text (DPS 38): {value}")
                    else:
                        print(f"📊 DPS {key}: {value}")
                        
                print("-" * 40)
        except Exception as e:
            print(f"❌ Chyba při získávání detailů: {e}")
    
    def monitor_device_power(self, device, duration=30, interval=3):
        """Monitoruje spotřebu zařízení"""
        print(f"\n📈 === MONITORING SPOTŘEBY ===")
        print(f"⏳ Doba: {duration}s, interval: {interval}s")
        print("-" * 40)
        
        start_time = time.time()
        measurements = []
        
        try:
            while time.time() - start_time < duration:
                data = device.status()
                if data and 'dps' in data:
                    dps = data['dps']
                    timestamp = datetime.now().strftime('%H:%M:%S')
                    power = dps.get('19', 0)
                    current = dps.get('18', 0)
                    voltage = dps.get('20', 0)
                    switch = dps.get('1', False)
                    
                    measurements.append({
                        'time': timestamp,
                        'power': power,
                        'current': current,
                        'voltage': voltage,
                        'switch': switch
                    })
                    
                    print(f"{timestamp} | {'🟢' if switch else '🔴'} | {power:3d}W | {current:4d}mA | {voltage/10:5.1f}V")
                
                time.sleep(interval)
                
        except KeyboardInterrupt:
            print("\n⏸️  Monitoring přerušen")
        
        # Statistiky
        if measurements:
            powers = [m['power'] for m in measurements if m['switch']]
            if powers:
                avg_power = sum(powers) / len(powers)
                max_power = max(powers)
                min_power = min(powers)
                print(f"\n📊 Statistiky:")
                print(f"  📈 Průměrný výkon: {avg_power:.1f}W")
                print(f"  ⬆️  Maximální výkon: {max_power}W")
                print(f"  ⬇️  Minimální výkon: {min_power}W")

def main():
    """Hlavní funkce aplikace"""
    print("🏠 === LEDVANCE Univerzální Manager ===")
    print("=" * 50)
    
    manager = LEDVANCEUniversalManager()
    
    if not manager.devices:
        print("❌ Žádná zařízení nejsou k dispozici!")
        return
    
    while True:
        print(f"\n🎛️  === HLAVNÍ MENU ===")
        print("1. 📋 Seznam zařízení")
        print("2. 🔍 Najít/aktualizovat IP adresy")
        print("3. 🔌 Připojit a ovládat zařízení")
        print("4. 📡 Obnovit ARP tabulku")
        print("5. 💾 Zobrazit IP cache")
        print("6. 🗑️  Vyčistit IP cache")
        print("0. ❌ Ukončit")
        
        choice = input(f"\nVyberte možnost (0-6): ").strip()
        
        if choice == "0":
            print("👋 Ukončuji aplikaci...")
            break
        elif choice == "1":
            manager.list_devices()
        elif choice == "2":
            print(f"\n🔍 === HLEDÁNÍ IP ADRES ===")
            for device_id in manager.devices:
                ip, _ = manager.update_device_ip(device_id)
                if ip:
                    print(f"✅ {manager.devices[device_id]['name']}: {ip}")
                else:
                    print(f"❌ {manager.devices[device_id]['name']}: nenalezeno")
        elif choice == "3":
            print(f"\n🔌 === VÝBĚR ZAŘÍZENÍ ===")
            device_list = list(manager.devices.items())
            for i, (device_id, info) in enumerate(device_list, 1):
                name = info.get('name', 'Neznámé')
                ip = manager.device_ips.get(device_id, 'Neznámá')
                print(f"{i}. {name} ({ip})")
            
            try:
                device_choice = int(input(f"\nVyberte zařízení (1-{len(device_list)}): ")) - 1
                if 0 <= device_choice < len(device_list):
                    device_id, _ = device_list[device_choice]
                    device, ip = manager.connect_to_device(device_id)
                    if device:
                        device_name = manager.devices[device_id]['name']
                        manager.control_device_interactive(device, device_name, ip)
                else:
                    print("❌ Neplatná volba!")
            except ValueError:
                print("❌ Zadejte číslo!")
        elif choice == "4":
            print("📡 Obnovuji ARP tabulku...")
            manager.network_discovery()
            arp = manager.get_arp_table()
            print(f"✅ ARP tabulka obsahuje {len(arp)} záznamů")
        elif choice == "5":
            print(f"\n💾 === IP CACHE ===")
            if manager.device_ips:
                for device_id, ip in manager.device_ips.items():
                    device_name = manager.devices.get(device_id, {}).get('name', 'Neznámé')
                    print(f"  📱 {device_name}: {ip}")
            else:
                print("  📭 Cache je prázdný")
        elif choice == "6":
            confirm = input("❓ Opravdu chcete vyčistit IP cache? (ano/ne): ")
            if confirm.lower() == 'ano':
                manager.device_ips = {}
                manager.save_ip_cache()
                print("✅ IP cache vyčištěn")
        else:
            print("❌ Neplatná volba!")

if __name__ == "__main__":
    main()
