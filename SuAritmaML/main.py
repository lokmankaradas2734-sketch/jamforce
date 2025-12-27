import socket
import json
import time
import threading
from water_tank import WaterTank

from ml_controller import MLController
from water_source import WaterSource

# --- YAPILANDIRMA ---
UNIT_ID = "ARAC-1"          # Bu aracın ismi
BROADCAST_IP = '255.255.255.255' # Tüm ağa yayın yap
PORT = 5000                 # İletişim portu
SENSOR_PORT = 'COM3'        # Arduino portu

import os

class AutonomousVehicle:
    def __init__(self):
        # ... (Diğer kodlar)
        print(f"[{UNIT_ID}] Sistem Başlatılıyor (Sürücü Destek Modu)...")
        
        # 1. Donanım ve Yapay Zeka
        # 1. Donanım ve Yapay Zeka
        self.tank = WaterTank(UNIT_ID)
        
        # SENSOR BAGLANTISI ZORUNLU KILINIYOR
        print(f"[{UNIT_ID}] Donanim araniyor ({SENSOR_PORT})...")
        while not self.tank.connect_sensor(SENSOR_PORT):
            print(f"[{UNIT_ID}] [WAIT] Sensor bekleniyor... (Lutfen Cihazi Baglayin)")
            time.sleep(5)
            
        print(f"[{UNIT_ID}] [OK] Donanim Hazir. Devriye baslatiliyor.")
        
        self.ml = MLController()
        self.ml.train() # Modelleri hazırla
        
        # 2. Sürü Hafızası (Diğer araçlardan gelen veriler)
        self.swarm_map = {} 
        # Format: {'ARAC-2': {'eff': 85.0, 'ts': 123456...}, ...}

        # 3. Ağ Bağlantısı (UDP)
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        self.sock.bind(('', PORT))
        self.sock.setblocking(False) # Bloklamayan mod
        
        print(f"[{UNIT_ID}] Hazır. Sürücü Ekibi bilgilendirilecek.")

    def clear_screen(self):
        """Konsol ekranını temizler (Dashboard efekti için)."""
        os.system('cls' if os.name == 'nt' else 'clear')

    def print_dashboard(self, msg):
        """Konsola profesyonel bir gösterge paneli çizer."""
        self.clear_screen()
        
        # Renk Kodları (Terminalde çalışması için basic semboller)
        status_icon = "[OK]" if msg['status'] == "TRANSFER" else "[WAIT]"
        pump_icon = "ON [v]" if msg['pump_active'] else "OFF [x]"
        
        print("\n" + "="*50)
        print(f"   [ROBOT] SU ARITMA ROBOTU KONTROL MERKEZİ - {msg['id']}")
        print("="*50)
        
        print(f"\n[SENSOR] SENSÖR DURUMU")
        print(f"   ----------------------------------------")
        print(f"   - Bulanıklık : {msg['turbidity']:.1f} NTU")
        print(f"   - pH Değeri  : {msg['ph']:.1f}")
        print(f"   - Verimlilik : %{msg['eff']:.1f}")
        
        print(f"\n[TANK] DEPO VE DONANIM")
        print(f"   ----------------------------------------")
        print(f"   - Doluluk    : %{msg['level_pct']:.1f}")
        print(f"   - Motor      : {pump_icon}")
        print(f"   - Durum      : {status_icon} {msg['status']}")
        
        print(f"\n[VALVE] VALF KONTROLÜ")
        print(f"   ----------------------------------------")
        print(f"   1. Test Tahliye : {'AÇIK [!]' if msg['valve_test_active'] else 'KAPALI [ ]'}")
        print(f"   2. Transfer     : {'AÇIK [v]' if msg['valve_transfer_active'] else 'KAPALI [ ]'}")
        print(f"   3. Tortu Atma   : {'AÇIK [!]' if msg['valve_sediment_active'] else 'KAPALI [ ]'}")
        
        print("\n" + "="*50)
        print(f"[TIME] Son Güncelleme: {time.ctime(msg['timestamp'])}")
        print("="*50 + "\n")

    def broadcast_status(self, quality, efficiency):
        """Kendi durumunu ağdaki herkese (ve Kullanıcı Arayüzüne) haykır."""
        
        # Tanktan detaylı donanım durumunu çek
        # get_state artık 3 değer dönüyor: level, motor, status_dict
        level_pct, motor_status, hw_status = self.tank.get_state()
        
        # Detaylı Veri Paketi
        msg = {
            "id": UNIT_ID,
            "timestamp": time.time(),
            
            # 1. Sensör Verileri
            "turbidity": quality['turbidity'],
            "ph": quality['ph'],
            "eff": efficiency,
            "level_pct": level_pct, # Depo Doluluğu
            
            # 2. Donanım Durumları (Arayüzde led yakmak için)
            "pump_active": hw_status['pump'],
            "valve_test_active": hw_status['valve_test_flush'],
            "valve_transfer_active": hw_status['valve_transfer'],
            "valve_sediment_active": hw_status['valve_main_flush'],
            
            # 3. Yorumlanmış Veri
            "status": "TRANSFER" if hw_status['pump'] else "IDLE", # Basit durum
            "mode": "AUTO"
        }
        
        try:
            self.sock.sendto(json.dumps(msg).encode('utf-8'), (BROADCAST_IP, PORT))
            # EKRANA DA YAZ (YENİ)
            self.print_dashboard(msg) 
        except Exception as e:
            print(f"Yayın Hatası: {e}")

    def listen_swarm(self):
        """Ağı dinle ve diğer araçların raporlarını kaydet."""
        try:
            while True:
                data, addr = self.sock.recvfrom(1024)
                msg = json.loads(data.decode('utf-8'))
                
                sender_id = msg['id']
                if sender_id != UNIT_ID: # Kendi sesimizi yoksay
                    self.swarm_map[sender_id] = {
                        "eff": msg['eff'],
                        "last_seen": time.time()
                    }
        except BlockingIOError:
            pass # Veri yoksa devam et
        except Exception as e:
            print(f"Dinleme Hatası: {e}")

    def run(self):
        print("--- DEVRİYE BAŞLADI ---")
        try:
            while True:
                # A. KONTROL DÖNGÜSÜ (STATE MACHINE)
                # -----------------------------------------------
                
                # ADIM 1: NUMUNE AL (ÖN TEST)
                # Önce 1 litrelik test havuzuna su çekiyoruz
                self.tank.take_sample(duration_sec=3)
                
                # ADIM 2: ANALİZ ET (TEST HAVUZU ve ANA DEPO)
                all_sensors = self.tank.measure_quality()
                
                # Veri yoksa varsayılan boş döndür
                if not all_sensors:
                    test_pool = {'turbidity': 0, 'ph': 0}
                    main_tank = {'turbidity': 0, 'ph': 0}
                else:
                    test_pool = all_sensors['test_pool']
                    main_tank = all_sensors['main_tank']
                
                # Karar Test Havuzuna Göre Verilir
                is_treatable, reason = self.ml.is_treatable(test_pool['turbidity'], test_pool['ph'])
                my_efficiency = self.ml.predict_efficiency(test_pool['turbidity'], test_pool['ph'])
                
                # SÜRÜ MANTIĞI ENTEGRASYONU:

                # Eğer test havuzundaki su "Arıtılamaz" ise, verimlilik puanını 0 yap.
                # Böylece diğer araçlar buraya gelmez.
                if not is_treatable:
                    my_efficiency = 0.0
                    print(f"[SURU] SÜRÜ UYARISI: Bu kaynak arıtılamaz ({reason}). Verimlilik 0 olarak yayınlanacak.")
                
                # ADIM 3: KARAR VE EYLEM
                
                # print("\n" + "="*40)
                # print(f"🔬 NUMUNE ANALİZİ: Bulanıklık {test_pool['turbidity']:.1f} | pH {test_pool['ph']:.1f}")

                
                if is_treatable:
                    print(f"[OK] SONUÇ: SU ARITILABİLİR! ({reason})")
                    print("[START] ANA DEPOYA TRANSFER BAŞLIYOR...")
                    
                    
                    # Depoyu Doldur (TRANSFER MODU - Canlı İzleme)
                    # Artık "Körü körüne 10 saniye bas" yok.
                    # Pompa çalışırken sensörler sürekli takip edilir.
                    
                    self.tank.start_transfer()
                    transfer_start_time = time.time()
                    transfer_duration = 10 # Maksimum 10 saniye dolaşım
                    
                    print("[INFO] SÜREKLİ İZLEME MODU AKTİF: Su aktarılırken kalite kontrol ediliyor...")
                    
                    while (time.time() - transfer_start_time) < transfer_duration:
                        # 1. Anlık Veriyi Oku
                        current_data = self.tank.measure_quality()
                        if current_data:
                           live_pool = current_data['test_pool']
                           live_eff = self.ml.predict_efficiency(live_pool['turbidity'], live_pool['ph'])
                           
                           # 2. Kalite Bozuldu mu?
                           treatable_now, reason_now = self.ml.is_treatable(live_pool['turbidity'], live_pool['ph'])
                           
                           if not treatable_now:
                               print(f"\n[ALARM] ACİL DURUM: Transfer sırasında kirli su tespit edildi! ({reason_now})")
                               self.tank.stop_transfer() # Hemen dur
                               print("🛑 Pompa ve Valf Kapatıldı.")
                               break # Döngüden çık (Flush'a gidecek veya sonraki tura)

                           # 3. Depo Doldu mu? (YENİ)
                           if self.tank.is_full():
                               print("\n[INFO] BİLGİ: Ana Depo Tamamen Doldu (%100).")
                               self.tank.stop_transfer()
                               print("[STOP] Pompa, Valf ve UV Işını Kapatıldı.")
                               break # Döngüden çık

                        time.sleep(1) # Sensör okuma hızıyla senkronize
                        
                    self.tank.stop_transfer() # Süre bitince veya döngü bitince kapat
                    print("[OK] Transfer periyodu tamamlandı.")
   

                    
                    # İçilebilir mi kontrolü (Opsiyonel Bilgi)
                    if self.ml.is_water_potable(test_pool['turbidity'], test_pool['ph']):

                         print("[INFO] Harika! Bu su içilebilir kalitede.")
                         
                else:
                    print(f"[FAIL] SONUÇ: ARITIMA UYGUN DEĞİL! ({reason})")
                    print("[WARN] KİMYASAL/ZARARLI İÇERİK TESPİT EDİLDİ.")
                    print("[FLUSH] TEST HAVUZU TAHLİYE EDİLİYOR...")
                    
                    # Depoya su alma, Kirli suyu at (Valfi Aç)
                    self.tank.flush_test_sample(duration_sec=4)

                # F. ANA DEPO BAKIM (OTOMATİK)
                # Eğer ana depo içinde tortu birikmişse (Sensör > 100 NTU) temizle
                if main_tank['turbidity'] > 100:
                   print(f"[WARN] ANA DEPO KİRLİ! (Bulanıklık: {main_tank['turbidity']}) Temizlik Başlıyor...")
                   self.tank.flush_main_tank(duration_sec=5)



                # B. Durumu Yayınla & Sürüyle Konuş
                # Dashboard burada güncellenir
                self.broadcast_status(test_pool, my_efficiency)
                self.listen_swarm()

                
                # print("="*40) <-- Artık Dashboard var.
                time.sleep(5) # Döngü hızı

                
        except KeyboardInterrupt:
            print("Sistem Kapatılıyor.")

if __name__ == "__main__":
    vehicle = AutonomousVehicle()
    vehicle.run()
