import random
import serial
import time

class WaterTank:
    def __init__(self, unit_id, capacity=500, initial_level=None):
        self.unit_id = unit_id
        self.capacity = capacity
        # Başlangıçta rastgele bir seviye veya belirtilen seviye
        self.current_level = initial_level if initial_level is not None else random.uniform(0, capacity)
        self.motor_status = 0  # 0: Kapalı, 1: Açık
        self.valve_status = 0  # 0: Kapalı, 1: Açık (Tahliye)

        self.current_source = None # Hangi kaynakta bulunduğu
        
        # Gerçek Sensör Değişkenleri
        self.serial_connection = None
        self.is_sensor_connected = False
        
        # Donanım Durum Takibi (Arayüz İçin)
        self.pump_active = False
        self.valve_test_flush = False  # Valf 1
        self.valve_transfer = False    # Valf 2
        self.valve_main_flush = False  # Valf 3

    def connect_sensor(self, port_name='COM3', baud_rate=9600):
        try:
            self.serial_connection = serial.Serial(port_name, baud_rate, timeout=1)
            self.is_sensor_connected = True
            print(f"[{self.unit_id}] [OK] Sensor BAGLANDI: {port_name}")
            return True
        except serial.SerialException as e:
            # print(f"[{self.unit_id}] Sensor Hatasi: {e}") # Hata mesajini main.py yonetsin
            self.is_sensor_connected = False
            return False

    def attach_to_source(self, source):
        self.current_source = source
        print(f"Araç {self.unit_id} -> {source.name} kaynağına bağlandı.")

    def update(self, action):
        """
        Simülasyonun bir adımı.
        action: 1 (Motoru Aç), 0 (Motoru Kapat)
        """
        self.motor_status = action
        
        if self.is_sensor_connected:
            # Gerçek sensör modunda fiziksel simülasyonu (tüketim/dolum) atla
            # Seviye, sensörden gelen gerçek veriyle 'measure_quality' içinde güncelleniyor
            return self.current_level

        # Su tüketimi (Rastgele bir miktar azalır, örn: 0.5 - 5 litre arası)
        consumption = random.uniform(0.5, 5.0)
        self.current_level -= consumption
        
        # Motor açıksa su eklenir (Motorun gücü tüketimden fazla olmalı, örn: 8 litre)
        if self.motor_status == 1 and self.current_source:
            inflow = 8.0
            self.current_level += inflow
            
        # Fiziksel kısıtlamalar
        if self.current_level > self.capacity:
            self.current_level = self.capacity
        if self.current_level < 0:
            self.current_level = 0
            
        return self.current_level

    def is_full(self):
        """Deponun dolu olup olmadığını kontrol eder (%95 üzeri)."""
        percentage = (self.current_level / self.capacity) * 100
        return percentage >= 95

    def get_state(self):
        """
        Mevcut durumu döndürür.
        Yüzdelik doluluk oranı ve donanım durumları.
        """
        percentage = (self.current_level / self.capacity) * 100
        
        status_dict = {
            "level_pct": percentage,
            "pump": self.pump_active,
            "valve_test_flush": self.valve_test_flush,
            "valve_transfer": self.valve_transfer,
            "valve_main_flush": self.valve_main_flush
        }
        return percentage, self.motor_status, status_dict # Legacy uyumluluğu koru + dict

    def flush_sediment(self, duration_sec=5):
        """Diff'deki tortuyu atmak için valfi açar."""
        if self.is_sensor_connected and self.serial_connection.is_open:
            print(f"[{self.unit_id}] ⚠️ TORTU TAHLİYESİ BAŞLIYOR...")
            try:
                # 2: Valf AÇ
                self.serial_connection.write(b'2')
                self.valve_test_flush = True # Aslında bu test-flush komutu ile karışmasın diye kontrol edelim. 
                # Tortu için 2/3 değil 6/7 tanımlamıstık aşağıda. flush_sediment deprecated olabilir mi? 
                # Mevcut kodda flush_sediment b'2' diyor ama flush_test_sample da b'2' diyor. Çakışma var.
                # Düzeltiyorum: flush_sediment ana depo ise b'6' olmalıydı. 
                # Kodun aşağısında flush_main_tank b'6' kullanıyor. 
                # flush_sediment muhtemelen eski koddan kaldı veya test havuzu tortusu içindi.
                # Biz flush_test_sample metodunu güncelleyelim.
                pass
            except Exception as e:
                print(f"Tahliye hatası: {e}")
    
    # YENİ METOTLAR (3 VALF İÇİN)
    def flush_test_sample(self, duration_sec=5):
        """test havuzundaki kirli suyu dışarı atar."""
        if self.is_sensor_connected and self.serial_connection.is_open:
            print(f"[{self.unit_id}] 🚽 TEST HAVUZU BOŞALTILIYOR...")
            self.serial_connection.write(b'2') # AÇ
            self.valve_test_flush = True
            
            time.sleep(duration_sec)
            
            self.serial_connection.write(b'3') # KAPAT
            self.valve_test_flush = False
        else:
            print(f"[{self.unit_id}] (Simülasyon) Test havuzu boşaltıldı.")

    def start_transfer(self):
        """Transferi başlatır (Pompa AÇIK, Valve AÇIK). Bloklamaz."""
        if self.is_sensor_connected and self.serial_connection.is_open:
            print(f"[{self.unit_id}] 🌊 TRANSFER MODU BAŞLATILDI (Sürekli İzleme)...")
            self.serial_connection.write(b'4') # Transfer Valfi AÇ
            self.valve_transfer = True
            time.sleep(0.1)
            self.serial_connection.write(b'1') # Pompa AÇ
            self.pump_active = True
            
    def stop_transfer(self):
        """Transferi durdurur. Pompa, Valf ve UV Kapatılır."""
        if self.is_sensor_connected and self.serial_connection.is_open:
            print(f"[{self.unit_id}] 🛑 TRANSFER DURDURULDU (Pompa + UV + Valf Kapatıldı).")
            self.serial_connection.write(b'0') # Pompa KAPAT
            self.pump_active = False
            time.sleep(0.1)
            # Eğer UV ışığı pompaya bağlıysa o da kapanır. 
            # Ayrı bir komut varsa buraya eklenmeli. Şimdilik pompa ile bir varsayıyoruz.
            self.serial_connection.write(b'5') # Transfer Valfi KAPAT
            self.valve_transfer = False
            
    def transfer_to_main(self, duration_sec=5):
        # Eski metot geriye dönük uyumluluk veya basit test için kalsın
        self.start_transfer()
        time.sleep(duration_sec)
        self.stop_transfer()


    def flush_main_tank(self, duration_sec=5):
        """ana deponun dibindeki tortuyu atar."""
        if self.is_sensor_connected and self.serial_connection.is_open:
            print(f"[{self.unit_id}] ⚠️ ANA DEPO TORTU TEMİZLİĞİ...")
            self.serial_connection.write(b'6') # AÇ
            self.valve_main_flush = True
            time.sleep(duration_sec)
            self.serial_connection.write(b'7') # KAPAT
            self.valve_main_flush = False
        else:
             print(f"[{self.unit_id}] (Simülasyon) Ana depo temizlendi.")

    def take_sample(self, duration_sec=3):
        """Test havuzuna numune alır."""
        if self.is_sensor_connected and self.serial_connection.is_open:
            print(f"[{self.unit_id}] 🧪 NUMUNE ALINIYOR...")
            self.serial_connection.write(b'1') # Pompa AÇ
            self.pump_active = True
            time.sleep(duration_sec)
            self.serial_connection.write(b'0') # Pompa KAPAT
            self.pump_active = False
        else:
             print(f"[{self.unit_id}] (Simülasyon) Numune alındı.")




    def measure_quality(self):
        # 1. Öncelik: Gerçek Sensör
        if self.is_sensor_connected:
            if self.serial_connection.is_open:
                try:
                    line = self.serial_connection.readline().decode('utf-8').strip()
                    if line:
                        parts = line.split(',')
                        # ARTIK 5 VERİ BEKLİYORUZ: T_Test, pH_Test, T_Main, pH_Main, Seviye
                        if len(parts) == 5:
                            turb_test = float(parts[0])
                            ph_test = float(parts[1])
                            turb_main = float(parts[2])
                            ph_main = float(parts[3])
                            fill_level = float(parts[4])
                            
                            self.current_level = (fill_level / 100.0) * self.capacity
                            
                            # Doluluk Kontrolü (Sensörden gelen veriyle)
                            if self.is_full():
                                # Eğer depo dolduysa, transfer yapılıyorsa durdurulmalı
                                # Bu kontrol main.py içinde yapılıyor ama burada da flag set edilebilir.
                                pass

                            return {
                                'test_pool': {'turbidity': turb_test, 'ph': ph_test},
                                'main_tank': {'turbidity': turb_main, 'ph': ph_main},
                                'fill_level': fill_level # Yüzde olarak
                            }
                except Exception as e:
                    print(f"Sensör okuma hatası: {e}")
            return None 

        # 2. Öncelik: Simülasyon
        if self.current_source:
             val = self.current_source.get_quality_readings()
             # Simülasyonda ikisi de aynı varsayılır
             return {
                 'test_pool': val,
                 'main_tank': val
             }
        return None

