import socket
import json
import time
from water_tank import WaterTank

# --- VEHICLE CONFIGURATION ---
UNIT_ID = "ARAC-1"       # Unique ID of this vehicle
SERVER_IP = '127.0.0.1'  # IP of the computer running swarm_server.py
SERVER_PORT = 65432      # Connection port
SENSOR_PORT = 'COM3'     # Arduino serial port

def main():
    print(f"--- {UNIT_ID} BAŞLATILIYOR ---")
    
    # 1. Initialize Vehicle Hardware
    tank = WaterTank(UNIT_ID, capacity=500)
    
    # Try connecting to physical sensors
    print(f"> Sensör bağlantısı deneniyor ({SENSOR_PORT})...")
    if tank.connect_sensor(SENSOR_PORT):
        print(f"> ✅ Sensör Bağlandı: {SENSOR_PORT}")
    else:
        print(f"> ⚠️ Sensör Yok! Simülasyon (Rastgele) modunda çalışacak.")
        # If no sensor, we need a virtual source to produce data
        # In a real deployed node, this loop might check GPS instead
        from water_source import WaterSource
        dummy_source = WaterSource(1, "Bilinmeyen Konum", base_turbidity=30, base_ph=7.0)
        tank.attach_to_source(dummy_source)

    # 2. Connect to Swarm Cloud (Server)
    client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        print(f"> Sunucuya bağlanılıyor ({SERVER_IP}:{SERVER_PORT})...")
        client.connect((SERVER_IP, SERVER_PORT))
        print(f"> ✅ Sunucuya Bağlandı!")
    except Exception as e:
        print(f"> ❌ HATA: Sunucuya bağlanılamadı. ({e})")
        print("\nÖnce 'swarm_server.py' dosyasını çalıştırdığınızdan emin olun.")
        return

    # 3. Main Loop
    try:
        while True:
            # A. Read Sensors
            # measure_quality will handle both Serial and Virtual logic
            quality = tank.measure_quality() 
            level_pct, motor_status = tank.get_state()
            
            if quality is None:
                # Should not happen if fallback is robust, but just in case
                quality = {'turbidity': 0, 'ph': 0}

            # B. Prepare Data Packet
            payload = {
                "unit_id": UNIT_ID,
                "source_id": 1, # In real world: GPS location ID
                "quality": quality,
                "level": level_pct,
                "motor": motor_status
            }
            
            # C. Send to Server
            msg = json.dumps(payload)
            msg_len = str(len(msg)).encode('utf-8')
            msg_len += b' ' * (64 - len(msg_len)) # Pad to 64 bytes
            
            client.send(msg_len)
            client.send(msg.encode('utf-8'))
            
            # D. Receive Command from Server
            header = client.recv(64).decode('utf-8')
            if not header: break
            
            resp_len = int(header)
            resp_json = client.recv(resp_len).decode('utf-8')
            response = json.loads(resp_json)
            
            # E. Execute Command & Visualization
            cmd = response.get("command")
            is_potable = response.get("is_potable")
            eff = response.get("efficiency_score")
            msg = response.get("server_message")
            
            print(f"\n--- RAPOR GÖNDERİLDİ ---")
            print(f"Sensör: Bulanıklık {quality['turbidity']:.1f} | pH {quality['ph']:.1f}")
            print(f"Sunucu: Verim %{eff:.1f} | Mesaj: {msg}")
            
            if is_potable:
                 print(f"✅✅✅ SU İÇİLEBİLİR! ✅✅✅")
                 
            if cmd == "MOVE":
                target = response.get("target_source_id")
                print(f"⚠️ YENİ EMİR: {target} numaralı kaynağa HAREKET ET!")
                # Physical motor logic to move robot goes here
            else:
                print(f"Durum: Mevcut konumda kal.")

            print("-" * 30)
            time.sleep(2) # Send data every 2 seconds
            
    except KeyboardInterrupt:
        print("Durduruluyor...")
    except Exception as e:
        print(f"Beklenmeyen Hata: {e}")
    finally:
        client.close()

if __name__ == "__main__":
    main()
