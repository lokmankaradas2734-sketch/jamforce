
import time
import random
from water_tank import WaterTank
from ml_controller import MLController
from water_source import WaterSource
from swarm_manager import SwarmManager

# --- SİSTEM AYARLARI ---
USE_REAL_SENSORS = True   # True: Gerçek sensör verisi kullan, False: Simülasyon
SENSOR_PORT = 'COM3'      # Sensörün bağlı olduğu port (Aygıt Yöneticisinden kontrol edin)


def main():
    print("--- DOĞAL AFET SU GÜVENLİĞİ SİMÜLASYONU BAŞLATILIYOR ---")
    print("Modüller yükleniyor: Sürü Zekası, Kalite Analizi, ML Kontrolcü...")
    
    # 1. ML Modellerini Hazırla
    controller = MLController()
    controller.train()

    # 2. Su Kaynaklarını Oluştur (Bulanıklık, pH)
    sources = [
        WaterSource(source_id=1, name="Dere Kenarı", base_turbidity=30, base_ph=7.2),
        WaterSource(source_id=2, name="Yeraltı Kuyusu", base_turbidity=10, base_ph=7.8), # Şimdilik en temizi bu
        WaterSource(source_id=3, name="Şehir Şebekesi (Hasarlı)", base_turbidity=50, base_ph=6.5)
    ]
    
    # 3. Sürü Yöneticisini Başlat
    swarm = SwarmManager(sources, controller)

    # 4. Araçları (Tankları) Başlat
    units = []
    for i in range(3):
        unit = WaterTank(unit_id=f"ARAC-{i+1}", capacity=500)
        # Başlangıçta rastgele dağıt
        start_source = random.choice(sources)
        unit.attach_to_source(start_source)
        unit.attach_to_source(start_source)
        units.append(unit)

    # Gerçek Sensör Bağlantısı (Sadece ilk araca bağlar)
    if USE_REAL_SENSORS and len(units) > 0:
        print(f"\n> Sensör bağlantısı deneniyor ({SENSOR_PORT})...")
        success = units[0].connect_sensor(SENSOR_PORT)
        if success:
            print(f"> {units[0].unit_id} sensöre bağlandı. Gerçek veri okunacak.")
        else:
            print("> Sensör bulunamadı! Simülasyon moduna geçiliyor.")

    print("\n--- SİMÜLASYON BAŞLIYOR ---")
    print("Senaryo: Kaynaklardaki kirlilik değiştikçe araçlar otomatik yönlendirilecek.")
    time.sleep(2)

    try:
        step = 0
        while True:
            print(f"\n>> ADIM {step}")
            
            # Kaynak koşullarını güncelle (Doğal değişim)
            for s in sources:
                s.update_conditions()
                
            # Araç Döngüsü
            for unit in units:
                # A. Kaliteyi Ölç ve Buluta Raporla
                quality = unit.measure_quality()
                eff_score = swarm.report_status(unit.unit_id, unit.current_source.source_id, quality)
                
                print(f"[{unit.unit_id}] @ {unit.current_source.name} | Kalite: T:{quality['turbidity']:.1f} pH:{quality['ph']:.1f} -> Verim: %{eff_score:.1f}")
                
                # İÇİLEBİLİRLİK KONTROLÜ
                if controller.is_water_potable(quality['turbidity'], quality['ph']):
                    print(f"✅✅✅ DİKKAT: {unit.unit_id} İÇİNDEKİ SU İÇİLEBİLİR SEVİYEDE! ✅✅✅")
                
                # B. Buluttan Emir Bekle
                better_source_id = swarm.recommend_best_source(unit.current_source.source_id)
                
                if better_source_id:
                    new_source = next(s for s in sources if s.source_id == better_source_id)
                    print(f"!!! YÖNLENDİRME !!! {unit.unit_id} -> {new_source.name} (Daha Verimli)")
                    unit.attach_to_source(new_source)
                
                # C. Standart Dolum İşlemi (Pompa Kontrolü)
                level_pct, motor_status = unit.get_state()
                action = controller.predict_pump_action(level_pct, motor_status)
                unit.update(action)
                
            # Simülasyonu yavaşlat
            time.sleep(2) # Okunabilir olması için yavaş
            step += 1
            
            if step == 20: 
                print("\n... Simülasyon 20 adım sonra tamamlandı ...")
                break
                
    except KeyboardInterrupt:
        print("\nSimülasyon durduruldu.")

if __name__ == "__main__":
    main()
