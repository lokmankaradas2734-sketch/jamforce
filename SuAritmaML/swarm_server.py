import socket
import threading
import json
import time
from swarm_manager import SwarmManager
from ml_controller import MLController

# SERVER CONFIGURATION
HOST = '0.0.0.0'  # Listen on all available interfaces
PORT = 65432      # Port to listen on (Must match vehicle_node.py)

class SwarmServer:
    def __init__(self):
        print("[INIT] Initializing Swarm Intelligence Server...")
        self.controller = MLController()
        self.controller.train() # Pre-train models with initial data
        
        # Defining "Known" Sources (In a real scenario, this could be dynamic or GPS based)
        self.sources = [
            {"source_id": 1, "name": "Dere Kenarı"},
            {"source_id": 2, "name": "Yeraltı Kuyusu"},
            {"source_id": 3, "name": "Şehir Şebekesi"}
        ]
        
        # Initialize Manager with dictionary sources
        self.swarm = SwarmManager(self.sources, self.controller)
        print("[INIT] AI Models & Swarm Manager Ready.")
        
    def handle_client(self, conn, addr):
        print(f"[NEW CONNECTION] {addr} connected.")
        connected = True
        while connected:
            try:
                # Read message length header (fixed 64 bytes)
                msg_length = conn.recv(64).decode('utf-8')
                if not msg_length:
                    break
                msg_length = int(msg_length)
                
                # Read actual message
                msg = conn.recv(msg_length).decode('utf-8')
                data = json.loads(msg)
                
                # Process the vehicle data
                response = self.process_vehicle_data(data)
                
                # Send response back
                resp_json = json.dumps(response)
                resp_len = str(len(resp_json)).encode('utf-8')
                # Pad header to 64 bytes
                resp_len += b' ' * (64 - len(resp_len))
                
                conn.send(resp_len)
                conn.send(resp_json.encode('utf-8'))
                
            except Exception as e:
                print(f"[ERROR] Connection lost with {addr}: {e}")
                connected = False
        
        conn.close()
        print(f"[DISCONNECTED] {addr} disconnected.")

    def process_vehicle_data(self, data):
        """
        Processes data received from a vehicle and determines the next command.
        """
        unit_id = data.get("unit_id")
        source_id = data.get("source_id", 1) # Default to 1 if unknown
        quality = data.get("quality")
        
        if not quality:
            return {"command": "ERROR", "message": "No quality data provided"}

        # 1. Report Status to Swarm
        eff_score = self.swarm.report_status(unit_id, source_id, quality)
        
        # 2. Check Potability
        is_potable = self.controller.is_water_potable(quality['turbidity'], quality['ph'])
        
        # 3. Get Swarm Recommendation
        best_source_id = self.swarm.recommend_best_source(source_id)
        
        cmd = "STAY"
        target = None
        message = "Current source is optimal."
        
        if best_source_id and best_source_id != source_id:
            cmd = "MOVE"
            target = best_source_id
            target_name = next((s['name'] for s in self.sources if s['source_id'] == target), "Unknown")
            message = f"Better source found: {target_name}"
            
        print(f"[{unit_id}] Efficiency: {eff_score:.1f}% | Drinkable: {is_potable} | CMD: {cmd}")

        return {
            "command": cmd,
            "target_source_id": target,
            "efficiency_score": eff_score,
            "is_potable": is_potable,
            "server_message": message
        }

    def start(self):
        server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            server.bind((HOST, PORT))
            server.listen()
            print(f"\n🚀 SWARM SERVER LISTENING ON {HOST}:{PORT}")
            print("Waiting for vehicles to connect...")
            
            while True:
                conn, addr = server.accept()
                thread = threading.Thread(target=self.handle_client, args=(conn, addr))
                thread.start()
                print(f"[ACTIVE VEHICLES] {threading.active_count() - 1}")
        except Exception as e:
            print(f"[CRITICAL ERROR] Could not start server: {e}")

if __name__ == "__main__":
    srv = SwarmServer()
    srv.start()
