
class SwarmManager:
    def __init__(self, sources, ml_controller):
        self.sources = sources
        self.ml_controller = ml_controller
        # Supports both objects (dot notation) and dicts (bracket notation)
        self.source_reports = {}
        for s in sources:
            sid = s['source_id'] if isinstance(s, dict) else s.source_id
            self.source_reports[sid] = []

    def report_status(self, unit_id, source_id, quality_data):
        """
        Sahadaki bir araçtan (unit) gelen raporu işler.
        """
        # ML Modeli ile bu kaynağın anlık verimliliğini tahmin et
        predicted_efficiency = self.ml_controller.predict_efficiency(
            quality_data['turbidity'], 
            quality_data['ph']
        )
        
        # Raporu kaydet
        report = {
            "unit_id": unit_id,
            "quality": quality_data,
            "efficiency": predicted_efficiency
        }
        
        if source_id not in self.source_reports:
            self.source_reports[source_id] = []
            
        self.source_reports[source_id].append(report)
        
        return predicted_efficiency

    def recommend_best_source(self, current_source_id):
        """
        Tüm kaynakları analiz eder ve en iyi kaynağı önerir.
        Eğer mevcut kaynak en iyisiyse None döner.
        """
        best_source_id = None
        best_avg_efficiency = -1
        
        print("\n--- [BULUT] Sürü Analizi ---")
        for s in self.sources:
            sid = s['source_id'] if isinstance(s, dict) else s.source_id
            name = s['name'] if isinstance(s, dict) else s.name
            
            reports = self.source_reports.get(sid, [])
            if not reports:
                print(f"Kaynak {name}: Veri yok.")
                continue
                
            # Son 5 raporun ortalamasını al
            recent_reports = reports[-5:]
            avg_eff = sum(r['efficiency'] for r in recent_reports) / len(recent_reports)
            
            print(f"Kaynak {name}: Tahmini Verim %{avg_eff:.1f}")
            
            if avg_eff > best_avg_efficiency:
                best_avg_efficiency = avg_eff
                best_source_id = sid
                
        # Eğer fark %10'dan azsa değişim yapma (gereksiz hareketten kaçın)
        current_source_reports = self.source_reports.get(current_source_id, [])
        if current_source_reports:
            current_recent = current_source_reports[-5:]
            current_avg = sum(r['efficiency'] for r in current_recent) / len(current_recent)
            
            if best_avg_efficiency - current_avg < 10:
                print(f"[KARAR] Mevcut kaynak ({current_source_id}) yeterince iyi. Değişiklik yok.")
                return None
                
        if best_source_id != current_source_id:
            return best_source_id
            
        return None
